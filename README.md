# ScamRadar Analysis

ScamRadar Analysis es un microservicio desarrollado en Python para gestionar casos de investigación, evaluar riesgos, conservar evidencias y generar informes operativos para analistas y revisores. El servicio está pensado para trabajar con información sensible de forma privada y controlada, con modelos de dominio separados para cuentas y casos.

## Propósito del microservicio

- Gestionar cuentas de usuario con roles y autenticación segura.
- Crear y mantener casos privados asociados a una cuenta específica.
- Apoyar la lógica de análisis y reglas versionadas para revisión de alertas.
- Registrar evidencias y resultados de investigación para su posterior consumo.
- Generar informes estructurados para soporte operativo o auditoría.

## Estructura del proyecto

```text
.
├── README.md
├── .env.example
├── .gitignore
├── docker-compose.yml
├── requirements.txt
├── app/
│   ├── __init__.py
│   ├── analysis/
│   │   ├── __init__.py
│   │   ├── engine.py
│   │   └── models.py
│   ├── config.py
│   ├── db/
│   │   ├── __init__.py
│   │   └── session.py
│   └── models/
│       ├── __init__.py
│       ├── base.py
│       ├── account.py
│       └── case.py
├── alembic/
│   ├── README
│   ├── env.py
│   ├── script.py.mako
│   └── versions/
├── alembic.ini
└── .env
```

## Entorno local

1. Crea un archivo `.env` a partir de `.env.example` y ajusta solo los valores de ejemplo.
2. Levanta PostgreSQL con Docker:

```bash
docker compose up -d postgres
```

3. Ejecuta las migraciones con Alembic:

```bash
export $(grep -v '^#' .env | xargs)
alembic upgrade head
```

Cuando ejecutes Alembic desde el host, usa `localhost` en `DATABASE_URL`; el hostname `postgres` del ejemplo es para Docker Compose.

4. Puedes verificar la base de datos ejecutando consultas directas o usando un cliente PostgreSQL. El proyecto está preparado para usar variables de entorno y una configuración centralizada en `app/config.py`.

## Seguridad

- No se almacenan contraseñas en texto plano.
- Las credenciales de la base de datos se leen desde variables de entorno o desde el archivo `.env` local, nunca desde código fuente.
- La capa de modelos exige que cada caso esté asociado a una cuenta y que el atributo `is_private` permanezca en `true`.

## API gRPC de cuentas para el BFF

1. Copia `.env.example` a `.env` y configura `INTERNAL_AUTH_TOKEN` con un valor aleatorio privado. Ajusta `DATABASE_URL` si cambias las credenciales de PostgreSQL.
2. Desde la raíz del proyecto, levanta PostgreSQL y el servicio gRPC:

```bash
docker compose up --build -d
```

El servicio escucha por defecto en el puerto `50051` (variable `GRPC_PORT`). En el contenedor, `DATABASE_URL` debe apuntar al host `postgres`. Al iniciar, `analysis-grpc` aplica las migraciones Alembic antes de aceptar llamadas.

Todas las llamadas requieren los metadatos gRPC `x-internal-token` con el mismo valor configurado en `INTERNAL_AUTH_TOKEN`. El cliente BFF debe enviar este metadato en cada llamada, por ejemplo `(("x-internal-token", token),)`. Las variables requeridas para el servicio son `INTERNAL_AUTH_TOKEN`, `DATABASE_URL` y `GRPC_PORT`.

## Estado

El servicio conserva las cuentas y casos privados existentes y ofrece las integraciones descritas abajo.

## Motor de reglas de análisis

El motor puro `app.analysis.analyze_offer(text)` evalúa solicitudes de credenciales o códigos, presión temporal y anticipos o pagos fuera del canal oficial. Devuelve un `AnalysisResult` con puntaje de 0 a 100, versión, reglas activadas y fragmentos de evidencia. Cada regla aporta su peso una sola vez (50, 20 y 40 puntos, respectivamente); la suma se limita a 100.

Las señales no deben interpretarse aisladamente como prueba de fraude y el resultado no certifica seguridad. El motor procesa texto localmente, sin llamadas a bases de datos ni servicios externos.

## Casos privados y resultado inicial

El servidor del puerto 50051 también registra `scamradar.cases.v1.Cases`, definido
en [protos/cases.proto](protos/cases.proto). Expone CreateCase, GetCase y GetAnalysis.
Requiere la credencial interna existente y la identidad generada por el BFF;
ninguna petición de casos admite un propietario elegido por el cliente.

Se añaden texto de oferta, enlace opcional, vendedor declarado, dominio y estado.
El análisis consulta antecedentes pendientes y validados por dominio, incorpora
sus referencias y persiste el evento `AnalysisCompleted` en outbox junto con el
resultado. El despacho a RabbitMQ ocurre después del commit y es recuperable.
No se visitan enlaces.

- [Contrato y seguridad](protos/README.md): mensajes, metadata y errores.
- [Lógica de casos](app/cases/README.md): validación, persistencia e interpretación del resultado.
- [Modelos](app/models/README.md) y [migración](alembic/versions/README.md): datos y compatibilidad.
- [Pruebas](tests/README.md): entorno Docker aislado con PostgreSQL temporal.

## Consultas de antecedentes gRPC

`app.grpc.reports_client.ReportsClient` consume `Reports.ListReportHistory` según
`protos/reports.proto`. `normalize_domain` recorta espacios y punto final,
normaliza a minúsculas e IDNA antes de cada consulta. La respuesta separa
pendientes y validados, sus recuentos y las referencias de evidencia; descartados
no se incluyen. `UNAVAILABLE` y `DEADLINE_EXCEEDED` se reintentan de forma
acotada. Al agotarlos se lanza `ReportsUnavailableError`; otros errores gRPC
también son explícitos y nunca se convierten en cero antecedentes.

## Contratos de eventos e investigaciones

El envelope de `AnalysisCompleted`, la recuperación outbox, los límites del RPC
de investigaciones y las diferencias respecto al BFF están descritos en
[docs/contracts.md](docs/contracts.md). El worker, los reintentos y el apagado
están documentados en [docs/outbox.md](docs/outbox.md). La entrega es al menos
una vez; el consumidor debe deduplicar usando `eventId`.

- [Arquitectura, migraciones, pruebas y contenedor](docs/architecture.md).
- [Base de datos privada, migraciones y persistencia](docs/database.md).

## Variables de integración

Configura `REPORTS_GRPC_TARGET`, `REPORTS_GRPC_TIMEOUT_SECONDS` y `REPORTS_GRPC_MAX_RETRIES`,
además de `RABBITMQ_URL`, `TRACKING_EXCHANGE`,
`ANALYSIS_COMPLETED_ROUTING_KEY`,
`RABBITMQ_TIMEOUT_SECONDS` y `RABBITMQ_MAX_RETRIES`. Compose requiere también
`POSTGRES_PASSWORD`, `DATABASE_URL`, `INTERNAL_AUTH_TOKEN`,
`RABBITMQ_DEFAULT_USER` y `RABBITMQ_DEFAULT_PASSWORD`; no se versionan valores
secretos. Valida el archivo con `docker compose config --quiet`, sin iniciar
contenedores. La suite y CI usan PostgreSQL real en Docker. Procedimiento y cobertura en
[docs/quality.md](docs/quality.md).


## Automatización y calidad

El pipeline usa PostgreSQL, aplica migraciones, exige al menos 60 % de cobertura,
construye la imagen y comprueba su arranque con llamadas gRPC reales. No publica
imágenes ni despliega automáticamente. Ver [guía de calidad](docs/quality.md) y
[automatización](.github/workflows/README.md).
- [Cierre de regresión y pipelines (SR-T022)](docs/regression-sr-t022.md)
