from __future__ import annotations

import logging
from contextlib import asynccontextmanager
from concurrent.futures import ThreadPoolExecutor

import grpc
from fastapi import FastAPI
from pydantic import BaseModel, Field

from tasks.v1 import tasks_pb2_grpc

import store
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
def http_list_tasks():
    return store.list_tasks()


@app.post("/api/tasks", response_model=TaskOut, status_code=201)
def http_create_task(body: TaskCreate):
    return store.create_task(body.title, body.due)


@app.get("/health")
def health():
    return {"status": "ok", "service": "tasks-svc-s15"}
