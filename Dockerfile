FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    POETRY_NO_INTERACTION=1 \
    POETRY_VIRTUALENVS_CREATE=false

WORKDIR /app

RUN pip install --no-cache-dir "poetry==2.4.1" \
    && useradd --create-home --uid 10001 app \
    && mkdir -p /app/logs \
    && chown -R app:app /app

COPY pyproject.toml poetry.lock ./
RUN poetry install --with dev --no-root --no-ansi

COPY --chown=app:app manage.py ./
COPY --chown=app:app src ./src
COPY --chown=app:app .env.example ./.env.example
COPY --chown=app:app pytest.ini ./

USER app

EXPOSE 8000

CMD ["poetry", "run", "python", "manage.py", "runserver", "0.0.0.0:8000"]
