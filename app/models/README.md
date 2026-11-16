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
