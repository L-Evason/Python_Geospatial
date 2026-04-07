import os
import psycopg2
from psycopg2.pool import ThreadedConnectionPool
from contextlib import contextmanager

DATABASE_URL = os.getenv('DATABASE_URL', 'postgresql://map_maker:build_password@db:5432/isochrone')

pool = ThreadedConnectionPool(
    minconn=2,
    maxconn=10,
    dsn=DATABASE_URL
)

@contextmanager
def get_connection():
    conn = pool.getconn()
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        pool.putconn(conn)
    
@contextmanager
def get_cursor(cursor_factory=None):
    with get_connection() as conn:
        cur = conn.cursor(cursor_factory=cursor_factory) if cursor_factory else conn.cursor()
        try:
            yield cur
        finally:
            cur.close()
