# Cierre de Regresión y Pipelines — SR-T022 (`scamradar-analysis`)

## 1. Corrección de Pipeline CI
- Se corrigió `.github/workflows/ci.yml` moviendo `CI_ENV_FILE` desde el bloque `env` del job al primer step mediante `$GITHUB_ENV` (`echo "CI_ENV_FILE=$RUNNER_TEMP/analysis-ci.env" >> "$GITHUB_ENV"`), eliminando el error `Unrecognized named-value: 'runner'`.
- Umbral de cobertura mantenido en `>= 60 %` sin reconstruir el pipeline.

## 2. Regresión de Contratos, Permisos y Estados
- **Paginación y aislamiento por cuenta (`account_id`):** Se corrigió la comparación de cursores en `app/cases/service.py` (`or_`/`and_`) y la normalización UTC en `app/cases/cursor.py`, validando aislamiento estricto entre cuentas y rechazo de cursores alterados o ajenos.
- **Reglas y estados:** Verificada la creación de casos en estado `COMPLETED`, validación de entradas (`BAD_USER_INPUT`), autenticación (`UNAUTHENTICATED`) y consulta de historial por dominio.
- **Contratos gRPC y eventos:** Validados `CaseService` y la emisión de `AnalysisCompleted` (`schema_version=1`).

## 3. Persistencia, Manejo de Errores y Pendientes
- **Persistencia:** Esquema gestionado por Alembic (`docs/database.md`) sobre PostgreSQL privado con reintentos acotados.
- **Manejo de errores:** Eventos registrados en `outbox_events` con despacho transaccional y bloqueo `FOR UPDATE SKIP LOCKED` ante fallos temporales del broker.
- **Pendientes reales:** Ejecutar validación extremo a extremo con `bff`, `reports` y `tracking` en el entorno integrado desplegado.
