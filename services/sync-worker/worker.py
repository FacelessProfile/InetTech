from __future__ import annotations

import logging
import os
import time

import grpc
from tasks.v1 import tasks_pb2, tasks_pb2_grpc

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(message)s",
)
log = logging.getLogger("sync-worker")

TARGET = os.environ.get("TASKS_GRPC_TARGET", "tasks:50051")
INTERVAL_SEC = int(os.environ.get("SYNC_INTERVAL_SEC", "30"))


def tick() -> None:
    with grpc.insecure_channel(TARGET) as channel:
        stub = tasks_pb2_grpc.TasksServiceStub(channel)
        resp = stub.ListTasks(tasks_pb2.ListTasksRequest())
        log.info("gRPC ListTasks: %s task(s)", len(resp.tasks))


def main() -> None:
    log.info("sync-worker started, target=%s", TARGET)
    while True:
        try:
            tick()
        except grpc.RpcError as exc:
            log.warning("gRPC error: %s", exc.code())
        except OSError as exc:
            log.warning("connection error: %s", exc)
        time.sleep(INTERVAL_SEC)


if __name__ == "__main__":
    main()
