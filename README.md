# Warehouse services

Два асинхронных сервиса для складских операций:

- `inventory_api` — HTTP API, запись операций, расчёт остатков, публикация событий в Redis
- `analytics_worker` — подписка на Redis pub/sub, обновление агрегатов в `stock_agg`

## Структура проекта

```
Test_warehouse/
├── .env / .env.example       # секреты и настройки
├── docker-compose.yml        # PostgreSQL + Redis
├── pyproject.toml            # зависимости, сборка whl
├── migrations/               # SQL-миграции
├── tests/                    # тесты
├── shared/                   # общий слой (оба сервиса)
│   ├── config.py
│   ├── events.py
│   ├── redis_client.py
│   └── db/
│       ├── tables.py         # описание таблиц
│       └── engine.py         # подключение + create_all
├── inventory_api/            # сервис 1: HTTP API
│   ├── main.py
│   ├── handlers/             # aiohttp routes
│   ├── services/             # бизнес-логика
│   ├── repositories/         # SQLAlchemy Core
│   └── publishers/           # Redis pub
└── analytics_worker/         # сервис 2: фоновый worker
    ├── main.py
    ├── subscribers/          # Redis sub
    ├── services/
    └── repositories/
```

## Быстрый старт

### 1. Инфраструктура

```bash
docker compose up -d
```

### 2. Переменные окружения

```bash
copy .env.example .env        # Windows
```

### 3. Установка

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -e ".[dev]"
```

### 4. Запуск (два терминала)

```bash
analytics-worker
inventory-api
```

API: http://localhost:8080

### 5. Примеры

```powershell
Invoke-RestMethod -Method POST -Uri "http://localhost:8080/receipts" `
  -ContentType "application/json" `
  -Body '{"sku":"A-100","qty":50,"warehouse":"WH-1"}'

Invoke-RestMethod "http://localhost:8080/stock?warehouse=WH-1"
```

## Тесты и сборка

```bash
pytest
python -m build
```
