FROM python:3.12-slim

WORKDIR /service
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .

EXPOSE 50051
CMD ["sh", "-c", "alembic upgrade head && python -m app.grpc.server"]
