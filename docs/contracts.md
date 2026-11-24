# Contratos de eventos e investigaciones

## Evento `AnalysisCompleted`

Los repositorios hermanos `../scamradar-tracking` y
`../scamradar-investigator` no estaban disponibles durante esta revisión; por
tanto, no se pudo contrastar sus esquemas fuente. El contrato local sigue los
campos requeridos por esta tarea y usa `schemaVersion: 1`:

```json
{
  "eventId": "id-estable-del-analisis",
  "eventType": "AnalysisCompleted",
  "schemaVersion": 1,
  "occurredAt": "2026-11-23T12:00:00Z",
  "correlationId": "id-de-correlacion",
  "payload": {
    "analysisId": "id-estable-del-analisis",
    "caseId": "id-del-caso",
    "subjectId": "id-del-propietario",
    "domain": null
  }
}
```

El envelope no incorpora campos adicionales y el payload no expone el snapshot
completo del análisis. La fecha es ISO-8601 UTC. `eventId` coincide con el ID
del análisis y se conserva en todos los intentos y en `message_id` de RabbitMQ.

`outbox_events` se escribe en la transacción que guarda caso y análisis. El
despacho se realiza después del commit con intentos acotados por `max_retries`.
Si se agotan, el estado queda `FAILED`; `process_outbox` vuelve a habilitar el
evento en ejecuciones posteriores. Los estados son `PENDING`, `PUBLISHED` y
`FAILED`. Una caída entre la confirmación del broker y el commit del estado
puede producir entrega repetida; los consumidores deben deduplicar por `eventId`.
El outbox no realiza moderación ni envía notificaciones.

## Investigaciones gRPC y alcance

El BFF hermano sí está disponible, pero `contracts/grpc/cases.proto` reproduce
un contrato anterior que contiene únicamente `CreateCase`, `GetCase` y
`GetAnalysis`. Su documentación de investigaciones describe una interfaz REST
hacia Investigator: recibe `caseId` e `idempotencyKey`, devuelve `attempt`,
`failureCode` y un informe; no define RPC de persistencia en Cases. El repositorio
Investigator no está disponible para contrastar ese contrato. No se afirma que
esta implementación conecte con REST ni que genere informes del servicio externo.

Este servicio conserva sus RPC de investigación actuales y añade campos
retrocompatibles al descriptor: `case_id`, `attempt_count`, `max_attempts` y
`failure_code`. Una creación nueva requiere un caso existente propiedad de la
identidad autenticada. Las filas previas pueden seguir sin caso (`case_id` nulo).
El contador aumenta al pasar a `RUNNING`; solo se puede reiniciar un trabajo
`FAILED` si quedan intentos. Un trabajo `COMPLETED` nunca se reinicia ni se
sobrescribe. Los códigos de fallo aceptados son `PROVIDER_UNAVAILABLE`,
`TIME_LIMIT_EXCEEDED`, `TOOL_UNAVAILABLE` e `INTERNAL_ERROR`.

El campo gRPC `attempt_count` corresponde al `attempt` REST del BFF; su nombre y
el JSON de solicitud son distintos. La implementación actual no ofrece el
endpoint REST de Investigator, informe producido por ese servicio ni RPC de
lectura pública. Esta tarea cubre el vínculo validado, persistencia, estado y
reintentos en Analysis, no el contrato o despliegue de Investigator/BFF.
