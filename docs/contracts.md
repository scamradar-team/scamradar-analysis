# Contratos de eventos e investigaciones

## Evento `AnalysisCompleted`

El sobre y payload se contrastaron con los contratos v1 de `scamradar-tracking`
y el flujo integrado de regresión. La publicación usa `analysis.completed.v1`
en el exchange `scamradar.events`, con `schemaVersion: 1`:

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

## Investigaciones gRPC

Cases v1 añade RetryInvestigationJob(job_id, idempotency_key) y fechas created_at/updated_at
UTC a InvestigationJob. Los descriptores desplegados y las copias consumidoras se revisaron durante el
cierre descrito en [regression-sr-t022.md](regression-sr-t022.md).

La creación verifica caso y propietario. Solo puede existir un trabajo PENDING/RUNNING por
caso, protegido con índice parcial único en PostgreSQL y SQLite. Un trabajo terminal permite
una creación posterior con otra clave. Repetir la clave de creación devuelve el trabajo original.

RetryInvestigationJob registra la aceptación por sujeto/operación/clave y pasa FAILED a PENDING
atómicamente. La clave no puede cambiar de trabajo. Repetirla devuelve el estado actual sin
reiniciar ni duplicar informes, incluso tras completar o reiniciar procesos. Los reenvíos PENDING
pueden encolarse de nuevo; solo una ejecución logra StartInvestigationJob. Start ya no acepta
FAILED directamente. El contador aumenta al tomar PENDING, no al reenviar una solicitud.

La fecha de creación se conserva; updated_at cambia únicamente al persistir una transición.
El informe solo está presente en COMPLETED; failure_code solo en FAILED. El reintento limpia
ese código. Se conserva el máximo de intentos existente y los códigos de fallo del contrato.

La migración rechaza datos históricos con varios trabajos activos en el mismo caso, sin
eliminarlos. Su resolución requiere una decisión explícita antes de reaplicar la migración.
