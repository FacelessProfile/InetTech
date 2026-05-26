from __future__ import annotations

import threading
import uuid
from typing import Any

_lock = threading.Lock()
_tasks: list[dict[str, Any]] = []


def list_tasks() -> list[dict[str, Any]]:
    with _lock:
        return [dict(t) for t in _tasks]


def create_task(title: str, due: str) -> dict[str, Any]:
    with _lock:
        task = {
            "id": str(uuid.uuid4()),
            "title": title.strip(),
            "due": due.strip(),
        }
        _tasks.append(task)
        return dict(task)
