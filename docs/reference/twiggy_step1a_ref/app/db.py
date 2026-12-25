import atexit, os
from functools import cache
from psycopg.rows import dict_row
from psycopg_pool import ConnectionPool

@cache
def pool():
    p = ConnectionPool(os.environ["DATABASE_URL"], min_size=1, max_size=10, open=True, timeout=10,
                       kwargs={"row_factory": dict_row}, check=ConnectionPool.check_connection)
    atexit.register(p.close)
    return p

def connect():
    """Commits on success, rolls back on error, returns the connection to the pool."""
    return pool().connection()
