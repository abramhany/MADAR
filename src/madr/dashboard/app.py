"""Dash layout and callbacks for the SQL analyst."""

from uuid import uuid4

from dash import ALL, Dash, Input, Output, State, ctx, dash_table, dcc, html, no_update

from .functions import (
    LINE,
    MUTED,
    PAPER,
    TEAL,
    build_figure,
    run_graph,
)

app = Dash(
    __name__,
    title="MADAR",
    external_stylesheets=[
        "https://fonts.googleapis.com/css2?family=IBM+Plex+Sans:wght@400;600&display=swap"
    ],
)


def activity_indicator():
    return html.Div(
        className="activity-indicator",
        role="status",
        **{"aria-live": "polite"},
        children=[
            html.Span("MADAR is thinking"),
            html.Span(
                className="loading-dots",
                **{"aria-hidden": "true"},
                children=[html.Span(), html.Span(), html.Span()],
            ),
        ],
    )


app.layout = html.Div(className="shell", children=[
    dcc.Store(id="turns", data=[]),
    dcc.Store(id="selected", data=None),
    dcc.Store(id="request", data=None),
    dcc.Store(id="completed-request", data=None),
    html.Div(className="rail", children=[
        html.Div(className="chat-header", children=[
            html.Div("M", className="chat-avatar"),
            html.Div(className="chat-heading", children=[
                html.H1("MADAR"),
                html.P("Ask about your data", className="header-subtitle"),
            ]),
        ]),
        html.Div(id="thread", className="thread"),
        html.Div(
            id="thinking-container",
            className="thinking",
            children=activity_indicator(),
            style={"display": "none"},
        ),
        html.Div(className="composer", children=[
            dcc.Input(id="question", type="text", debounce=False, n_submit=0,
                      placeholder="Type a message", autoComplete="off"),
            html.Button("Send", id="ask", n_clicks=0),
        ]),
    ]),
    html.Main(className="stage", children=[dcc.Loading(html.Div(id="stage"), type="dot", color=TEAL)]),
])


@app.callback(
    Output("request", "data"), Output("question", "value"),
    Output("thinking-container", "style"),
    Input("ask", "n_clicks"), Input("question", "n_submit"),
    State("question", "value"),
    prevent_initial_call=True,
)
def ask(_clicks, _submit, question):
    if not question or not question.strip():
        return no_update, no_update, no_update
    return {"id": str(uuid4()), "question": question.strip()}, "", {"display": "block"}


@app.callback(
    Output("turns", "data"), Output("selected", "data"),
    Output("completed-request", "data"),
    Output("thinking-container", "style", allow_duplicate=True),
    Input("request", "data"), State("turns", "data"),
    prevent_initial_call=True,
    running=[
        (Output("ask", "disabled"), True, False),
        (Output("question", "disabled"), True, False),
    ],
)
def answer_request(request, turns):
    if not request:
        return no_update, no_update, no_update, no_update
    turns = turns or []
    turn = run_graph(turns, request["question"])
    turns = turns + [turn]
    return turns, len(turns) - 1, request["id"], {"display": "none"}


@app.callback(Output("selected", "data", allow_duplicate=True),
              Input({"type": "turn", "index": ALL}, "n_clicks"),
              prevent_initial_call=True)
def pick_turn(clicks):
    if not ctx.triggered_id or not any(clicks):
        return no_update
    return ctx.triggered_id["index"]


@app.callback(
    Output("thread", "children"),
    Input("turns", "data"), Input("selected", "data"),
    Input("request", "data"), Input("completed-request", "data"),
)
def render_thread(turns, selected, request, completed_request):
    pending = request if request and request["id"] != completed_request else None
    if not turns and not pending:
        return html.P("Ask a question in plain language. Answers, the SQL that produced them, "
                      "and a chart appear here and on the right.", className="empty")
    items = []
    for i, t in enumerate(turns or []):
        items.append(html.Div(id={"type": "turn", "index": i}, n_clicks=0,
                          className="turn active" if i == selected else "turn", children=[
            html.P(t["question"], className="q"),
            html.P(t["answer"], className="a"),
        ]))
    if pending:
        items.append(html.Div(className="turn active", children=[
            html.P(pending["question"], className="q"),
        ]))
    return items


@app.callback(
    Output("stage", "children"),
    Input("turns", "data"), Input("selected", "data"),
    Input("request", "data"), Input("completed-request", "data"),
)
def render_stage(turns, selected, request, completed_request):
    if request and request["id"] != completed_request:
        return html.Div(className="stage-thinking", children=[
            activity_indicator(),
            html.P(
                "Searching your data and preparing the results.",
                className="note",
            ),
        ])
    if not turns or selected is None:
        return html.P("Your chart and data will show up here.", className="note")
    t = turns[selected]
    rows, cfg = t["rows"], t["config"]
    blocks = []

    if t["error"]:
        blocks.append(html.Div(className="card err", children=[
            html.H2("The query failed"), html.P(t["error"], className="note")]))

    fig, note = build_figure(rows, cfg)
    if fig is not None:
        blocks.append(html.Div(className="card", children=[
            dcc.Graph(figure=fig, config={"displaylogo": False}),
            html.P(note, className="note") if note else None]))
    elif note:
        blocks.append(html.Div(className="card", children=[html.P(note, className="note")]))

    if rows:
        blocks.append(html.Div(className="card", children=[
            html.H2(f"Result ({len(rows)} rows)"),
            dash_table.DataTable(
                data=rows, columns=[{"name": c, "id": c} for c in rows[0]],
                page_size=10, sort_action="native", style_table={"overflowX": "auto"},
                style_header={"fontWeight": 600, "backgroundColor": PAPER, "border": f"1px solid {LINE}"},
                style_cell={"fontFamily": "'IBM Plex Sans', system-ui, sans-serif",
                            "padding": "8px 10px", "border": f"1px solid {LINE}"},
            )]))

    if t["query"]:
        blocks.append(html.Div(className="card", children=[
            html.Details([html.Summary("SQL query"), html.Div(style={"height": "10px"}),
                          html.Pre(t["query"])])]))
    return blocks
