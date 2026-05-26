from __future__ import annotations

import grpc

from tasks.v1 import tasks_pb2, tasks_pb2_grpc

import store


class TasksServicer(tasks_pb2_grpc.TasksServiceServicer):
    def ListTasks(self, request, context):
        tasks = store.list_tasks()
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
        t = store.create_task(request.title, request.due)
        return tasks_pb2.Task(id=t["id"], title=t["title"], due=t["due"])
