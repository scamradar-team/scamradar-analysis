# Casos privados

- `__init__.py`: identifica el módulo de dominio de casos.
- `errors.py`: `CaseFailure(code)` conserva un código tipado de negocio; el
  adaptador gRPC lo convierte en estado y mensaje saneado.
- `validation.py`: `validate_offer(text,seller,url)` retorna los campos normalizados
  o BAD_USER_INPUT. Texto 1–10000, vendedor 1–200 y URL opcional hasta 2048 caracteres.
  Solo HTTP/HTTPS, sin credenciales, controles, espacios o host IP/local. El hostname
  se normaliza a ASCII IDNA/minúsculas, sin punto final y conservando www.
  No hace DNS, HTTP ni scraping. Un enlace ausente se representa por None.
- `snapshot.py`: `build_snapshot(case_id,text,completed_at)` invoca el motor
  existente una sola vez y retorna un dict serializable con identificador UUID,
  puntuación, banda, versión, umbrales, reglas y evidencias. Identifica cada evidencia
  con UUID y relaciona sus reglas sin alterar los pesos del motor.
- `service.py`: `CaseService(session)` recibe una sesión SQLAlchemy propia.
  `create(subject_id,text,seller,url)` verifica cuenta, valida entrada y guarda caso
  y CaseAnalysis en una transacción; retorna Case con estado COMPLETED.
  `get(subject_id,case_id)` exige UUID y filtra también por propietario.
  `analysis(subject_id,case_id)` autoriza el caso antes de devolver snapshot o None.
  Las consultas no ejecutan nuevamente el motor. Los fallos revierten la transacción.
- `cursor.py`: `encode_cursor` y `decode_cursor` generan cursores versionados con
  integridad HMAC, anclados a created_at/id y al hash del sujeto. Depende del token
  interno ya configurado y no guarda estado del paginado.
- `service.py`: `list_cases(subject_id,first,after,secret)` limita 1..100, consulta
  únicamente casos del sujeto y usa seek estable descendente; retorna nodos, cursor
  final y si existe página siguiente.

## Puntuación y bandas

El motor sigue usando los pesos 50/20/40 y limita la suma a 100, versión v1.0.
La proyección inicial define LOW 0–39, MEDIUM 40–69 y HIGH 70–100. Son umbrales
internos explícitos de presentación, no probabilidades ni prueba de fraude.
Se almacenan con el resultado, junto con las versiones, para conservar el contexto.
No se cambió la detección del motor existente. Un cero no certifica seguridad.

Cada caso nuevo conserva un único análisis. El resumen/título anteriores se
rellenan para compatibilidad; el texto completo vive en offer_text sin truncarlo.
No se añaden listado, reanálisis, eliminación, eventos o investigaciones.
