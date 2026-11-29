# Arquitectura y operación

## Módulos principales

- `app.cases.service.CaseService`: `create` valida y persiste el caso, análisis y evento; `get` y `analysis` consultan por `account_id`.
- `app.cases.validation.validate_offer` valida la oferta y normaliza el dominio; `app.cases.snapshot.build_snapshot` produce el resultado persistible.
- `app.analysis.engine.analyze_offer` evalúa reglas locales; `app.analysis.job_store.JobStore` administra idempotencia, propiedad y transiciones de trabajos.
- `app.grpc.server.serve` inicia el servidor; `CasesServicer` traduce RPCs y errores, `AccountServicer` atiende cuentas y `InvestigationJobMethods` expone trabajos. Los contratos están en `protos/`.
- `app.events.outbox.process_outbox` publica y reintenta eventos; `OutboxWorker` despacha eventos pendientes y `EventPublisher` los envía a RabbitMQ.

## Migraciones

La cadena única, de más antigua a más reciente, es:

`dcd0ef340141` (esquema inicial) → `a813f4021c5e` (rol de cuenta) → `b6427a1d3e90` (ofertas privadas) → `c15f0b37a9d2` (trabajos de análisis) → `f02a8b7c61de` (idempotencia por cuenta) → `91be30ac5f27` (outbox e investigaciones) → `3c6f91a2d8e4` (reintentos outbox) → `7d4b2a190e63` (consistencia de investigaciones).

Configura `DATABASE_URL` en el entorno y ejecuta desde la raíz:

```bash
.venv/bin/python -m alembic upgrade head
```

Para revertir una migración: `.venv/bin/python -m alembic downgrade -1`.

## Pruebas y contenedor

Las versiones de dependencias están fijadas en requirements.txt; la suite completa
se ejecuta con PostgreSQL real en Docker, igual que CI. SQLite no valida las
transacciones, migraciones ni fechas de PostgreSQL y no es la base de CI.
Comandos y controles de fallo/cobertura: [quality.md](quality.md).

Construye la imagen:

```bash
docker build -t scamradar-analysis:ci .
```

El contenedor corre como usuario no-root, escucha en `50051` y carga configuración del entorno al iniciar. `.env` está excluido de la imagen; configura externamente `DATABASE_URL`, `INTERNAL_AUTH_TOKEN` y `RABBITMQ_URL` (y conecta PostgreSQL y RabbitMQ disponibles), luego:

```bash
docker run --rm --name scamradar-analysis -p 50051:50051 --env DATABASE_URL --env INTERNAL_AUTH_TOKEN --env RABBITMQ_URL scamradar-analysis:ci
```

Detén el contenedor con `Ctrl-C`; `--rm` elimina el contenedor al salir.
