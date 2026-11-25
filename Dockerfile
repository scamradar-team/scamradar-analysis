FROM python:3.12-slim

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
