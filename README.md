# MADAR [Multi-Agent Data Active Retriever]

MADAR is a Python-based, read-only PostgreSQL data-analysis agent for hotel and hospitality datasets. It uses LangGraph to coordinate an LLM agent, database tools, SQL safety checks, result summaries, and optional data-visualization configuration.

The demonstrated workflow discovers database tables, inspects relevant schemas, generates PostgreSQL queries, executes read-only queries, summarizes the returned rows, and creates a structured chart configuration when the user requests a visualization.

A conversational AI agent connected directly to the company's SQL or PostgreSQL servers,The Agent dynamically determines tool routing until a comprehensive answer is achieved, strictly utilizing a 3-attempt retry policy for errors.


## Features

- Discovers public PostgreSQL tables.
- Inspects table columns and data types.
- Answers natural-language questions from database data.
- Blocks write operations, DDL, transactions, stacked statements, system schemas, and unauthorized tables.
- Enforces a configurable maximum result size and query LIMIT.
- Summarizes numeric and categorical query results with pandas.
- Generates bar, line, scatter, pie, or histogram configurations through a separate Groq model.
- Supports LangSmith tracing.

## Technology

- Python 3.13
- LangChain and LangGraph
- Groq chat models through `langchain-groq`
- PostgreSQL with `psycopg`
- Supabase/PostgreSQL connection support
- SQLGlot for SQL validation
- pandas for result summaries
- Dash for the interactive SQL analyst dashboard
- Jupyter notebooks for the provided interactive examples

## Project Layout

```text
src/
  agents/              Groq agent and visualization model configuration
  database/            PostgreSQL connection pool
  guard/               SQL validation and read-only guardrails
  langgraph_nodes/     LangGraph agent, tool, and routing nodes
  madr/                Dash entry point and dashboard package
    main.py            Dashboard launcher
    dashboard/
      app.py            Dash layout and callbacks
      assets/           Dashboard CSS
      functions/        Graph invocation and chart helpers
  notebooks/           Interactive database and agent examples
  prompts/             Agent and visualization prompts
  schema/              Graph state and chart configuration models
  storage/             In-memory storage for large result sets
  tools/               Database, summary, and visualization tools
docs/screenshots/      Project screenshots for the README
pyproject.toml         Project dependencies and package metadata
uv.lock                Reproducible dependency lock file
```

## Requirements

- Windows, macOS, or Linux
- Python 3.13
- [uv](https://docs.astral.sh/uv/) for the recommended setup
- Access to a Groq API account
- Access to the target PostgreSQL/Supabase database
- Jupyter support when using the notebooks

## Environment Variables

Create a `.env` file in the repository root. Do not commit it.

| Variable | Required | Purpose |
|---|---:|---|
| `LLM_API` | Yes | Groq API key used by both the agent and visualization models. |
| `AGENT_MODEL_NAME` | Yes | Groq model used for LangGraph database-agent decisions. |
| `VIZ_MODEL_NAME` | Yes | Groq model used to generate visualization configuration. |
| `DB_URL` | Yes | PostgreSQL connection URL for the database used by `sql_db_query`. A read-only user is strongly recommended. |
| `NUMBER_OF_ROWS` | Recommended | Default SQL row limit used in the agent prompt, for example `30`. |
| `LANGSMITH_TRACING` | Optional | Set to `true` to enable LangSmith tracing. |
| `LANGSMITH_API_KEY` | Optional | LangSmith API key used when tracing is enabled. |
| `SUPABASE_URL` | Optional | Supabase project URL used by the database setup notebook. |
| `SUPABASE_KEY` | Optional | Supabase key used by the database setup notebook. |
| `AGENT_DB_URL` | Optional/unused | A database URL intended for a read-only SQL agent; it is not referenced by the current runtime code. |

Example `.env` template:

```dotenv
LLM_API=your_groq_api_key
AGENT_MODEL_NAME=your_groq_agent_model
VIZ_MODEL_NAME=your_groq_visualization_model
DB_URL=postgresql://read_only_user:password@host:5432/database
NUMBER_OF_ROWS=30

# Optional LangSmith tracing
LANGSMITH_TRACING=false
LANGSMITH_API_KEY=

# Optional, used only by src/notebooks/database.ipynb
SUPABASE_URL=
SUPABASE_KEY=
```

Use a read-only PostgreSQL role for `DB_URL`. The application also has AST-based SQL guardrails, but database permissions remain the strongest server-side protection.

If credentials were previously committed or shared, rotate the database passwords and API keys before running the project.

## Setup on Windows

Open PowerShell in the repository root.

1. Install Python 3.13 and uv.

2. Create or restore the virtual environment and dependencies:

```powershell
uv sync --locked
```

3. Activate the environment:

```powershell
.\.venv\Scripts\Activate.ps1
```

4. Add the environment variables described above to `.env`.

## Run the Dashboard

After setup, start the interactive Dash application from the repository root:

```powershell
uv run madr
```

Alternatively, with the virtual environment activated:

```powershell
python -m madr.main
```

The MADAR dashboard opens at `http://127.0.0.1:8050`. Enter a question and press **Send** (or press Enter). The question appears in the chat immediately, and an animated **MADAR is thinking** indicator stays visible while the existing compiled graph in [src/langgraph_nodes/graph_compiled.py](src/langgraph_nodes/graph_compiled.py) processes it. The answer, SQL query, and query results appear in the dashboard when processing finishes.

To see a chart, explicitly ask for one, for example: `Show monthly revenue as a line chart`. A chart is displayed when the query returns data suitable for visualization. An interactive notebook example is also available in [src/notebooks/graphagent.ipynb](src/notebooks/graphagent.ipynb).

## Dashboard Screenshot

Save a screenshot of the dashboard as `docs/screenshots/dashboard.png`. It will appear here:

![MADR dashboard screenshot](docs/screenshots/dashboard.png)

## Database Setup Notebook

[src/notebooks/database.ipynb](src/notebooks/database.ipynb) contains the database/Supabase setup and data-loading workflow. It uses `SUPABASE_URL`, `SUPABASE_KEY`, and `DB_URL`.

The runtime database-agent code does not require Supabase credentials directly; it connects through `DB_URL`.

## Safety and Query Behavior

The SQL tool accepts a single statement, requires a SELECT, blocks write and administrative operations, excludes system schemas, and limits allowed application tables. It also:

- Uses a default row limit of `NUMBER_OF_ROWS` when available.
- Caps generated limits at 100 rows.
- Checks identifiers against a fixed application-table allowlist.
- Sets the database connection to read-only mode.

No SQL or database mutation should be treated as guaranteed safe solely by the guardrail. Always grant the database role only the permissions its read-only use requires.
