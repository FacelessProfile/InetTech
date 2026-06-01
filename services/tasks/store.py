from __future__ import annotations

import threading
import uuid
from typing import Any

from db import DatabaseUnavailable, connection, ping, use_memory_store

_lock = threading.Lock()
_memory_tasks: list[dict[str, Any]] = []


def list_tasks() -> list[dict[str, Any]]:
    if use_memory_store():
        with _lock:
            return [dict(t) for t in _memory_tasks]

    try:
        with connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    "SELECT id::text AS id, title, due FROM tasks ORDER BY title"
                )
                rows = cur.fetchall()
        return [dict(row) for row in rows]
    except Exception as exc:
        raise DatabaseUnavailable(str(exc)) from exc


def create_task(title: str, due: str) -> dict[str, Any]:
    if use_memory_store():
        with _lock:
            task = {
                "id": str(uuid.uuid4()),
                "title": title.strip(),
                "due": due.strip(),
            }
            _memory_tasks.append(task)
            return dict(task)

    task_id = uuid.uuid4()
    try:
        with connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    INSERT INTO tasks (id, title, due)
                    VALUES (%s, %s, %s)
                    RETURNING id::text AS id, title, due
                    """,
                    (task_id, title.strip(), due.strip()),
                )
                row = cur.fetchone()
        if row is None:
            raise DatabaseUnavailable("insert returned no row")
        return dict(row)
    except DatabaseUnavailable:
        raise
    except Exception as exc:
        raise DatabaseUnavailable(str(exc)) from exc


def is_available() -> bool:
    if use_memory_store():
        return True
    return ping()


def clear_memory_for_tests() -> None:
    with _lock:
        _memory_tasks.clear()
