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
sus referencias y publica `AnalysisCompleted` después de guardar el resultado.
Los fallos de Reports o RabbitMQ se informan explícitamente. No se visitan enlaces.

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

## Eventos hacia Tracking

`app.events.publisher.EventPublisher` publica JSON persistente al exchange durable
`scamradar.events` (tipo `topic`), usando `analysis.completed.v1` por defecto,
publisher confirms y `message_id` igual al `eventId` estable del JSON. Los errores
transitorios se reintentan con el mismo ID para
permitir deduplicación del consumidor; al agotar los intentos se lanza
`EventUnavailableError`. No incluye moderación ni envío de notificaciones.

## Trabajos e informes MCP

La migración `c15f0b37a9d2` crea `analysis_jobs` y `analysis_reports`; la migración siguiente añade hash de solicitud y unicidad de clave por cuenta. Cases ofrece
RPCs para crear, consultar, iniciar, completar y fallar investigaciones. Los
trabajos conservan solicitud y estado; el informe conserva resultado y evidencias.
Los estados son `PENDING`, `RUNNING`, `COMPLETED` y `FAILED`; una clave repetida con el mismo payload devuelve el trabajo existente y otro payload genera conflicto.
Cada llamada verifica la cuenta propietaria y deniega el acceso a otras cuentas.
El llamador debe obtener `account_id` de la identidad autenticada, nunca de un
`user_id` de la petición.

## Variables de integración

Configura `REPORTS_GRPC_TARGET`, `REPORTS_GRPC_TIMEOUT_SECONDS` y `REPORTS_GRPC_MAX_RETRIES`,
además de `RABBITMQ_URL`, `TRACKING_EXCHANGE`,
`ANALYSIS_COMPLETED_ROUTING_KEY`,
`RABBITMQ_TIMEOUT_SECONDS` y `RABBITMQ_MAX_RETRIES`. Compose requiere también
`POSTGRES_PASSWORD`, `DATABASE_URL`, `INTERNAL_AUTH_TOKEN`,
`RABBITMQ_DEFAULT_USER` y `RABBITMQ_DEFAULT_PASSWORD`; no se versionan valores
secretos. Valida el archivo con `docker compose config --quiet`, sin iniciar
contenedores. Las pruebas usan `.venv/bin/pytest` y SQLite en memoria.
