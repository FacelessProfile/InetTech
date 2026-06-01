from __future__ import annotations

import grpc

from tasks.v1 import tasks_pb2, tasks_pb2_grpc

from db import DatabaseUnavailable
import store


class TasksServicer(tasks_pb2_grpc.TasksServiceServicer):
    def ListTasks(self, request, context):
        try:
            tasks = store.list_tasks()
        except DatabaseUnavailable:
            context.abort(
                grpc.StatusCode.UNAVAILABLE,
                "database unavailable",
            )
        out = [
            tasks_pb2.Task(id=t["id"], title=t["title"], due=t["due"])
            for t in tasks
        ]
        return tasks_pb2.ListTasksResponse(tasks=out)

    def CreateTask(self, request, context):
        if not request.title.strip():
            context.abort(
                grpc.StatusCode.INVALID_ARGUMENT,
                "title is required",
            )
        try:
            t = store.create_task(request.title, request.due)
        except DatabaseUnavailable:
            context.abort(
                grpc.StatusCode.UNAVAILABLE,
                "database unavailable",
            )
        return tasks_pb2.Task(id=t["id"], title=t["title"], due=t["due"])
