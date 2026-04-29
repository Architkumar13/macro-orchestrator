# Build context expected at the repository root so we can pull in
# packages/mock-fixtures alongside the orchestrator source.
FROM python:3.11-slim

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1

WORKDIR /app

RUN pip install --no-cache-dir uv

# Resolve dependencies first — caches well.
COPY apps/orchestrator/pyproject.toml apps/orchestrator/uv.lock ./
RUN uv sync --frozen --no-dev

# App source + Jinja templates for daily nudge emails.
COPY apps/orchestrator/app ./app
COPY apps/orchestrator/templates ./templates

# Fixtures live outside the orchestrator dir so we copy them to a stable
# absolute path; render.yaml sets MOCK_FIXTURES_DIR to match.
COPY packages/mock-fixtures /packages/mock-fixtures

EXPOSE 8000

CMD ["uv", "run", "uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
