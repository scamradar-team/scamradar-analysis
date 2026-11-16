# Contratos públicos internos

`analysis.proto` conserva AccountService existente. `cases.proto` añade un servicio
independiente y versionado scamradar.cases.v1.Cases sin alterar cuentas.

| Método | Petición | Respuesta |
| --- | --- | --- |
| CreateCase | offer_text, declared_seller, offer_url opcional | Case persistido |
| GetCase | case_id | Case propio |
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
No se añade listado/historial, reanálisis o publicación de eventos en este contrato.
