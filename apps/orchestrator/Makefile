.PHONY: dev test lint format clean

dev:
	uv run uvicorn app.main:app --reload --port 8000

test:
	uv run pytest -v

lint:
	uv run ruff check .
	uv run mypy app

format:
	uv run ruff format .
	uv run ruff check --fix .

clean:
	rm -rf .venv .pytest_cache .ruff_cache .mypy_cache
