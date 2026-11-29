# Calidad, CI y comprobación de imagen

Esta guía describe SR-T016: suites y cobertura, construcción y arranque de la imagen.
La regresión final del despliegue integrado se documenta por separado. Los módulos,
modelos, RPC y migraciones mantienen sus inventarios en los README de app, protos,
tests y alembic; architecture.md explica sus conexiones.

## Versiones y alcance

Los dos Dockerfiles usan el mismo digest multi-arquitectura de Python 3.12 (3.12.14
al fijarlo). requirements.txt fija versiones de ejecución, grpcio/protobuf y pruebas.
compose.ci.yaml fija además los digests de PostgreSQL 16 y RabbitMQ 4.1. Al actualizar imágenes,
repetir suite, migraciones y smoke antes de cambiar esos identificadores.
El pipeline usa ubuntu-24.04 y Docker Compose; no depende de un Python local para
el producto. Python del runner solo genera el archivo de credenciales temporales.

La suite valida reglas, cuentas, propiedad, estados de investigación, idempotencia,
contratos gRPC, transacciones y migraciones en PostgreSQL real. Los clientes externos
sustituidos en pruebas puntuales se identifican como dobles. No equivale a una prueba
del BFF, de otros productores o de un proveedor de modelo externo.

## Ejecución local equivalente a CI

Preparar un archivo privado fuera del repositorio con CASE_TEST_PASSWORD,
CASE_TEST_INTERNAL_TOKEN y CASE_TEST_RABBIT_PASSWORD aleatorios e independientes. No imprimir su contenido ni
usar bases existentes. Asignar a CI_ENV_FILE su ruta absoluta. Desde la raíz:

```sh
docker compose --env-file "$CI_ENV_FILE" -p analysis-ci-local \
  -f compose.test.yaml -f compose.ci.yaml \
  up --build --abort-on-container-exit --exit-code-from tests
docker build -t scamradar-analysis:ci .
docker compose --env-file "$CI_ENV_FILE" -p analysis-ci-local \
  -f compose.test.yaml -f compose.ci.yaml --profile smoke up -d --wait runtime
docker compose --env-file "$CI_ENV_FILE" -p analysis-ci-local \
  -f compose.test.yaml -f compose.ci.yaml --profile smoke run --rm --no-deps probe
docker compose --env-file "$CI_ENV_FILE" -p analysis-ci-local \
  -f compose.test.yaml -f compose.ci.yaml --profile smoke down --volumes
```

Eliminar el archivo de credenciales al terminar. La red es interna, sin puertos
publicados; PostgreSQL usa tmpfs y comienza vacío; el broker del smoke usa un volumen
exclusivo, eliminado con down --volumes. Ambos carecen de puertos publicados. El pipeline ejecuta la limpieza
con always(). El runtime aplica migraciones antes de abrir gRPC. La comprobación
registra/recupera una cuenta e invoca ListCases por gRPC, con autorización interna;
no se limita a comprobar que exista una imagen o que el puerto esté abierto.

## Comprobaciones negativas

El umbral es 60 % para todo app salvo protobuf generado; no se excluyen servidores,
validadores o lógica propia. La construcción/prueba debe fallar al reducir cobertura.
Para comprobar el bloqueo sin alterar código versionado, conservar .coverage del
contenedor de la suite y ejecutar `python -m coverage report --fail-under=100` sobre
esa medición en el mismo tipo de imagen. Debe salir con código distinto de cero.
Una prueba temporal con aserción fallida, montada fuera del repositorio, permite
comprobar también la propagación del error de pytest. Retirar únicamente los
recursos de esa verificación, sin modificar pruebas de negocio para conseguir verde.

## Manifiestos de aplicación

Deployment, Service, probes y ConfigMaps de análisis se entregan en
scamradar-bff/deploy/analysis; la configuración sensible proviene de Secrets externos.
No se incluyen credenciales en la imagen. El despliegue común prepara las bases y
los Jobs de migración según su propia guía; SR-T016 no modifica esos recursos.

## Resultado de verificación local — 28/11/2026

La ejecución equivalente al job aprobó 97 pruebas con PostgreSQL y 93,90 % de
cobertura. Se construyó la imagen fijada, se aplicaron las ocho migraciones al
arrancar y se comprobó registro, recuperación de cuenta e historial privado por
gRPC. PostgreSQL y RabbitMQ fueron instancias Docker descartables sin puertos
publicados. Los controles negativos devolvieron código 2 al exigir 100 % sobre la
medición real y código 1 al ejecutar una aserción fallida externa al repositorio.
Esta evidencia corresponde a la ejecución local; no afirma una ejecución alojada
del workflow antes de publicar la rama.
