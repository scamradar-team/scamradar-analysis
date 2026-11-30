# Regresión final de análisis

Cierre comprobado el 30/11/2026 con Docker Linux arm64, kind v0.33.0 y Kubernetes/
kubectl v1.37.0. Se reutilizaron los pipelines, suites y perfil integrado existentes.
No se añadieron reglas ni se cambiaron contratos de negocio.

## Suite y compilación del servicio

- Suite sobre PostgreSQL descartable: **105 pruebas aprobadas, ninguna omitida**.
- Cobertura de líneas: **94,23 %**, con umbral obligatorio del 60 %. Solo se excluye
  protobuf generado, según `.coveragerc`; no se excluyó lógica propia.
- La suite aplica las migraciones Alembic y comprueba permisos, reglas, gRPC,
  historial, concurrencia, persistencia de trabajos e idempotencia de reintentos.
- La imagen de producción se construyó correctamente y arrancó en el clúster real.
- El CI de la revisión base `bc29336` también estaba aprobado. Las ocho nuevas
  comprobaciones del cursor se ejecutaron localmente en Docker sobre esta entrega.

La corrección previa de paginación conserva el desempate por ID y normaliza fechas
sin zona horaria a UTC. `tests/cases/test_cursor.py` añade regresión directa de ese
cambio: microsegundos, fecha con offset, sujeto/clave distintos y cursor mal formado.
`test_case_history.py` conserva la prueba gRPC de páginas con fechas empatadas,
sin repeticiones ni omisiones y sin acceso a casos de otras cuentas.

## Entorno integrado y contratos desplegados

Se creó un clúster nuevo con los cinco servicios y tres PostgreSQL independientes,
RabbitMQ y la web. Las imágenes se construyeron desde estas revisiones:

| Componente | Revisión |
| --- | --- |
| Analysis | `bc29336d2ef4dd22b7056a9b69d3956304451dc9` |
| Reports | `c3f1b577505490ba1f0ac97fcd51c25565f48737` |
| BFF | `4477bc247544c4fe56c65ba13a21b50f29474583` |
| Tracking | `0f2226a43c0d4435c13542e6a09bf8ec34b019a2` |
| Investigator | `902feecc50071a485c3376d3aa97b5ee99d910e6` |
| Web | `2dfb88f265de3efaa9d5e98abc02a70a84cbccd2` |

Se consultaron los descriptores generados del proceso desplegado: AccountService
expone Register/Authenticate/GetAccount; Cases expone casos, historial, análisis y
las seis operaciones de creación/consulta/reintento/inicio/cierre/fallo de trabajos.
Los SHA-256 de `analysis.proto` y `cases.proto` dentro del contenedor coinciden con
las fuentes de Analysis y las copias del BFF. Investigator conserva las mismas copias de casos y antecedentes. La copia de
`reports.proto` en Analysis solo omite la opción de namespace C#, sin cambiar
paquete, campos ni numeración. Las llamadas reales verificaron compatibilidad
de mensajes e identidad; no se utilizó un descriptor inventado.

| Regresión | Evidencia |
| --- | --- |
| Identidad y privacidad | Smoke real: registro/login/me, rechazo sin JWT y NOT_FOUND al leer caso, análisis o trabajo de otro usuario. Las suites gRPC comprueban también el aislamiento de ADMIN. |
| Reglas y evidencias | Suite de snapshots: puntuaciones 0/20/40/50/90/100, umbrales 40/70, versión v1.0 y referencias de evidencia. Navegador: caso de anticipo y evidencias recuperadas por GraphQL/gRPC. |
| Historial y contratos | Caso recuperado desde historial privado, paginación y cursores firmados; RPC reales contra el servicio desplegado. |
| Investigación | Persistencia de PENDING/RUNNING y terminales en la suite; en el entorno integrado, COMPLETED con informe y FAILED/PROVIDER_UNAVAILABLE sin informe ficticio. |
| Reintento | El fallo conserva el análisis. Reintentar explícitamente completa el mismo trabajo; la suite PostgreSQL cubre reenvío/concurrencia sin duplicar informes. |
| Servicios relacionados | El recorrido crea un reporte, lo valida como ADMIN, recibe el aviso por RabbitMQ y consulta antecedentes antes de investigar. |

Las dos pruebas Playwright existentes aprobaron con servicios reales. El proveedor
externo fue el único doble, identificado por el perfil; REST, MCP sobre HTTP, gRPC,
RabbitMQ y PostgreSQL permanecieron reales. El smoke inicial sin proveedor
configurado comprobó además el fallo esperado. No se consumió una API externa.

## Persistencia y errores

Se compararon recuentos y huellas del contenido completo de las filas antes y después
de reemplazar los Pods PostgreSQL, con los trabajos ya terminales:

| Tabla | Filas conservadas |
| --- | --- |
| `accounts` | 5 |
| `cases` / `case_analyses` | 3 / 3 |
| `analysis_jobs` / `analysis_reports` | 3 / 2 |
| `investigation_retries` | 1 |

Los Pods recibieron nuevos UID, mantuvieron sus PVC y los datos fueron idénticos.
También se comprobó autenticación TCP con el usuario/base correctos y rechazo de
las dos contraseñas ajenas en cada PostgreSQL. La marca temporal del verificador
se eliminó. Las dos pruebas del recorrido integrado volvieron a aprobar después de los
reinicios, comprobando recuperación de las aplicaciones. Los recuentos de la tabla
corresponden a la comparación anterior a esa segunda ejecución.

Las suites cubren BAD_USER_INPUT/INVALID_ARGUMENT, UNAUTHENTICATED, caso/trabajo
ajeno y conflicto de idempotencia. Outbox conserva el evento en la transacción y
sus pruebas verifican publicación/reintento ante fallos del broker; el recorrido
integrado comprueba el intercambio real. No se detectaron regresiones críticas.

## Reproducción

Para la suite aislada, crear las credenciales externas descritas en
[quality.md](quality.md) y ejecutar desde la raíz:

```sh
docker compose --env-file "$CI_ENV_FILE" -p analysis-final-regression \
  -f compose.test.yaml -f compose.ci.yaml \
  up --build --abort-on-container-exit --exit-code-from tests
docker build -t scamradar-analysis:final-regression .
docker compose --env-file "$CI_ENV_FILE" -p analysis-final-regression \
  -f compose.test.yaml -f compose.ci.yaml --profile smoke down --volumes
```

Para la regresión integrada, con los repositorios hermanos disponibles, desde BFF:

```sh
STATE_DIR="$HOME/.local/state/scamradar-final-regression"
python3 deploy/e2e/run.py prepare --state "$STATE_DIR" --cluster scamradar-final-regression
python3 deploy/e2e/run.py run --state "$STATE_DIR"
python3 deploy/kind/manage.py databases --state "$STATE_DIR"
python3 deploy/e2e/run.py run --state "$STATE_DIR"
python3 deploy/e2e/run.py down --state "$STATE_DIR" --delete-data
```

El perfil acredita propiedad y exige un estado externo nuevo; sus requisitos y
resultados están descritos en `scamradar-bff/deploy/e2e/README.md`. El lock de imágenes,
`playwright.log`, `e2e-result.json` y `database-result.json` identifican versiones,
proveedor de prueba y persistencia sin guardar claves en Git. Para comparar datos
de negocio, calcular recuento y huella de las filas con trabajos terminales antes y
después de `databases`, sin operaciones concurrentes; no publicar su contenido.
La consulta usada por tabla, cambiando únicamente el nombre de tabla, fue:

```sql
SELECT count(*),
       md5(COALESCE(string_agg(to_jsonb(t)::text, '' ORDER BY to_jsonb(t)::text), ''))
FROM cases AS t;
```

No quedan pendientes propios detectados para este cierre. La comprobación valida
el entorno local descartable y la recuperación de Pods, sin certificar un entorno
externo ni sustituir una restauración desde respaldo.
