FROM ghcr.io/astral-sh/uv:python3.12-bookworm-slim AS builder

ARG MODE=prod
ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PYTHON_DOWNLOADS=0 \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    MODE=$MODE


WORKDIR /app

COPY pyproject.toml uv.lock /app/

RUN --mount=type=cache,target=/root/.cache/uv \
    if [ "$MODE" = "dev" ]; then \
          uv sync --locked --no-install-project --group dev; \
    elif [ "$MODE" = "test" ]; then \
        uv sync --locked --no-install-project --group test --no-dev; \
    elif [ "$MODE" = "prod" ]; then \
        uv sync --locked --no-install-project --no-dev; \
    else \
        echo "Unknown MODE=$MODE" >&2; exit 1; \
    fi

COPY . /app

RUN --mount=type=cache,target=/root/.cache/uv \
    if [ "$MODE" = "dev" ]; then \
        uv sync --frozen --group dev; \
    elif [ "$MODE" = "test" ]; then \
        uv sync --frozen --group test --no-dev; \
    elif [ "$MODE" = "prod" ]; then \
        uv sync --frozen --no-dev; \
    else \
        echo "Unknown MODE=$MODE" >&2; exit 1; \
    fi  


FROM python:3.12-slim-bookworm


RUN apt-get update \
  && apt-get install -y --no-install-recommends curl \
  && rm -rf /var/lib/apt/lists/*

COPY --from=builder /app/ /app/

ENV PATH="/app/.venv/bin:$PATH"

WORKDIR /app

EXPOSE 8080

CMD alembic upgrade head && uvicorn src.presentation.api.main:app --host 0.0.0.0 --port 8080