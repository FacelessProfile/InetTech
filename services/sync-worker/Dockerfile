FROM python:3.11-slim

WORKDIR /app
ENV PYTHONPATH=/app/gen
ENV PYTHONUNBUFFERED=1

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY proto proto/
COPY worker.py .
COPY resilience.py .
RUN mkdir -p gen && python -m grpc_tools.protoc -Iproto --python_out=gen --grpc_python_out=gen proto/tasks/v1/tasks.proto \
    && touch gen/tasks/__init__.py gen/tasks/v1/__init__.py

CMD ["python", "worker.py"]
