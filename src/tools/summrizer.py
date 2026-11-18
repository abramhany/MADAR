import json
import ast
import pandas as pd
from decimal import Decimal

def summarize_query_result(query_result) -> str:
    """
    Safely summarizes `query_result` (list of dicts/tuples) using pandas.
    Returns early without crashing if `query_result` is an error string or empty.
    """
    if not query_result:
        return "No rows returned from the query."

    # If sql_db_query returned a string, try parsing it if it looks like a list; otherwise skip summary
    if isinstance(query_result, str):
        stripped = query_result.strip()
        if stripped.startswith("["):
            try:
                query_result = json.loads(stripped)
            except Exception:
                try:
                    query_result = ast.literal_eval(stripped)
                except Exception:
                    return ""
        else:
            # It's an error message or guardrail warning string (not tabular data)
            return ""

    if not isinstance(query_result, (list, tuple)) or len(query_result) == 0:
        return ""

    try:
        df = pd.DataFrame(query_result)
    except Exception:
        return ""

    if df.empty:
        return "No rows returned from the query."

    # Convert PostgreSQL Decimal objects to float so pandas treats them as numeric
    for col in df.columns:
        if df[col].apply(lambda x: isinstance(x, Decimal)).any():
            df[col] = pd.to_numeric(df[col], errors="coerce")

    lines = [f"Total Rows: {len(df)} | Columns: {list(df.columns)}"]

    # 1. Numeric columns summary (count, mean, std, min, median, max)
    num_df = df.select_dtypes(include="number")
    if not num_df.empty:
        stats = num_df.agg(["count", "mean", "std", "min", "median", "max"]).T.round(2)
        lines.append("\nNumeric Summary:")
        lines.append(stats.to_markdown())

    # 2. Categorical / Text / Date columns summary
    cat_df = df.select_dtypes(exclude="number")
    if not cat_df.empty:
        cat_summary = []
        for col in cat_df.columns:
            non_null = cat_df[col].dropna()
            top_val = non_null.mode().iloc[0] if not non_null.empty else "N/A"
            cat_summary.append({
                "column": col,
                "count": int(non_null.count()),
                "unique": int(non_null.nunique()),
                "top": str(top_val),
            })
        lines.append("\nCategorical/Other Summary:")
        lines.append(pd.DataFrame(cat_summary).to_markdown(index=False))

    return "\n".join(lines)