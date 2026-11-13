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

4. Puedes verificar la base de datos ejecutando consultas directas o usando un cliente PostgreSQL. El proyecto está preparado para usar variables de entorno y una configuración centralizada en `app/config.py`.

## Seguridad

- No se almacenan contraseñas en texto plano.
- Las credenciales de la base de datos se leen desde variables de entorno o desde el archivo `.env` local, nunca desde código fuente.
- La capa de modelos exige que cada caso esté asociado a una cuenta y que el atributo `is_private` permanezca en `true`.

## Estado

El repositorio se encuentra en la fase inicial de modelado y migración del dominio principal. Las primeras tablas de cuentas y casos privados ya están preparadas para ser usadas por el microservicio.

## Motor de reglas de análisis

El motor puro `app.analysis.analyze_offer(text)` evalúa solicitudes de credenciales o códigos, presión temporal y anticipos o pagos fuera del canal oficial. Devuelve un `AnalysisResult` con puntaje de 0 a 100, versión, reglas activadas y fragmentos de evidencia. Cada regla aporta su peso una sola vez (50, 20 y 40 puntos, respectivamente); la suma se limita a 100.

Las señales no deben interpretarse aisladamente como prueba de fraude y el resultado no certifica seguridad. El motor procesa texto localmente, sin llamadas a bases de datos ni servicios externos.
