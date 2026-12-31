"""Database connection helpers for TiDB Cloud (MySQL compatible)."""
import os
from contextlib import contextmanager

import certifi
import pymysql
from pymysql.cursors import DictCursor


def connect():
    host = os.environ["TIDB_HOST"]
    options = {}
    # TLS is always used, except for a database on your own machine.
    if host not in ("localhost", "127.0.0.1"):
        ca = (os.environ.get("TIDB_CA_PATH") or "").strip() or certifi.where()
        options["ssl_ca"] = ca
        options["ssl_verify_cert"] = True
        options["ssl_verify_identity"] = True
    return pymysql.connect(
        host=host,
        port=int(os.environ.get("TIDB_PORT", "4000")),
        user=os.environ["TIDB_USER"],
        password=os.environ["TIDB_PASSWORD"],
        database=os.environ.get("TIDB_DB_NAME", "damee_analyst_db"),
        charset="utf8mb4",
        cursorclass=DictCursor,
        autocommit=False,
        connect_timeout=10,
        read_timeout=30,
        write_timeout=30,
        **options,
    )


@contextmanager
def cursor():
    """One transaction: commits on success, rolls back on error."""
    conn = connect()
    try:
        with conn.cursor() as cur:
            yield cur
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()
