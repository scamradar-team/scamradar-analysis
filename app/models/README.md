# Persistencia de cuentas y casos

- `base.py`: Base centraliza metadata declarativa SQLAlchemy.
- `account.py`: Account y AccountRole conservan la identidad existente; set_password,
  verify_password y sus funciones de hash no se modifican en esta entrega.
- `case.py`: Case conserva id/title/summary, privacidad, dueño y fechas. Añade
  offer_text, offer_url, declared_seller, domain y status. Hay índice por account_id
  y checks de privacidad/estado. Los campos antiguos se conservan para compatibilidad.
- `case_analysis.py`: CaseAnalysis guarda id, case_id único, snapshot JSON y
  completed_at. La FK elimina el resultado si se elimina el caso. No referencia
  tablas de otros servicios. El JSON conserva puntuación, versión y evidencias.
- `__init__.py`: exporta modelos y helpers; importa CaseAnalysis para que forme
  parte de la metadata usada por migraciones y pruebas.

Las sesiones de `app/db` delimitan transacciones. `app/cases` valida antes de
persistir; cada lectura privada filtra sujeto y recurso, sin privilegio global ADMIN.
Los valores vacíos predeterminados de columnas nuevas permiten leer/usar modelos
anteriores; el endpoint nuevo exige oferta y vendedor no vacíos.

## Investigaciones

- `analysis_job.py`: AnalysisJob conserva caso, propietario, clave de creación, hash, estado,
  intentos y fechas persistidas. `uq_analysis_job_active_case` impide más de un PENDING/RUNNING
  por caso. Los trabajos históricos con caso nulo se conservan.
- `analysis_report.py`: AnalysisReport conserva el informe y sus referencias; job_id es único.
- `investigation_retry.py`: InvestigationRetry registra propietario, clave de reintento y job_id.
  La unicidad por propietario/clave está separada de las claves de creación. Una repetición
  devuelve el trabajo actual; usar la clave con otro trabajo genera conflicto.
- `__init__.py`: registra también InvestigationRetry en la metadata de migraciones y pruebas.
