"""Functions used by the MADR dashboard."""

import json
from decimal import Decimal

import pandas as pd
import plotly.express as px
from langchain.messages import AIMessage, HumanMessage

from langgraph_nodes.graph_compiled import GRAPH

INK, PAPER, PANEL, LINE = "#16222B", "#EDF1F3", "#FFFFFF", "#CBD5DB"
TEAL, MUTED = "#0E6B73", "#5B6B75"
PALETTE = [TEAL, "#C9831A", "#7A5C99", "#3E8E5A", "#B5473A", "#4C78A8"]
FONT = "'IBM Plex Sans', system-ui, sans-serif"


def _json_safe(obj):
    """Decimals -> float so numeric columns stay numeric in the chart."""
    return json.loads(json.dumps(obj, default=lambda o: float(o) if isinstance(o, Decimal) else str(o)))


def build_figure(rows, cfg):
    """Turn ChartConfig + rows into a figure. Returns (figure | None, note)."""
    if not rows:
        return None, "The query returned no rows."
    if not cfg or cfg.get("graph_type") in (None, "none"):
        return None, "This result is not suited to a chart, so only the table is shown."

    df = pd.DataFrame(rows)
    cols = list(df.columns)
    x, y, kind = cfg.get("x_axis"), cfg.get("y_axis"), cfg["graph_type"]

    note = ""
    if x not in cols:
        x, note = cols[0], "The suggested X axis was not in the result, so the first column is used."
    if y not in cols:
        y = next((c for c in cols if c != x and pd.api.types.is_numeric_dtype(df[c])), None)
        note = note or "The suggested Y axis was not in the result, so a numeric column is used."
    if y is None and kind != "histogram":
        return None, "No numeric column to plot."

    kw = dict(title=cfg.get("title") or "", color_discrete_sequence=PALETTE)
    if kind == "bar":
        fig = px.bar(df, x=x, y=y, **kw)
    elif kind == "line":
        fig = px.line(df, x=x, y=y, markers=True, **kw)
    elif kind == "scatter":
        fig = px.scatter(df, x=x, y=y, **kw)
    elif kind == "pie":
        fig = px.pie(df, names=x, values=y, hole=0.45, **kw)
    else:
        fig = px.histogram(df, x=x, **kw)

    fig.update_layout(
        font_family=FONT, font_color=INK, paper_bgcolor=PANEL, plot_bgcolor=PANEL,
        margin=dict(l=48, r=16, t=56, b=48), title_font_size=16,
    )
    fig.update_xaxes(gridcolor=LINE, linecolor=LINE)
    fig.update_yaxes(gridcolor=LINE, linecolor=LINE)
    return fig, note


def to_messages(turns, question):
    msgs = []
    for t in turns:
        msgs += [HumanMessage(content=t["question"]), AIMessage(content=t["answer"])]
    return msgs + [HumanMessage(content=question)]


def run_graph(turns, question):
    """Call the graph and pull out everything the page needs from State."""
    try:
        out = GRAPH.invoke({"messages": to_messages(turns, question)})
    except Exception as e:  # keep the page alive on LLM/tool failures
        return dict(question=question, answer=f"The agent failed: {e}", query="",
                    rows=[], config=None, error=str(e))

    visuals = [v for v in (out.get("visual") or []) if isinstance(v, dict) and "graph_type" in v]
    return dict(
        question=question,
        answer=out["messages"][-1].content,
        query=out.get("query") or "",
        rows=_json_safe(out.get("query_result") or []),
        config=visuals[-1] if visuals else None,
        error=out.get("query_error") or "",
    )
