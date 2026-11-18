import sqlglot
from sqlglot import exp
from sqlglot.errors import ParseError


class SQLGuardrailError(Exception):
    """Raised when a generated SQL query violates safety or read-only policies."""
    pass


# Any AST node in this tuple represents a write, DDL, or privilege operation
FORBIDDEN_AST_NODES = (
    exp.Insert,
    exp.Update,
    exp.Delete,
    exp.Drop,
    exp.Alter,
    exp.Create,
    exp.TruncateTable,
    exp.Command,      # Catches VACUUM, GRANT, REVOKE, COPY, SET, CALL, DO, etc.
    exp.Merge,
    exp.Transaction,  # Catches BEGIN, COMMIT, ROLLBACK
)

# Restrict queries to the application's public schema (prevents reading pg_shadow, pg_roles, etc.)
BLOCKED_SCHEMAS = {"pg_catalog", "information_schema", "pg_toast"}


def validate_and_sanitize_sql(
    sql_query: str,
    allowed_tables: set[str] | None = None,
    max_limit: int = 100,
    default_limit: int = 15,
) -> str:
    """
    Validates a PostgreSQL query via sqlglot AST inspection and returns a safe,
    sanitized PostgreSQL query string. Raises SQLGuardrailError on any violation.
    """
    if not sql_query or not sql_query.strip():
        raise SQLGuardrailError("Empty SQL query.")

    # 1. Parse using PostgreSQL dialect
    try:
        statements = sqlglot.parse(sql_query, read="postgres")
    except ParseError as e:
        raise SQLGuardrailError(f"SQL syntax error: {e}")

    # Filter out empty statements (e.g., trailing semicolon)
    statements = [stmt for stmt in statements if stmt is not None]

    # 2. Block stacked queries (e.g., "SELECT * FROM rooms; DROP TABLE rooms;")
    if len(statements) != 1:
        raise SQLGuardrailError(
            f"Only a single SQL statement is allowed (received {len(statements)})."
        )

    ast = statements[0]

    # 3. Root statement must be a SELECT (or Union/Intersect/Except of SELECTs)
    if not isinstance(ast, (exp.Select, exp.Union, exp.Intersect, exp.Except)):
        raise SQLGuardrailError(
            f"Only SELECT queries are permitted. Blocked statement type: {type(ast).__name__}"
        )

    # 4. Walk the ENTIRE AST to catch hidden mutations inside CTEs (WITH ... AS (DELETE ...))
    for node in ast.walk():
        if isinstance(node, FORBIDDEN_AST_NODES):
            raise SQLGuardrailError(
                f"Forbidden SQL operation detected in query: {type(node).__name__}"
            )

    # 5. Inspect all referenced tables & schemas (excluding CTE aliases)
    cte_names = {cte.alias_or_name.lower() for cte in ast.find_all(exp.CTE)}

    for table in ast.find_all(exp.Table):
        schema_name = (table.db or "").lower()
        table_name = (table.name or "").lower()

        if schema_name in BLOCKED_SCHEMAS:
            raise SQLGuardrailError(
                f"Access to system schema '{schema_name}' is forbidden."
            )

        if table_name in cte_names:
            continue

        if allowed_tables is not None and table_name not in {t.lower() for t in allowed_tables}:
            raise SQLGuardrailError(
                f"Table '{table_name}' is not in the allowed tables list: {sorted(allowed_tables)}"
            )

    # 6. Enforce a row LIMIT cap so the LLM cannot dump millions of rows
    if isinstance(ast, exp.Select):
        existing_limit = ast.args.get("limit")
        if existing_limit is None:
            ast = ast.limit(default_limit)
        else:
            # Check if the LLM requested an excessively high LIMIT (e.g., LIMIT 1000000)
            limit_expr = existing_limit.expression
            if isinstance(limit_expr, exp.Literal) and limit_expr.is_int:
                if int(limit_expr.this) > max_limit:
                    ast = ast.limit(max_limit)

    # Return clean, normalized PostgreSQL SQL
    return ast.sql(dialect="postgres")