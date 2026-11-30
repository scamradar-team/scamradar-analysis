# Base de datos privada

## Alcance y aislamiento

La base de datos de `analysis` contiene información privada, separada del
almacenamiento de los servicios `reports` y `tracking`. `analysis` administra
estas tablas mediante Alembic:

- `accounts`: cuentas y hashes de contraseñas.
- `cases`: casos privados asociados a una cuenta.
- `case_analyses`: resultado persistido de cada análisis de caso.
- `analysis_jobs`: trabajos y claves de idempotencia.
- `analysis_reports`: resultados e indicios asociados a trabajos.
- `outbox_events`: eventos pendientes y estado de publicación.
- `investigation_retries`: claves de reintento por cuenta y trabajo, sin duplicar informes.

El servicio consulta `reports` por su API gRPC; no crea ni modifica sus tablas.
`tracking` recibe eventos publicados desde outbox y conserva su propio
almacenamiento. No se comparten tablas entre estos servicios.

## Configuración

`DATABASE_URL` es obligatoria para migrar y ejecutar `analysis`. En Kubernetes,
`analysis-migrate` la recibe del Secret externo
`scamradar-analysis-secrets`, clave `DATABASE_URL`, igual que la configuración
de PostgreSQL. El Secret debe ser provisionado por el mecanismo seguro del
entorno; no guardes credenciales ni valores reales en Git, manifiestos o logs.
Las migraciones rechazan URLs vacías, mal formadas o con valores de ejemplo y
esperan hasta 30 segundos a que PostgreSQL acepte conexiones.

## Migración desde cero

1. Provisiona el Secret externo con la URL de PostgreSQL y las claves de
   configuración requeridas por el StatefulSet.
2. Aplica `../scamradar-bff/deploy/postgres/postgres-analysis.yaml` y espera a
   que el pod esté listo.
3. Aplica `../scamradar-bff/deploy/migrations/analysis-migrate.yaml`. El Job
   `analysis-migrate` ejecuta exactamente `alembic upgrade head` con la imagen
   de `analysis` y `DATABASE_URL` del Secret descrito arriba.
4. Comprueba el resultado con
   `kubectl -n scamradar wait --for=condition=complete job/analysis-migrate --timeout=300s`.
   Si el Job ya existe para otra ejecución, elimina solo ese Job completado y
   vuelve a aplicarlo.

Para desarrollo local, exporta una `DATABASE_URL` desde un gestor local de
secretos y ejecuta desde la raíz:

```bash
.venv/bin/python -m alembic upgrade head
```

## Comprobar persistencia tras reiniciar PostgreSQL

Antes del reinicio, crea un registro de prueba mediante `analysis` y anota su
identificador; consulta de forma segura su presencia en `accounts` o `cases`.
Comprueba que `postgres-analysis-data` está enlazado al StatefulSet y elimina
solo el pod `postgres-analysis-0` para que Kubernetes lo recree. Espera la
sonda de disponibilidad y verifica que el mismo identificador sigue presente.
No elimines el PVC: el almacenamiento persistente asociado conserva los datos
al recrearse el pod. Las tablas de `reports` y `tracking` no forman parte de
esta comprobación.

Resultados del reemplazo real de Pods y conservación de datos de negocio:
[regresión final](regression-sr-t022.md).
