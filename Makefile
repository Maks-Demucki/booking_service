PY_SRCS=src

MANAGE = poetry run python manage.py

.PHONY: lint fmt type start stop collectstatic test

lint:
	poetry run ruff check $(PY_SRCS) --fix

fmt:
	poetry run ruff format $(PY_SRCS)

type:
	poetry run mypy $(PY_SRCS)

run:
	docker compose up --build -d

stop:
	docker compose down

collectstatic:
	$(MANAGE) collectstatic --noinput
test:
	docker compose exec backend poetry run pytest

check: lint fmt type
