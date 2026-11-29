# Automatización de análisis

`ci.yml` ejecuta pruebas y construcción para push/PR a main. El job tiene permisos
solo de lectura y un plazo de veinte minutos. Genera tres credenciales temporales
fuera del checkout, con permisos 0600 y sin imprimirlas. No usa secretos de producción.

La suite utiliza Dockerfile.test, compose.test.yaml y compose.ci.yaml con PostgreSQL,
no SQLite: aplica migraciones y ejecuta pytest/pytest-cov con umbral global del 60 %.
El código de salida de tests se propaga al job; un fallo impide construir la imagen.
Solo los mensajes protobuf generados se excluyen mediante .coveragerc.

Después construye la imagen runtime, comprueba un registro/consulta gRPC real y
retira recursos y credenciales incluso ante errores. No publica imágenes ni despliega.
Los comandos locales y pruebas negativas están en docs/quality.md.
