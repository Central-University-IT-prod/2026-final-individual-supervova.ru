# Runbook запуска и проверки проекта

## Содержание

1. [Предусловия](#1-предусловия)
2. [Переменные окружения](#2-переменные-окружения)
3. [Запуск через Docker Compose](#3-запуск-через-docker-compose)
4. [Проверка работоспособности](#4-проверка-работоспособности)
5. [Запуск тестов](#5-запуск-тестов)
6. [Линтинг и форматирование](#6-линтинг-и-форматирование)

---

## 1. Предусловия

Для запуска проекта необходимы:

docker, docker-compose, curl

Для запуска тестов дополнительно:

| Инструмент | Версия | Назначение |
|---|---|---|
| Python | 3.12+ | Среда выполнения |
| uv | последняя | Управление зависимостями и окружением |

---

## 2. Переменные окружения

Проект конфигурируется через файл `.env` в корне репозитория. Шаблон со всеми поддерживаемыми переменными находится в `.env.example`.

### Копирование шаблона

```bash
cp .env.example .env
```

Для запуска через Docker Compose дополнительных изменений не требуется — значения по умолчанию из `.env.example` достаточны. При необходимости смените `JWT_SECRET` и учётные данные администратора.

### Описание переменных

**PostgreSQL** — основная реляционная база данных:

| Переменная | Значение по умолчанию | Описание |
|---|---|---|
| `POSTGRES_HOST` | `postgres` | Хост (имя сервиса в compose) |
| `POSTGRES_PORT` | `5432` | Порт |
| `POSTGRES_USER` | `myuser` | Пользователь |
| `POSTGRES_PASSWORD` | `mypassword` | Пароль |
| `POSTGRES_DB` | `mydatabase` | Имя базы данных |
| `POSTGRES_ECHO` | `false` | Логирование SQL-запросов |

**ClickHouse** — аналитическая база данных (метрики экспериментов):

| Переменная | Значение по умолчанию | Описание |
|---|---|---|
| `CLICKHOUSE_HOST` | `clickhouse` | Хост (имя сервиса в compose) |
| `CLICKHOUSE_PORT` | `9000` | Порт (native protocol) |
| `CLICKHOUSE_USER` | `myuser` | Пользователь |
| `CLICKHOUSE_PASSWORD` | `mypassword` | Пароль |
| `CLICKHOUSE_DB` | `mydatabase` | Имя базы данных |

**Redis** — кэш и очередь фоновых задач:

| Переменная | Значение по умолчанию | Описание |
|---|---|---|
| `REDIS_HOST` | `redis` | Хост (имя сервиса в compose) |
| `REDIS_PORT` | `6379` | Порт |

**Прочие**:

| Переменная | Значение по умолчанию | Описание |
|---|---|---|
| `JWT_SECRET` | `change-me-in-production` | Секрет для подписи JWT-токенов |
| `ENVIRONMENT` | `prod` | Режим запуска (`prod` / `dev`) |
| `ADMIN_USERNAME` | `admin` | Логин начального администратора |
| `ADMIN_EMAIL` | `admin@example.com` | Email начального администратора |
| `ADMIN_PASSWORD` | `AdminPass1!` | Пароль начального администратора |
| `TELEGRAM_BOT_TOKEN` | `1234567890:ABC-DEF1234ghIkl-zyxw54321` | Токен Telegram-бота для уведомлений |

> Переменные `POSTGRES_HOST`, `CLICKHOUSE_HOST`, `REDIS_HOST` при запуске через Docker Compose переопределяются самим compose на имена сервисов (`postgres`, `clickhouse`, `redis`) — значения из `.env` для этих ключей игнорируются.

---

## 3. Запуск через Docker Compose

### Состав сервисов

| Сервис | Образ | Роль |
|---|---|---|
| `postgres` | `postgres:16` | Основная БД |
| `clickhouse` | `clickhouse/clickhouse-server:latest` | Аналитическая БД |
| `redis` | `redis:7` | Кэш и брокер задач |
| `backend` | сборка из `./backend` | FastAPI-приложение |
| `worker` | сборка из `./backend` | ARQ-воркер фоновых задач |
| `nginx` | `nginx:1.27-alpine` | Реверс-прокси, порт `80` |

### Команды запуска

**Шаг 1.** Скопировать файл переменных окружения (если ещё не сделано):

```bash
cp .env.example .env
```

**Шаг 2.** Собрать образы и запустить все сервисы в фоновом режиме:

```bash
docker compose up -d --build
```

**Шаг 3.** Дождаться готовности. Все сервисы имеют healthcheck; backend поднимается после того, как postgres, clickhouse и redis перейдут в состояние `healthy`. Nginx стартует только после готовности backend.

Проверить статус:

```bash
docker compose ps
```

Ожидаемый вывод — все сервисы в состоянии `Up (healthy)` или `Up`.

Посмотреть логи backend:

```bash
docker compose logs -f backend
```

### Остановка

```bash
docker compose down
```

Для полной очистки (включая тома с данными):

```bash
docker compose down -v
```

---

## 4. Проверка работоспособности

После запуска API доступно на `http://localhost` (порт 80, через nginx).

### Liveness — процесс жив

```bash
curl -i http://localhost/api/health
```

Ожидаемый ответ: `HTTP/1.1 200 OK`

### Readiness — приложение готово принимать запросы

```bash
curl -i http://localhost/api/ready
```

Ожидаемый ответ: `HTTP/1.1 200 OK`

> Готовность должна наступить не позднее **180 секунд** после `docker compose up -d`.

### Swagger UI

```
http://localhost/api/docs
```

---

## 5. Запуск тестов

Тесты запускаются локально (вне Docker) с помощью `uv`. Для работы тестов требуются запущенные инфраструктурные сервисы (PostgreSQL, ClickHouse, Redis), доступные с локального хоста.

### Установка uv

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

После установки убедитесь, что `uv` доступен в PATH:

```bash
uv --version
```

### Установка зависимостей

Перейдите в директорию `backend/` и синхронизируйте окружение вместе с тестовыми зависимостями:

```bash
cd backend
uv sync --group test
```

### Настройка .test.env

Тесты читают конфигурацию из файла `backend/.test.env`. Он должен указывать на доступные с локального хоста инфраструктурные сервисы.

Создайте файл `backend/.test.env` на основе примера ниже, подставив актуальные хост и порты:

```bash
# backend/.test.env

POSTGRES_HOST=localhost
POSTGRES_PORT=5432
POSTGRES_USER=postgres
POSTGRES_PASSWORD=postgres
POSTGRES_DB=prodIndividualTest
POSTGRES_ECHO=false

CLICKHOUSE_HOST=localhost
CLICKHOUSE_PORT=9000
CLICKHOUSE_USER=myuser
CLICKHOUSE_PASSWORD=mypassword

REDIS_HOST=localhost
REDIS_PORT=6379

JWT_SECRET=test-secret
```

> Если инфраструктура поднята через `docker compose`, проброс портов по умолчанию не настроен. Добавьте секцию `ports` к нужным сервисам в `docker-compose.yml` или используйте отдельный compose-файл для тестов с явными маппингами портов.

### Запуск тестов

```bash
cd backend
uv run python -m pytest
```

pytest автоматически подгружает `backend/.test.env` (настроено в `pyproject.toml` через `pytest-dotenv`) и генерирует отчёт о покрытии в терминале и в директории `htmlcov/`.

Дополнительные флаги:

```bash
# Подробный вывод по каждому тесту
uv run python -m pytest -v

# Только конкретная директория с тестами
uv run python -m pytest tests/unit/
```

---

## 6. Линтинг и форматирование

Выполняются из директории `backend/` с помощью `ruff`.

### Линтинг

```bash
cd backend
uv run ruff check src
```

### Форматирование

```bash
cd backend
uv run ruff format src
```

