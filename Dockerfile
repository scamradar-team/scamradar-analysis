FROM python:3.12-slim

WORKDIR /service
RUN groupadd --system app && useradd --system --gid app --home-dir /service app
COPY requirements.txt .
RUN pip install --no-cache-dir --requirement requirements.txt
COPY --chown=app:app . .

EXPOSE 50051
USER app
CMD ["sh", "-c", "alembic upgrade head && exec python -m app.grpc.server"]
