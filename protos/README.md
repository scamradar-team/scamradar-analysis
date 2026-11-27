# Contratos públicos internos

`analysis.proto` conserva AccountService existente. `cases.proto` añade un servicio
independiente y versionado scamradar.cases.v1.Cases sin alterar cuentas.

| Método | Petición | Respuesta |
| --- | --- | --- |
| CreateCase | offer_text, declared_seller, offer_url opcional | Case persistido |
| GetCase | case_id | Case propio |
| ListCases | page.first opcional, page.after opcional | CaseConnection privada por identidad |
| GetAnalysis | case_id | AnalysisReply: found y analysis cuando existe |

No hay ownerId, userId o rol en las peticiones. Todas requieren x-internal-token
y x-scamradar-identity generada por el BFF autenticado: subjectId, role,
correlationId y authVersion 1. Tanto USER como ADMIN solo acceden a casos propios.
Case incluye oferta, dominio, estado y fechas UTC; análisis incluye identificadores,
puntuación, banda, umbrales, versión, reglas y evidencias identificadas.

INVALID_ARGUMENT: entrada/ID inválidos. UNAUTHENTICATED: token o identidad interna
inválidos, o cuenta inexistente al crear. NOT_FOUND: caso ajeno o inexistente con
idéntico mensaje. INTERNAL: fallo saneado y transacción revertida.
Un caso propio antiguo sin análisis devuelve found=false; uno ajeno nunca devuelve
esa respuesta. Los consumidores deben conservar esta distinción y mapear ausencia a null.

Las listas repetidas vacías y enums de valor 0 son válidos; el consumidor debe
deserializar defaults para score=0, LOW y PENDING. offer_url y domain usan presencia
proto3 optional para distinguir ausencia de cadena vacía; no visitar estos enlaces.
ListCases usa first 20 por defecto si se omite, permite 1..100 y ordena created_at/id
descendente. after es opaco, HMAC con la credencial interna ya existente y ligado al
hash del sujeto; no agrega propietario a la petición. Cursores inválidos, alterados,
o de otro sujeto producen INVALID_ARGUMENT. No añade secreto dedicado.

## Investigación Cases v1

CreateInvestigationJob recibe case_id, idempotency_key y request_payload_json. El caso debe
pertenecer a la identidad. GetInvestigationJob consulta el trabajo propio.
RetryInvestigationJob recibe job_id e idempotency_key: acepta FAILED con intentos disponibles,
lo deja PENDING y persiste la clave atómicamente. Una clave repetida devuelve el mismo trabajo
con su estado actual incluso si ya completó. Una clave nueva con estado no reintentable se
rechaza. StartInvestigationJob solo toma PENDING e incrementa attempt_count.
CompleteInvestigationJob y FailInvestigationJob finalizan un RUNNING. Los mensajes de trabajo
incluyen created_at y updated_at UTC, leídos de la base; nunca se calculan al consultar.
ALREADY_EXISTS indica conflicto de clave o caso activo; FAILED_PRECONDITION, transición inválida.
Actualizar el investigador junto con este contrato: el reintento ya no usa Start sobre FAILED.
