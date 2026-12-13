.PHONY: up down migrate test lint clean ui

# Default environment file
ENV_FILE ?= .env

up:
	docker compose --env-file $(ENV_FILE) up -d

down:
	docker compose --env-file $(ENV_FILE) down

migrate:
	alembic upgrade head

test:
	pytest tests/ -v

test-invariants:
	pytest tests/invariants/ -v

lint:
	ruff check .
	mypy server/

clean:
	docker compose down -v
	rm -rf __pycache__ .pytest_cache .mypy_cache

clean-data:
	python scripts/clean_slate.py
