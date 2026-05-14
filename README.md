# weather-service

Учебный **асинхронный** веб-сервис на **FastAPI**: избранные локации, синхронизация текущей погоды через **Open-Meteo** (без API-ключа), правила алертов по температуре и «уведомления» в виде записей в БД.

## Возможности

- Регистрация и вход, **JWT Bearer** для защищённых маршрутов.
- **SQLite** + **SQLAlchemy 2 async** (`aiosqlite`), ≥3 связанные сущности: пользователь → локации → снимки погоды; правила алертов → события уведомлений.
- **CRUD** для локаций и правил алертов, история снимков, список уведомлений и отметка прочитанным.
- Интеграция с внешним HTTP API (Open-Meteo), в тестах подменяется моком.
- Обработка ошибок валидации в едином JSON-формате.

## Требования

- Python **3.12+**
- [uv](https://docs.astral.sh/uv/) для зависимостей
- Docker / Docker Compose (опционально)

## Быстрый старт (локально)

```bash
cp env.example .env
# Отредактируйте .env: обязательно SECRET_KEY и при необходимости DATABASE_URL

uv sync --all-groups
uv run uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Документация OpenAPI: <http://127.0.0.1:8000/docs>

## Docker Compose

Создайте `.env` из `env.example` (нужен `SECRET_KEY`). Каталог `./data` примонтируется для файла SQLite.

```bash
docker compose up --build
```

Сервис слушает порт **8000**. В контейнере `DATABASE_URL` указывает на `/data/app.db` (переопределено в `docker-compose.yml`).

## Переменные окружения

| Переменная | Описание |
|------------|----------|
| `SECRET_KEY` | Секрет для подписи JWT (HS256) |
| `JWT_ALGORITHM` | По умолчанию `HS256` |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | Время жизни токена |
| `DATABASE_URL` | URL async SQLite, например `sqlite+aiosqlite:///./weather.db` |
| `WEATHER_API_BASE_URL` | Базовый URL API (по умолчанию Open-Meteo) |

## API (префикс `/api/v1`)

| Метод | Путь | Описание |
|--------|------|----------|
| POST | `/auth/register` | Регистрация |
| POST | `/auth/login` | Вход (JSON: `email`, `password`) → JWT |
| GET | `/users/me` | Текущий пользователь (Bearer) |
| GET | `/locations` | Список локаций |
| POST | `/locations` | Создать локацию |
| GET | `/locations/{id}` | Одна локация |
| PATCH | `/locations/{id}` | Обновить |
| DELETE | `/locations/{id}` | Удалить |
| POST | `/locations/{id}/sync` | Запрос погоды во внешнее API + запись снимка + проверка алертов |
| GET | `/locations/{id}/readings` | История снимков (`limit`, `offset`) |
| GET | `/alert-rules` | Список правил |
| POST | `/alert-rules` | Создать правило (нужен `min_temp_c` и/или `max_temp_c`) |
| GET | `/alert-rules/{id}` | Одно правило |
| PATCH | `/alert-rules/{id}` | Обновить |
| DELETE | `/alert-rules/{id}` | Удалить |
| GET | `/notifications` | События (`unread_only=true` опционально) |
| PATCH | `/notifications/{id}/read` | Отметить прочитанным |
| GET | `/health` | Проверка живости (без префикса `/api/v1`) |

Пример входа:

```bash
curl -s -X POST http://127.0.0.1:8000/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"you@example.com","password":"yourpassword"}'
```

Далее передавайте заголовок `Authorization: Bearer <access_token>`.

## Тесты и качество

```bash
uv run pytest          # покрытие пакета app, порог 70% в addopts
uv run pylint app      # конфигурация в pyproject.toml
```

## Структура проекта

- `app/main.py` — приложение и lifespan (создание таблиц).
- `app/core/` — настройки, безопасность, обработчики ошибок.
- `app/db/` — async-сессия, модели.
- `app/schemas/` — Pydantic-схемы.
- `app/integrations/weather_client.py` — клиент Open-Meteo.
- `app/services/` — синк погоды и срабатывание алертов.
- `app/api/v1/` — роутеры.

## Примечания

- Таблицы создаются при старте (`create_all`). Для продакшена обычно используют миграции (Alembic).
- Пароли хранятся как bcrypt-хеш.
- Внешний API в тестах не вызывается: используется `httpx.MockTransport` через подмену зависимости `get_weather_client`.
