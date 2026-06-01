# Architecture for tasks-s15

Финальный проект недели 17: микросервисное приложение учета задач с REST, gRPC, PostgreSQL, Docker Compose и Kubernetes.

Проект: **tasks-s15** (группа 432, student_id s15). Сущность `task`, поле `due` (строка).

## Критерии разделения на сервисы

1. **Граница ответственности**: `tasks-svc-s15` отвечает за данные и API задач, `sync-worker` за фоновую синхронизацию, `web` за UI и прокси.
2. **Разные протоколы**: браузер работает через HTTP, межсервисное взаимодействие через gRPC.
3. **Независимое масштабирование и обновление**: backend и worker обновляются отдельно.
4. **Слабая связанность**: падение worker не блокирует REST API для пользователя.

## Компоненты

### tasks-svc-s15 (`tasks-container`)

- REST: `GET/POST /api/tasks`, `GET /health`, `GET /ready`
- gRPC: `tasks.v1.TasksService` (`ListTasks`, `CreateTask`) на порту 50051
- Хранилище: **PostgreSQL** (таблица `tasks`)
- При старте: ожидание БД с retry (`DB_CONNECT_RETRIES`)

### sync-worker

- Периодический gRPC `ListTasks`
- **Retry** с экспоненциальной задержкой (`RETRY_MAX_ATTEMPTS`, `RETRY_BASE_DELAY_SEC`)
- **Circuit breaker** (`CB_FAILURE_THRESHOLD`, `CB_RECOVERY_SEC`): при серии ошибок пропускает тики до восстановления

### web (nginx)

- Статический dashboard
- Прокси `/api/*` -> `tasks-svc-s15:8276`

### postgres

- Постоянное хранение задач
- Init-скрипт: `deploy/init.sql`

## Обработка ошибок

| Сценарий | Поведение |
|----------|-----------|
| БД недоступна при чтении | Graceful degradation: `GET /api/tasks` возвращает `[]`, заголовок `X-Service-Status: degraded` |
| БД недоступна при записи | `POST /api/tasks` -> HTTP 503 |
| Health | `GET /health` -> `status: degraded`, `database: down` |
| Readiness (K8s) | `GET /ready` -> 503, pod не получает трафик |
| gRPC при сбое БД | `UNAVAILABLE` |
| Worker: временный сбой | Retry до 3 попыток |
| Worker: серия сбоев | Circuit breaker открывается, тики пропускаются |

## Стек технологий

- **Python + FastAPI**: быстрый REST API и валидация через Pydantic
- **gRPC + protobuf**: контрактное межсервисное API из варианта
- **PostgreSQL**: надежное хранение данных задач
- **Docker Compose**: локальный запуск всей системы
- **Kubernetes**: rolling update без простоя для `tasks-app` и `web`

## Деплой и zero downtime

### Docker Compose (разработка)

```bash
docker compose up --build
```

### Kubernetes

Манифесты в `k8s/`:

- `tasks-app`: `replicas: 2`, `RollingUpdate` с `maxUnavailable: 0`, `maxSurge: 1`
- `readinessProbe` на `/ready`, `startupProbe` на `/health`
- Обновление: `kubectl rollout status deployment/tasks-app -n tasks-s15`

Подробнее: `k8s/README.md`

## Локальные адреса

- Dashboard: http://localhost:8080/
- REST: http://localhost:8276/api/tasks
- PostgreSQL: localhost:5432 (user/password/db: `tasks`)

## CI/CD

`.github/workflows/week-17-capstone.yml`: pytest, flake8, `docker compose build`.
