# Sesiones de persistencia

`session.py` construye `engine` desde `settings.database_url`, con comprobación de
conexión (`pool_pre_ping`). `SessionLocal` crea sesiones SQLAlchemy sin autocommit
ni autoflush y conserva atributos tras commit. `get_session()` no recibe parámetros
y devuelve una sesión nueva: quien la consume debe cerrarla y controlar commit o
rollback. Los servicios y adaptadores gRPC usan esta fábrica; ninguna sesión
consulta bases de otros servicios. `__init__.py` identifica el paquete.
