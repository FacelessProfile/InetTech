FROM python:3.11-slim

WORKDIR /app
ENV PYTHONPATH=/app/gen
ENV PYTHONUNBUFFERED=1

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY proto proto/
COPY main.py store.py servicer.py ./
RUN mkdir -p gen && python -m grpc_tools.protoc -Iproto --python_out=gen --grpc_python_out=gen proto/tasks/v1/tasks.proto \
    && touch gen/tasks/__init__.py gen/tasks/v1/__init__.py

EXPOSE 8276 50051

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8276"]
