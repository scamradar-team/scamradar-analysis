# Casos privados: pruebas

- `conftest.py`: `case_api(session,engine)` crea cuentas temporales y servidor gRPC
  real sobre un puerto libre; retorna stub, IDs, factory y metadata. La función
  metadata(subject?,role?) arma identidad de prueba y el teardown cierra canales.
  Usa la base descartable configurada por compose.test.yaml.
- `test_case_flow.py`: `create(api,overrides)` es un helper de oferta de prueba.
  Verifica creación/consulta persistidas, reglas/evidencias, resultado estable sin
  recalcular, separación entre usuarios y ADMIN, ausencia de enlace, casos anteriores
  sin resultado y rollback completo ante un fallo de serialización de persistencia.
  También comprueba que el contrato no admite propietario/rol como entrada.
- `test_case_validation.py`: entradas vacías/excesivas, URL inválida, IP/credenciales,
  falta/duplicación de identidad, versión/roles inválidos, token ausente e ID inválido.
  Comprueba normalización IDNA sin acceso a la red externa.
- `test_case_history.py`: listado privado por gRPC, paginado estable, límites/defaults,
  aislamiento por sujeto y rechazo de cursores adulterados o ajenos.
- `test_cursor.py`: conversión de fechas naive a UTC sin pérdida de precisión,
  conservación del instante con offset y rechazo de cursor malformado, secreto o
  sujeto incorrectos. Usa secretos aleatorios y UUID temporales.
- `test_migration.py`: crea un esquema PostgreSQL temporal aislado y ejecuta
  migraciones con migrate(arguments), usando Alembic real en subproceso. Verifica
  backfill sin perder title/summary, downgrade y reaplicación; elimina solo su esquema.
- `test_snapshot.py`: prueba las tres bandas y pesos existentes con ofertas
  representativas, límite 100 y enlaces entre reglas y evidencias identificadas.
- `test_server_process.py`: arranca el proceso real app.grpc.server mediante start(),
  registra una cuenta por AccountService y crea un caso por Cases. Reinicia el
  proceso y verifica que caso/resultado sigan idénticos en PostgreSQL. Cierra sus
  propios subprocesos/canales sin intervenir otros servicios.

Todos los datos son temporales. No se afirman recorridos GraphQL/Apollo o eventos
RabbitMQ: estas pruebas acreditan únicamente el proveedor de casos de analysis.

- `test_investigation_consistency.py`: comprueba fechas estables, reenvío de retry durante
  RUNNING/COMPLETED, conflicto entre claves/recursos, rechazo de toma directa de FAILED y
  creación/reintento concurrentes con conexiones PostgreSQL reales. Los helpers invoke,
  create, fail y retry llaman al servidor del fixture, no al almacén directamente.
- `test_investigation_migration.py`: conserva trabajos existentes durante una migración;
  comprueba rechazo transaccional de duplicados activos y reaplicación tras su resolución
  explícita en datos de prueba. Usa un esquema PostgreSQL aislado y elimina solo ese esquema.
