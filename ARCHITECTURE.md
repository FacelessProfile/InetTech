# Архитектура capstone: tasks-s15

Код проекта: **tasks-s15** (вариант группы 432, student_id s15, неделя 17). Ресурс предметной области — **tasks** / **task**, дополнительное поле сущности — **due** (строка).

## Назначение

Минимальная система учёта задач с веб-интерфейсом для локальной разработки и демонстрации связки REST, gRPC, Docker Compose и базового CI.

## Микросервисы (3 компонента)

1. **tasks-svc-s15** (контейнер `tasks-container`, образ сервиса задач)
   - **REST (FastAPI)** на порту **8276**: префикс шлюза из варианта **`/api`**, маршрут **`/api/tasks`** — список и создание задач (поля: `id`, `title`, `due`).
   - **gRPC** `tasks.v1.TasksService` на порту **50051** — те же операции (`ListTasks`, `CreateTask`) для межсервисного доступа.
   - Хранилище: in-memory (процесс), без внешней БД — сознательно упрощено для учебного проекта.

2. **sync-worker** (второй микросервис)
   - Фоновый процесс на Python: периодически вызывает **gRPC ListTasks** у `tasks-svc-s15`, пишет результат в лог (имитация «синхронизации» или наблюдаемости без очереди сообщений).
   - Показывает слабую связанность: падение worker не влияет на REST API задач.

3. **web** (статический фронт + **nginx**)
   - Отдаёт студенческий dashboard (HTML/CSS/JS без фреймворков).
   - Проксирует **`/api/*`** на `tasks:8276`, что соответствует идее **API gateway** с префиксом `/api` из варианта.

## Протоколы и контракты

| Канал | Назначение |
|--------|------------|
| HTTP REST | Браузер и внешние клиенты через nginx → FastAPI. |
| gRPC `tasks.v1.TasksService` | Внутренний вызов из sync-worker; тот же контракт можно было бы отразить в GraphQL-схеме (тип `Task`, query `tasks`, mutation `createTask`) как надстройку — в этом репозитории GraphQL не поднят, остаётся в архитектурном слое как возможное расширение. |

## Наблюдаемость

- Логирование через стандартный модуль `logging` в сервисе задач и в sync-worker.
- Health: `GET /health` у сервиса задач.

## Kubernetes (из варианта, концептуально)

- Имя приложения: **tasks-app**, контейнер: **tasks-container**, проект: **tasks-s15**.
- В `docker-compose.yml` часть этих имён отражена через `container_name` и метки для связи с будущим Helm/manifest.

## Локальный запуск

Из каталога `weeks/week-17`:

```bash
docker compose up --build
```

- Dashboard: http://localhost:8080/  
- Прямой REST (отладка): http://localhost:8276/api/tasks  

Остановка: `Ctrl+C` или `docker compose down`.

## CI/CD

- **Монорепозиторий курса** (корень `distrib_systems_tasks`): workflow `.github/workflows/week-17-capstone.yml` — pytest и `docker compose build` с каталога `weeks/week-17`.
- **Отдельный репозиторий только с этой неделей**: скопируйте `weeks/week-17/.github/workflows/ci.yml` в корень своего репозитория в `.github/workflows/ci.yml` (или оставьте week-17 корнем git — тогда путь уже верный).

Pipeline: установка Python с кэшем pip, `pytest` в `services/tasks`, сборка образов `docker compose build`, загрузка артефакта с деревом проекта.
