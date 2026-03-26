# Архитектура проекта

## Содержание

1. [Общий подход](#1-общий-подход)
2. [Карта репозитория](#2-карта-репозитория)
3. [Слои и ответственности](#3-слои-и-ответственности)
4. [Критичный поток: decide → event → report / guardrail](#4-критичный-поток-decide--event--report--guardrail)
5. [Ключевые архитектурные решения](#5-ключевые-архитектурные-решения)
6. [Ограничения и известные упрощения](#6-ограничения-и-известные-упрощения)

---

## 1. Общий подход

Бэкенд построен по принципам **Clean Architecture** с элементами **DDD (Domain-Driven Design)** и паттерном **CQRS**.

- Бизнес-логика сосредоточена в слое `domain` и не зависит от фреймворков.
- Use-кейсы (команды и запросы) живут в `application` и оркестрируют доменные объекты.
- `infrastructure` реализует интерфейсы, заявленные в `application`: репозитории, кэш, очередь, внешние сервисы.
- `presentation` — тонкий HTTP-слой на FastAPI, отвечающий за сериализацию и маршрутизацию.
- Внедрение зависимостей выполняется через **dishka** (IoC-контейнер).

```
         ┌──────────────────────┐
         │     presentation     │  HTTP (FastAPI + nginx)
         └──────────┬───────────┘
                    │ вызывает use-case
         ┌──────────▼───────────┐
         │     application      │  команды / запросы (CQRS)
         └──────────┬───────────┘
                    │ использует домен и порты
         ┌──────────▼───────────┐
         │       domain         │  сущности, value objects, политики
         └──────────────────────┘
                    ▲
                    │ имплементирует порты
         ┌──────────┴───────────┐
         │    infrastructure    │  PostgreSQL, ClickHouse, Redis, ARQ, внешние API
         └──────────────────────┘
```

---

## 2. Карта репозитория

```
ProdFinalIndiv26/
│
├── docker-compose.yml          # Оркестрация: postgres, clickhouse, redis, backend, worker, nginx
├── .env.example                # Шаблон переменных окружения
├── nginx/
│   └── nginx.conf              # Реверс-прокси → backend:8080
│
├── docs/
│   ├── ARCHITECTURE.md         # Архитектура
│   ├── RUNBOOK.md              # Инструкция запуска и тестирования
│   ├── COMPLIANCE_MATRIX.md    # Матрица задание-критерий-реализация
│   ├── GLOSSARY.md             # Глоссарий терминов предметной области (ubiqitouis language)
│   ├── С4_LEVEL_1.png          # C4 Context — внешние акторы и границы системы
│   ├── C4_LEVEL_2.png          # C4 Container — сервисы и их взаимодействия
│
└── backend/
    ├── Dockerfile
    ├── pyproject.toml          # Зависимости, ruff, mypy, pytest
    │
    └── src/
        │
        ├── domain/             # ─── ЯДРО: бизнес-логика без зависимостей ───
        │   ├── conflict_domain/    # Домены конфликтов экспериментов
        │   │   ├── services.py     # ConflictResolutionPolicy (mutual exclusion, priority, bid)
        │   │   └── value_objects/  # ConflictCandidate, ConflictPolicy
        │   ├── decision/           # Выдача вариантов
        │   │   ├── entities.py     # Decision — агрегат решения
        │   │   ├── policies.py     # ParticipationPolicy (max 3 concurrent, cooldown 5/7d)
        │   │   ├── services.py     # VariantSelector — SHA-256 bucket hash
        │   │   └── value_objects/  # DecisionId, FlagDecisionResult, SubjectContext, DecisionStatus
        │   ├── event/              # Каталог типов событий и вхождения
        │   ├── experiment/         # Агрегат эксперимента и ревью
        │   │   ├── entities.py     # Experiment, ExperimentRevision
        │   │   ├── exceptions.py   # InvalidExperimentTransitionError и др.
        │   │   └── value_objects/  # ExperimentStatus, Variant, ReviewAction
        │   ├── feature_flag/       # Агрегат фича-флага
        │   ├── guardrail/          # Guardrail-правила и триггеры
        │   │   └── entities/       # GuardrailTrigger (metric, threshold, action, triggered_at)
        │   ├── metric/             # Каталог метрик
        │   ├── notification/       # Домен правил уведомлений
        │   ├── report/             # Агрегат отчёта
        │   ├── targeting/          # Value objects для DSL-таргетинга
        │   └── user/               # Пользователи, роли, аппрувер-группы
        │
        ├── application/        # ─── USE-КЕЙСЫ (CQRS) ───
        │   ├── commands/           # Мутирующие операции
        │   │   ├── decision/make_decision/     # ← критичный путь: выдача варианта
        │   │   ├── event/batch_add_event_occurrences/  # приём пачки событий
        │   │   ├── experiment/     # create, update, submit_for_review, review,
        │   │   │                   # start, pause, resume, complete, reopen, archive
        │   │   ├── feature_flag/   # create, update, archive
        │   │   ├── guardrail/      # create, update, archive
        │   │   ├── metric/         # create, update
        │   │   ├── notification/   # create_rule, update_rule, delete_rule
        │   │   ├── report/generate_report/     # ← генерация отчёта по эксперименту
        │   │   └── user/           # create, authenticate, update, roles, approvers
        │   ├── queries/            # Запросы на чтение (без сайд-эффектов)
        │   │   ├── decision/       # get_decision
        │   │   ├── experiment/     # get_experiment, list_experiments
        │   │   ├── feature_flag/   # get, list
        │   │   ├── guardrail/      # get, list
        │   │   ├── metric/         # get, list
        │   │   ├── report/         # get_report
        │   │   └── user/           # get, list
        │   ├── interfaces/         # Абстракции: TargetingRuleParser, UnitOfWork
        │   └── ports/              # Порты: DecisionCache, DecisionLogWriter,
        │                           # GuardrailChecker, MetricRefresher, NotificationDispatcher
        │
        ├── infrastructure/     # ─── АДАПТЕРЫ (реализация портов) ───
        │   ├── auth/               # JWT (python-jose) + argon2 хэширование паролей
        │   ├── config/             # Pydantic Settings — чтение .env
        │   ├── di/                 # dishka IoC контейнер + провайдеры зависимостей
        │   ├── dsl/                # Таргетинг DSL
        │   │   ├── grammar.lark    # LALR-грамматика (AND/OR/NOT/IN/сравнения/типы)
        │   │   └── parser.py       # LarkTargetingRuleParser → TargetingRule
        │   ├── notifications/      # Каналы доставки уведомлений
        │   │   ├── dispatcher.py   # NotificationDispatcher (батчинг + flush)
        │   │   ├── telegram.py     # Telegram Bot API
        │   │   ├── slack.py        # Slack Incoming Webhooks
        │   │   └── email.py        # SMTP через aiosmtplib
        │   ├── persistence/
        │   │   ├── postgres/       # SQLAlchemy 2.0 async (asyncpg)
        │   │   │   ├── models/     # ORM-модели (26 таблиц)
        │   │   │   ├── repositories/ # Реализации репозиториев доменных агрегатов
        │   │   │   ├── gateways/   # Адаптеры для Unit of Work
        │   │   │   ├── queries/    # Реализации query-handler'ов (CQRS read-side)
        │   │   │   ├── mappers/    # ORM ↔ domain объекты
        │   │   │   └── migrations/ # Alembic миграции
        │   │   ├── clickhouse/     # asynch-драйвер
        │   │   │   ├── decision_log_writer.py   # Запись каждого decision в CH
        │   │   │   ├── occurrence_writer.py     # Запись event occurrences в CH
        │   │   │   ├── metric_log_writer.py     # Запись посчитанных метрик в CH
        │   │   │   ├── metric_log_reader.py     # Чтение накопленных метрик
        │   │   │   ├── metric_computer.py       # SQL-агрегации по событиям за окно
        │   │   │   ├── conflict_stats_computer.py
        │   │   │   └── query_builder.py         # Построитель SQL для метрик
        │   │   └── redis/
        │   │       └── decision_cache.py        # subject_id → decision_id (TTL)
        │   └── scheduler/
        │       └── worker.py       # ARQ-воркер: cron каждую минуту
        │                           #  • check_guardrails → MetricRefresher + GuardrailChecker
        │                           #  • flush_batched_notifications → NotificationDispatcher
        │
        └── presentation/       # ─── HTTP СЛОЙ ───
            └── api/
                ├── routes/
                │   ├── ops.py          # GET /health, GET /ready
                │   └── v1/             # Версионированные REST-эндпоинты
                │       ├── auth.py         # POST /auth/login, /auth/refresh
                │       ├── decisions.py    # POST /decisions/make, GET /decisions/{id}
                │       ├── events.py       # POST /event/type, POST /event/occurence
                │       ├── experiments.py  # CRUD + lifecycle transitions
                │       ├── feature_flags.py
                │       ├── guardrails.py
                │       ├── metrics.py
                │       ├── reports.py      # POST /reports/generate, GET /reports/{id}
                │       ├── users.py
                │       ├── notifications.py
                │       └── conflict_domains.py
                ├── middleware/
                │   └── logging.py      # StructlogMiddleware: request_id, method, path,
                │                       # status_code, duration_ms — JSON-формат
                ├── schemas/            # Pydantic v2 схемы запросов и ответов
                ├── dependencies/       # FastAPI Depends: CurrentUserId (JWT)
                └── exceptions.py       # BaseError + ErrorCode enum
```

---

## 3. Слои и ответственности

### 3.1 Domain

Содержит **агрегаты, value objects, доменные исключения и политики** — без зависимостей на инфраструктуру.

Ключевые доменные правила, закодированные явно:
- `ExperimentStatus` — конечный автомат переходов (допустимые переходы зашиты в методах агрегата, недопустимые бросают `InvalidExperimentTransitionError`).
- `ParticipationPolicy` — максимум 3 одновременных эксперимента на субъект; cooldown при 5 участиях за 7 дней (`policies.py`).
- `VariantSelector` — детерминированный выбор варианта через SHA-256: `bucket = int(sha256(f"{subject_id}:{experiment_id}")[:4]) / 2^32`, сравнивается с кумулятивными весами вариантов.
- `ConflictResolutionPolicy` — три стратегии разрешения конфликта в доменах: mutual exclusion, priority tiers, bid-based.

### 3.2 Application

Каждый use-case — отдельная директория с `handler.py`, `dto.py` и опционально `mapper.py`.

Команды используют **Unit of Work** для транзакционного сохранения агрегатов.  
Запросы обращаются напрямую к `QueryHandler`-интерфейсам (денормализованное чтение без доменных агрегатов).

### 3.3 Infrastructure

**PostgreSQL** — основное оперативное хранилище: пользователи, эксперименты, флаги, решения, события (метаданные), guardrail-триггеры, отчёты.

**ClickHouse** — аналитическое хранилище: каждое решение (`decision_log_writer`) и каждое event occurrence (`occurrence_writer`) записываются в ClickHouse. Метрики вычисляются через SQL-агрегации (`metric_computer`) и читаются при генерации отчётов.

**Redis** — кэш `subject_id → decision_id` (TTL) для идемпотентности `make_decision` + брокер очереди для ARQ.

**ARQ** — планировщик на базе Redis. Два cron-job'а каждую минуту:
1. `check_guardrails` — пересчитывает метрики за окно наблюдения, проверяет пороги, при срабатывании выполняет паузу/роллбэк.
2. `flush_batched_notifications` — доставляет накопленные уведомления в Telegram/Slack/Email.

**Targeting DSL** — собственный LALR-парсер на `lark` с явной грамматикой (`grammar.lark`). Поддерживает AND/OR/NOT, операторы `==`, `!=`, `IN`, `NOT IN`, `>`, `>=`, `<`, `<=`, типы string/number/bool/date.

### 3.4 Presentation

Тонкий слой: маппинг Pydantic-схем → DTO → use-case. Обработка доменных исключений через таблицы `_ERROR_MAP` в каждом роуте. `StructlogMiddleware` добавляет `request_id` в контекст каждого запроса и логирует старт/завершение с `duration_ms`.

---

## 4. Критичный поток: decide → event → report / guardrail

```
 Клиент/Продукт
      │
      │ POST /api/v1/decisions/make
      │  {subject_id, flag_keys, attributes}
      ▼
 MakeDecisionUseCase
  1. Загрузить флаги + активные ревизии экспериментов (PostgreSQL)
  2. Оценить принадлежность аудитории (VariantSelector.is_in_audience — SHA-256 bucket)
  3. Применить таргетинг DSL (LarkTargetingRuleParser)
  4. Разрешить конфликты доменов (ConflictResolutionPolicy)
  5. Применить политику участия (ParticipationPolicy — max 3, cooldown)
  6. Выбрать вариант (VariantSelector.select — SHA-256 bucket → cumulative weights)
  7. Сохранить Decision в PostgreSQL (Unit of Work)
  8. Записать Decision в ClickHouse (DecisionLogWriter) — асинхронно
  9. Обновить кэш в Redis (DecisionCache)
      │
      │ ← {decision_id, flags: [{flag_key, value, variant_name, is_experiment_applied}]}
      │
      │ POST /api/v1/event/occurence
      │  [{decision_id, event_type_key, event_id, event_time, subject_id, payload}]
      ▼
 BatchAddEventOccurrencesUsecase
  1. Валидация типов полей и обязательных полей (Pydantic)
  2. Дедупликация по event_id (PostgreSQL lookup)
  3. Проверка наличия экспозиции для событий с requires_exposure
  4. Запись в PostgreSQL (метаданные связи) + ClickHouse (occurrence_writer)
      │
      │ ← {accepted_count, duplicated_count, rejected_count, errors}
      │
      │ POST /api/v1/reports/generate
      │  {experiment_id, from_, to}
      ▼
 GenerateReportUsecase
  1. Загрузить конфигурацию эксперимента и его метрики
  2. Вычислить значения метрик через ClickHouse SQL-агрегации (MetricComputer)
  3. Загрузить guardrail-триггеры из PostgreSQL
  4. Загрузить conflict stats из ClickHouse
  5. Сохранить Report в PostgreSQL
      │
      │ ← {metric_results[{metric_id, variant_id, value}], guardrail_triggers, metric_dynamics}

 Параллельно — ARQ Worker (каждую минуту):
  check_guardrails:
  1. MetricRefresher: пересчитать метрики guardrails за окно наблюдения (ClickHouse)
  2. GuardrailChecker: сравнить с порогом
  3. При срабатывании: PauseExperimentUsecase или rollback + записать GuardrailTrigger
  4. NotificationDispatcher: flush уведомлений → Telegram/Slack/Email
```

---

## 5. Ключевые архитектурные решения

### 5.1 Разделение PostgreSQL и ClickHouse

**Проблема**: события могут приходить в большом объёме, и хранить их в реляционной БД — значит создавать проблемы с производительностью аналитических запросов.

**Решение**: PostgreSQL хранит оперативные данные (метаданные событий, решения, эксперименты). ClickHouse хранит все occurrences и служит движком для расчёта метрик через колоночные агрегации.

**Риск**: двойная запись (PostgreSQL + ClickHouse) не транзакционна. Сбой между двумя записями может привести к рассинхронизации.

### 5.2 SHA-256 bucket для детерминизма и stickiness

**Проблема**: нужно обеспечить, что один `subject_id` всегда попадает в один вариант при неизменной конфигурации.

**Решение**: `bucket = SHA-256(subject_id:experiment_id)[:4] / 2^32`. Это детерминированная функция от идентификаторов — без состояния, без кэша, воспроизводимая.

**Ограничение**: при изменении весов вариантов bucket меняет «попадание» — это ожидаемое поведение, задокументированное в ТЗ.

### 5.3 Таргетинг через собственный DSL (Lark LALR)

**Проблема**: нужен выразительный язык правил участия, который можно хранить как строку, интерпретировать и легко расширять.

**Решение**: явная LALR-грамматика в `grammar.lark`, трансформация AST через `TargetingTransformer`. Результат — граф объектов `DSLTerm`, который вычисляется методом `calculate(attributes)`.

**Риск**: сложные вложенные правила могут быть медленными на большом числе флагов.


### 5.4 ARQ как планировщик guardrail-проверок

**Проблема**: нужна периодическая проверка guardrails без встроенного планировщика.

**Решение**: ARQ cron-job каждую минуту. Брокер — тот же Redis, что используется для кэша.

**Ограничение**: гранулярность — 1 минута. Реакция на деградацию может занять до 60 секунд.

### 5.5 Конфликтные домены с тремя политиками

**Проблема**: несколько экспериментов на разных флагах могут конфликтовать по «поверхности» продукта.

**Решение**: сущность `ConflictDomain`, к которой привязываются эксперименты. При выдаче — `ConflictResolutionPolicy.resolve()` по трём политикам: mutual exclusion, priority tiers, bid-based.

---

## 6. Ограничения и известные упрощения

Одним из больших минусов исопльзования DDD в проектах является 
его сложность и понимаемость для новичков. 