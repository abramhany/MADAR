import psycopg2
import re

DB_URL = "postgresql://postgres.bmcegniqejftdfvsfxry:CQBjNgh3JKykBzwc@aws-0-eu-west-1.pooler.supabase.com:6543/postgres"

def singularize(name: str) -> str:
    """Basic singularizer for common table naming conventions."""
    name = name.lower()
    if name.endswith("ies"):
        return name[:-3] + "y"
    elif name.endswith("es") and not name.endswith("ses"):
        return name[:-2]
    elif name.endswith("s") and not name.endswith("ss"):
        return name[:-1]
    return name

def auto_wire_constraints(db_url: str, schema: str = "public"):
    conn = psycopg2.connect(db_url)
    conn.autocommit = False
    cursor = conn.cursor()

    try:
        # 1. Fetch all user tables and columns with their data types
        cursor.execute("""
            SELECT 
                c.relname AS table_name,
                a.attname AS column_name,
                format_type(a.atttypid, a.atttypmod) AS data_type
            FROM pg_class c
            JOIN pg_namespace n ON n.oid = c.relnamespace
            JOIN pg_attribute a ON a.attrelid = c.oid
            WHERE n.nspname = %s
              AND c.relkind = 'r'
              AND a.attnum > 0
              AND NOT a.attisdropped
            ORDER BY c.relname, a.attnum;
        """, (schema,))
        
        rows = cursor.fetchall()
        
        tables = {}
        for tbl, col, dtype in rows:
            if tbl not in tables:
                tables[tbl] = {}
            tables[tbl][col] = dtype

        print(f"Found {len(tables)} tables in schema '{schema}'.")

        # 2. Pass 1: Infer and add PRIMARY KEYS
        # Candidate patterns: "id", "<tablename>_id", or "<singular_tablename>_id"
        primary_keys = {}  # {table_name: pk_column_name}

        for tbl, cols in tables.items():
            sing = singularize(tbl)
            candidate_pks = [f"{sing}_id", f"{tbl}_id", "id"]
            
            pk_col = None
            for cand in candidate_pks:
                if cand in cols:
                    pk_col = cand
                    break
            
            if pk_col:
                primary_keys[tbl] = pk_col
                # Check if table already has a PK
                cursor.execute("""
                    SELECT conname FROM pg_constraint
                    WHERE conrelid = %s::regclass AND contype = 'p';
                """, (f'"{schema}"."{tbl}"',))
                existing_pk = cursor.fetchone()

                if not existing_pk:
                    print(f"Adding PRIMARY KEY on {tbl}(\"{pk_col}\")...")
                    try:
                        cursor.execute(f"""
                            ALTER TABLE "{schema}"."{tbl}"
                            ADD CONSTRAINT "pk_{tbl}_{pk_col}" PRIMARY KEY ("{pk_col}");
                        """)
                        conn.commit()
                    except Exception as pk_err:
                        conn.rollback()
                        print(f"  [Skipped PK] Could not set PK on {tbl}.{pk_col} (duplicates or nulls exist): {pk_err}")

        # 3. Pass 2: Infer and add FOREIGN KEYS
        for tbl, cols in tables.items():
            for col, dtype in cols.items():
                for target_tbl, target_pk in primary_keys.items():
                    if target_tbl == tbl:
                        continue  # Skip self-referencing check here unless needed
                    
                    target_sing = singularize(target_tbl)
                    # Check if column matches target table PK pattern
                    is_fk_candidate = (
                        col == target_pk or 
                        col == f"{target_sing}_id" or 
                        col == f"{target_tbl}_id"
                    )

                    if is_fk_candidate:
                        target_dtype = tables[target_tbl][target_pk]

                        # Check if constraint already exists
                        cursor.execute("""
                            SELECT conname FROM pg_constraint con
                            JOIN pg_class c ON c.oid = con.conrelid
                            JOIN pg_namespace n ON n.oid = c.relnamespace
                            WHERE n.nspname = %s
                              AND c.relname = %s
                              AND con.contype = 'f'
                              AND con.conname = %s;
                        """, (schema, tbl, f"fk_{tbl}_{col}_{target_tbl}"))
                        
                        if cursor.fetchone():
                            continue

                        print(f"Adding FK: {tbl}.\"{col}\" -> {target_tbl}.\"{target_pk}\"...")
                        try:
                            # Align data type if target and source differ (e.g., text vs bigint)
                            if dtype != target_dtype:
                                print(f"  Casting {tbl}.\"{col}\" from {dtype} to {target_dtype}...")
                                cursor.execute(f"""
                                    ALTER TABLE "{schema}"."{tbl}"
                                    ALTER COLUMN "{col}" TYPE {target_dtype}
                                    USING "{col}"::{target_dtype};
                                """)

                            # Add Foreign Key
                            cursor.execute(f"""
                                ALTER TABLE "{schema}"."{tbl}"
                                ADD CONSTRAINT "fk_{tbl}_{col}_{target_tbl}"
                                FOREIGN KEY ("{col}")
                                REFERENCES "{schema}"."{target_tbl}" ("{target_pk}")
                                ON DELETE CASCADE;
                            """)

                            # Create index on FK column for join performance
                            cursor.execute(f"""
                                CREATE INDEX IF NOT EXISTS "idx_{tbl}_{col}"
                                ON "{schema}"."{tbl}" ("{col}");
                            """)
                            conn.commit()
                            print(f"  FK constraint and index created successfully.")
                        except Exception as fk_err:
                            conn.rollback()
                            print(f"  [Skipped FK] Failed linking {tbl}.{col} -> {target_tbl}.{target_pk}: {fk_err}")

        # 4. Reload PostgREST schema cache
        cursor.execute("NOTIFY pgrst, 'reload schema';")
        conn.commit()
        print("\nAll constraints processed. PostgREST schema cache reloaded.")

    except Exception as e:
        conn.rollback()
        print(f"Fatal error: {e}")
    finally:
        cursor.close()
        conn.close()

if __name__ == "__main__":
    auto_wire_constraints(DB_URL)