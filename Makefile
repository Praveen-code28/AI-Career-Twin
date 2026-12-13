.PHONY: help install run test lint format check migrate migrate-down migrate-new docker-build docker-up docker-down docker-logs

PYTHON ?= python
ALEMBIC ?= $(PYTHON) -m alembic

help:
	@echo "install       Install runtime and development dependencies"
	@echo "run           Start the API on the configured host/port"
	@echo "test          Run the test suite"
	@echo "lint          Run ruff"
	@echo "format        Format the codebase with ruff"
	@echo "check         Lint, format check and tests (CI friendly)"
	@echo "migrate       Apply database migrations (alembic upgrade head)"
	@echo "migrate-down  Revert the last migration"
	@echo "migrate-new   Create a migration (make migrate-new M='message')"
	@echo "docker-build  Build the API image"
	@echo "docker-up     Start Postgres + Ollama + API with docker compose"
	@echo "docker-down   Stop docker compose services"
	@echo "docker-logs   Follow the API container logs"

install:
	$(PYTHON) -m pip install -r requirements.txt
	$(PYTHON) -m pip install pytest pytest-asyncio ruff

run:
	$(PYTHON) -m app.cli

test:
	$(PYTHON) -m pytest

lint:
	$(PYTHON) -m ruff check app tests

format:
	$(PYTHON) -m ruff format app tests
	$(PYTHON) -m ruff check app tests --fix

check:
	$(PYTHON) -m ruff check app tests
	$(PYTHON) -m ruff format --check app tests
	$(PYTHON) -m pytest

migrate:
	$(ALEMBIC) upgrade head

migrate-down:
	$(ALEMBIC) downgrade -1

migrate-new:
	$(ALEMBIC) revision --autogenerate -m "$(M)"

docker-build:
	docker build -t careertwin-ai:local .

docker-up:
	docker compose up --build -d

docker-down:
	docker compose down

docker-logs:
	docker compose logs -f api
