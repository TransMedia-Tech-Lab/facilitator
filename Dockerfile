FROM ghcr.io/astral-sh/uv:python3.11-bookworm AS runtime

WORKDIR /app

COPY pyproject.toml uv.lock README.md ./
COPY src ./src

RUN uv sync --frozen --no-dev

ENV UV_PROJECT_ENVIRONMENT=.venv \\
    PYTHONPATH=/app/src

EXPOSE 8080

CMD ["uv", "run", "facilitator"]
