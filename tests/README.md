# Verificación del servicio

Los tests originales de modelos, motor y cuentas se conservan. `cases/` añade
pruebas de oferta privada, transporte gRPC, persistencia y migración sobre PostgreSQL.
No usar una base con información de trabajo: el fixture original limpia cuentas/casos.

## Docker aislado

Desde la raíz del repositorio, generar una configuración temporal sin imprimir secretos:

```bash
python3 - <<'PY'
from pathlib import Path
import os, secrets, tempfile
folder = Path(tempfile.mkdtemp(prefix='scamradar-cases-', dir='/private/tmp'))
env = folder / 'verification.env'
env.write_text(
    f'CASE_TEST_PASSWORD={secrets.token_hex(24)}\n'
    f'CASE_TEST_INTERNAL_TOKEN={secrets.token_hex(32)}\n'
)
os.chmod(env, 0o600)
print(env)
PY
```

Usar la ruta obtenida en lugar de `/ruta/verification.env`:

```bash
docker compose --env-file /ruta/verification.env -p scamradar-cases-test \
  -f compose.test.yaml up --build --abort-on-container-exit --exit-code-from tests
docker compose --env-file /ruta/verification.env -p scamradar-cases-test \
  -f compose.test.yaml down
```

Eliminar después únicamente el directorio temporal creado. La base es tmpfs,
se pierde al detenerse y no publica puertos. Los mensajes gRPC cruzan conexiones
reales de localhost dentro del contenedor y la persistencia es PostgreSQL real.
No existe un backend simulado. Las pruebas de errores inyectan fallos puntuales
para comprobar rollback y saneamiento; no son evidencia de otros servicios.

`Dockerfile.test` aplica Alembic desde cero antes de pytest. `.coveragerc` exige
60 % global y excluye únicamente el paquete de mensajes generados. No se excluyen
servicios o validaciones propios. El BFF y el navegador no se ejecutan en esta suite.

## Resultado del 15 de noviembre de 2026

64 pruebas aprobadas en Docker, 91,38 % de cobertura de código propio y migraciones
aplicadas desde cero. Se comprobó además la actualización/reversión de un esquema
con datos anteriores y el arranque/reinicio del servidor real con persistencia.
La prueba en subproceso verifica ese proceso, pero no agrega su ejecución al
porcentaje de cobertura; no se excluye server.py para elevar la métrica.


CI utiliza la misma suite PostgreSQL con compose.ci.yaml; la ejecución SQLite
parcial no sustituye esta comprobación. Dockerfile y Dockerfile.test comparten
un digest fijo de Python. El procedimiento, la comprobación runtime y los controles
negativos de fallos/umbral están en [docs/quality.md](../docs/quality.md).
