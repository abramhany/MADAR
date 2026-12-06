from langchain.tools import tool
from psycopg.rows import dict_row
from langsmith import traceable
from database.connection import POOL
from guard.guardrail import validate_and_sanitize_sql, SQLGuardrailError



@tool()
@traceable()
def tables_name()-> str:
    """Input is an empty string, output is a comma-separated list of tables in the database."""
    with POOL.connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""SELECT table_name FROM information_schema.tables WHERE table_schema='public'""")
        res = [row[0] for row in cursor.fetchall()]
        cursor.close()
        return ", ".join(res)
@tool()
@traceable()
def get_table_schema(tables: str) -> dict:
    """Input to this tool is a comma-separated list of tables, output is the schema and sample rows for those tables.
    Be sure that the tables actually exist by calling tables_name first!
    Example Input: table1, table2, table3"""
    with POOL.connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT table_name FROM information_schema.tables WHERE table_schema='public'")
        valid_tables = [row[0] for row in cursor.fetchall()]
        schema_details = []
        
        for table in tables.split(','):
            table = table.strip()
            if table not in valid_tables:
                print(f"{table} Not found")
                continue
            cursor = conn.cursor(row_factory=dict_row)
            cursor.execute("""
                SELECT column_name, data_type
                FROM information_schema.columns 
                WHERE table_name = %s 
                ORDER BY ordinal_position;
            """, (table,))
        
            rows = cursor.fetchall()
            
            table_schema= {"Table" :{table},
            "table_schema":rows}
            schema_details.append(table_schema)
        return {"table_schema":schema_details}
ALLOWED_TABLES = {'properties','role_permissions','housekeeping_log','spa_bookings','rooms','employees','fnb_inventory','fnb_transactions','fnb_outlets','fnb_waste_log','maintenance_tickets', 'guests','ingredient_price_history', 'recipe_bom', 'pricing_history',' venues', 'event_bookings', 'employee_performance', 'staff_shifts', 'bookings', 'financial_summary', 'daily_occupancy', 'payroll'}
@tool()
@traceable()
def sql_db_query(query: str) -> list[dict] | str:
    """
    Execute a read-only PostgreSQL SELECT query against the database.
    """
    try:
        safe_sql = validate_and_sanitize_sql(
            sql_query=query,
            allowed_tables=ALLOWED_TABLES,  # Set to None if tables are dynamic
            max_limit=100,
            default_limit=15,
        )
    except SQLGuardrailError as e:
        # Return the guardrail error to the LLM so it rewrites the query safely
        return f"Guardrail Blocked Query: {e}"

    with POOL.connection() as conn:
        cursor = conn.cursor(row_factory=dict_row)
        try :
            cursor.execute(safe_sql)
            res = cursor.fetchall()
            cursor.close()
        except Exception as e:
            res = {"state":e}
        conn.close()
    return res
    