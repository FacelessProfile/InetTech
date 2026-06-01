from __future__ import annotations

import logging
import os
import time
from contextlib import contextmanager
from typing import Iterator

import psycopg
from psycopg.rows import dict_row

log = logging.getLogger("tasks-svc-s15.db")

DATABASE_URL = os.environ.get(
    "DATABASE_URL",
    "postgresql://tasks:tasks@postgres:5432/tasks",
)
DB_CONNECT_RETRIES = int(os.environ.get("DB_CONNECT_RETRIES", "30"))
DB_CONNECT_DELAY_SEC = float(os.environ.get("DB_CONNECT_DELAY_SEC", "1"))


class DatabaseUnavailable(Exception):
    """PostgreSQL is not reachable or query failed."""


def use_memory_store() -> bool:
    return os.environ.get("USE_MEMORY_STORE", "").lower() in ("1", "true", "yes")


@contextmanager
def connection() -> Iterator[psycopg.Connection]:
    conn = psycopg.connect(DATABASE_URL, row_factory=dict_row)
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def wait_until_ready() -> None:
    if use_memory_store():
        return
    last_error: Exception | None = None
    for attempt in range(1, DB_CONNECT_RETRIES + 1):
        try:
            with connection() as conn:
                with conn.cursor() as cur:
                    cur.execute("SELECT 1")
            log.info("database connection established")
            return
        except Exception as exc:
            last_error = exc
            log.warning(
                "database not ready (attempt %s/%s): %s",
                attempt,
                DB_CONNECT_RETRIES,
                exc,
            )
            time.sleep(DB_CONNECT_DELAY_SEC)
    raise DatabaseUnavailable(f"database unavailable after retries: {last_error}")


def ping() -> bool:
    if use_memory_store():
        return True
    try:
        with connection() as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT 1")
        return True
    except Exception as exc:
        log.warning("database ping failed: %s", exc)
        return False
