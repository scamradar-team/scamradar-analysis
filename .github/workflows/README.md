# Automatización de análisis

`ci.yml` ejecuta pruebas y construcción para push/PR a main. El job tiene permisos
solo de lectura y un plazo de veinte minutos. Genera tres credenciales temporales
fuera del checkout, con permisos 0600 y sin imprimirlas. No usa secretos de producción.

La ruta se obtiene de RUNNER_TEMP dentro de un paso de shell y se comparte con los
pasos siguientes mediante GITHUB_ENV. Solo se comparte la ruta, nunca las claves.
La limpieza también resuelve esa ruta si el trabajo falla antes de configurarla.
Validar ci.yml con actionlint comprueba los contextos permitidos de GitHub Actions,
además de la sintaxis YAML; no usar runner.temp en el env del job.

La suite utiliza Dockerfile.test, compose.test.yaml y compose.ci.yaml con PostgreSQL,
no SQLite: aplica migraciones y ejecuta pytest/pytest-cov con umbral global del 60 %.
El código de salida de tests se propaga al job; un fallo impide construir la imagen.
Solo los mensajes protobuf generados se excluyen mediante .coveragerc.

Después construye la imagen runtime, comprueba un registro/consulta gRPC real y
retira recursos y credenciales incluso ante errores. No publica imágenes ni despliega.
Los comandos locales y pruebas negativas están en docs/quality.md.

## Verificación de la corrección — 29/11/2026

Desde la raíz del repositorio:

```sh
docker run --rm -v "$PWD:/repo:ro" -w /repo rhysd/actionlint:latest .github/workflows/ci.yml
```

Actionlint rechazó el workflow anterior por el contexto runner en env del job y
aprobó el corregido. Se ejecutaron los bloques reales de configuración/generación
con un RUNNER_TEMP externo, incluidos espacios en la ruta: GITHUB_ENV compartió solo
la ruta y las claves quedaron con permisos 0600. Docker Compose validó la configuración
con esas variables. Las comprobaciones de limpieza usaron un doble del comando Docker
para evitar retirar servicios ajenos: tanto el éxito como un fallo de Docker y la
ausencia de configuración previa eliminaron las credenciales cuando correspondía.
No se modificaron suites, umbrales, contratos ni lógica del servicio.
