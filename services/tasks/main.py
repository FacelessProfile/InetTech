from __future__ import annotations

import logging
from contextlib import asynccontextmanager
from concurrent.futures import ThreadPoolExecutor

import grpc
from fastapi import FastAPI, HTTPException, Response
from pydantic import BaseModel, Field

from tasks.v1 import tasks_pb2_grpc

import store
from db import DatabaseUnavailable, wait_until_ready
from servicer import TasksServicer

logging.basicConfig(level=logging.INFO)
log = logging.getLogger("tasks-svc-s15")


class TaskCreate(BaseModel):
    title: str = Field(min_length=1, max_length=500)
    due: str = Field(default="", max_length=200)


class TaskOut(BaseModel):
    id: str
    title: str
    due: str


@asynccontextmanager
async def lifespan(app: FastAPI):
    wait_until_ready()
    executor = ThreadPoolExecutor(max_workers=8)
    server = grpc.server(executor)
    tasks_pb2_grpc.add_TasksServiceServicer_to_server(TasksServicer(), server)
    server.add_insecure_port("[::]:50051")
    server.start()
    app.state.grpc_server = server
    app.state.grpc_executor = executor
    log.info("gRPC TasksService listening on :50051")
    yield
    server.stop(grace=5)
    executor.shutdown(wait=False, cancel_futures=True)
    log.info("gRPC server stopped")


app = FastAPI(title="tasks-svc-s15", lifespan=lifespan)


@app.get("/api/tasks", response_model=list[TaskOut])
def http_list_tasks(response: Response):
    try:
        return store.list_tasks()
    except DatabaseUnavailable as exc:
        log.warning("degraded read: %s", exc)
        response.headers["X-Service-Status"] = "degraded"
        return []


@app.post("/api/tasks", response_model=TaskOut, status_code=201)
def http_create_task(body: TaskCreate):
    try:
        return store.create_task(body.title, body.due)
    except DatabaseUnavailable as exc:
        log.error("create failed: %s", exc)
        raise HTTPException(
            status_code=503,
            detail="database unavailable",
        ) from exc


@app.get("/health")
def health():
    db_ok = store.is_available()
    return {
        "status": "ok" if db_ok else "degraded",
        "service": "tasks-svc-s15",
        "database": "up" if db_ok else "down",
    }


@app.get("/ready")
def ready():
    if not store.is_available():
        raise HTTPException(status_code=503, detail="not ready")
    return {"ready": True}
