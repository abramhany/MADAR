from psycopg_pool import ConnectionPool
from dotenv import load_dotenv
import os
load_dotenv()


DB_URL = os.getenv('DB_URL')


def configure(conn):
    conn.read_only = True 
POOL = ConnectionPool(
    conninfo=DB_URL,         # sql_agent_ro credentials
    kwargs={"prepare_threshold": None},  # needed for Supabase's transaction pooler
    configure=configure,
)
