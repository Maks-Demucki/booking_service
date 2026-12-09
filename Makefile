PY_SRCS=src

MANAGE = poetry run python manage.py

.PHONY: lint fmt type run collectstatic test

lint:
	poetry run ruff check $(PY_SRCS) --fix

fmt:
	poetry run ruff format $(PY_SRCS)

type:
	poetry run mypy $(PY_SRCS)

run:
	$(MANAGE) runserver

collectstatic:
	$(MANAGE) collectstatic --noinput
test:
	poetry run pytest

check: lint fmt type
