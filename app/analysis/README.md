# Análisis e investigaciones

El motor de reglas y la persistencia de investigaciones conservan responsabilidades separadas.

- `engine.py`: `analyze_offer(text)` devuelve puntuación, versión y señales; no consulta servicios.
- `models.py`: modelos tipados del resultado y reglas del motor.
- `domain.py`: `normalize_domain(value)` normaliza dominios sin navegar a ellos.
- `job_validation.py`: `request_hash(payload, case_id)` calcula el hash canónico de una creación.
- `job_errors.py`: errores de ausencia, propiedad, conflicto y transición inválida usados por gRPC.
- `job_requests.py`: `JobRequests(session).create(account_id, key, payload, case_id)` valida
  propiedad y devuelve el trabajo idempotente. `retry(account_id, job_id, key)` guarda la
  aceptación y pasa FAILED a PENDING en una sola transacción. Bloquea primero el caso y
  después el trabajo en PostgreSQL; los índices únicos resuelven carreras entre conexiones.
- `job_store.py`: `JobStore(session)` delega creación/reintento y aplica toma, fallo y guardado
  de informe. `mark_running` solo acepta PENDING; aumenta el intento una sola vez.
  `complete_job` devuelve un informe ya guardado sin duplicarlo. Las lecturas exigen propietario.
- `__init__.py`: exportaciones del motor utilizadas por casos.

Las sesiones proceden de `app/db`; los modelos pertenecen únicamente a esta base.
`app/grpc/investigation_servicer.py` transforma resultados y errores al contrato Cases v1.
