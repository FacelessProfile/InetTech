# Kubernetes (tasks-s15)

## Применение

Сначала соберите образы локально (из `weeks/week-17`):

```bash
docker compose build
```

Для minikube/kind загрузите образы в кластер или укажите registry.

```bash
kubectl apply -f k8s/namespace.yaml
kubectl apply -f k8s/postgres.yaml
kubectl wait --for=condition=ready pod -l app=postgres -n tasks-s15 --timeout=120s
kubectl apply -f k8s/tasks.yaml
kubectl apply -f k8s/sync-worker.yaml
kubectl apply -f k8s/web.yaml
```

## Zero downtime

- `tasks-app` и `web` используют `RollingUpdate` с `maxUnavailable: 0`.
- У `tasks-container` есть `readinessProbe` на `/ready` и `startupProbe` на `/health`.
- Новая ревизия получает трафик только после готовности pod.

## Обновление образа

```bash
kubectl set image deployment/tasks-app tasks-container=tasks-s15-tasks:new-tag -n tasks-s15
kubectl rollout status deployment/tasks-app -n tasks-s15
```
