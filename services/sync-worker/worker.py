from __future__ import annotations

import logging
import os
import time

import grpc
from tasks.v1 import tasks_pb2, tasks_pb2_grpc

from resilience import CircuitBreaker, RetryPolicy, run_with_retry

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(message)s",
)
log = logging.getLogger("sync-worker")

TARGET = os.environ.get("TASKS_GRPC_TARGET", "tasks:50051")
INTERVAL_SEC = int(os.environ.get("SYNC_INTERVAL_SEC", "30"))
GRPC_TIMEOUT_SEC = float(os.environ.get("GRPC_TIMEOUT_SEC", "5"))

breaker = CircuitBreaker(
    failure_threshold=int(os.environ.get("CB_FAILURE_THRESHOLD", "5")),
    recovery_timeout_sec=float(os.environ.get("CB_RECOVERY_SEC", "30")),
)
retry_policy = RetryPolicy(
    max_attempts=int(os.environ.get("RETRY_MAX_ATTEMPTS", "3")),
    base_delay_sec=float(os.environ.get("RETRY_BASE_DELAY_SEC", "1")),
    max_delay_sec=float(os.environ.get("RETRY_MAX_DELAY_SEC", "8")),
)


def tick() -> None:
    with grpc.insecure_channel(TARGET) as channel:
        stub = tasks_pb2_grpc.TasksServiceStub(channel)
        resp = stub.ListTasks(
            tasks_pb2.ListTasksRequest(),
            timeout=GRPC_TIMEOUT_SEC,
        )
        log.info("gRPC ListTasks: %s task(s)", len(resp.tasks))


def main() -> None:
    log.info("sync-worker started, target=%s", TARGET)
    while True:
        run_with_retry(tick, policy=retry_policy, breaker=breaker)
        time.sleep(INTERVAL_SEC)


if __name__ == "__main__":
    main()
