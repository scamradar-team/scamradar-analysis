FROM python:3.12-slim@sha256:2f17fc044b579bab302c2e8054d3a686e2cb9a83de48e70534b94cd8ebbe06a9

WORKDIR /service
RUN groupadd --system app && useradd --system --gid app --home-dir /service app
COPY requirements.txt .
RUN pip install --no-cache-dir --requirement requirements.txt
COPY --chown=app:app app/ ./app/
COPY --chown=app:app alembic/ ./alembic/
COPY --chown=app:app alembic.ini ./alembic.ini
COPY --chown=app:app scripts/ ./scripts/
COPY --chown=app:app protos/ ./protos/

EXPOSE 50051
USER app
CMD ["sh", "-c", "alembic upgrade head && exec python -m app.grpc.server"]
