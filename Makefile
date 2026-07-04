.PHONY: install dev test lint format docker-build docker-up docker-down clean

install:
	pip install -r requirements.txt

dev:
	uvicorn app.main:app --reload

test:
	pytest --cov=app tests/

lint:
	ruff check app/ tests/

format:
	ruff format app/ tests/

docker-build:
	docker compose build

docker-up:
	docker compose up -d

docker-down:
	docker compose down

clean:
	rm -rf __pycache__ .pytest_cache .coverage htmlcov .ruff_cache logs/*
