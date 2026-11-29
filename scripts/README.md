# Utilidades operativas

- `migrate.py`: `validate_database_url(value?)` valida configuración sin conectarse;
  `wait_for_database(database_url)` espera PostgreSQL con plazo acotado; `main()`
  ejecuta Alembic y devuelve su código de salida. Usa SQLAlchemy y variables de entorno.
- `check_runtime.py`: `main()` comprueba la imagen de producción en un entorno
  descartable. Lee CHECK_GRPC_TARGET (runtime:50051 por defecto) e INTERNAL_AUTH_TOKEN,
  espera gRPC, crea una cuenta ficticia, la recupera y consulta su historial vacío
  con identidad interna real. Devuelve 0 si completa todo y 1 ante fallo; no registra
  contraseñas ni tokens. Depende de grpcio y los stubs versionados de app/grpc.

Ejecutar el segundo script con `python -m scripts.check_runtime` dentro de la red
Compose de pruebas; nunca apuntarlo a una base con datos de trabajo. Su cuenta y
credenciales son temporales y se eliminan al retirar esa base.
