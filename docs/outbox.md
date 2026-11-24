# Recuperación del outbox

El servidor inicia un worker de recuperación junto con gRPC. Cada ciclo busca,
por antigüedad y en lotes, eventos `PENDING` o `FAILED` cuyo siguiente intento
ya venció y cuyo contador no alcanzó `max_retries`. El tamaño predeterminado es
20. La publicación conserva el `eventId` persistido y el consumidor debe
deduplicar porque la entrega es al menos una vez.

Un fallo aumenta `retry_count`, guarda el tipo de error y programa el siguiente
intento con espera exponencial (2, 4, 8 segundos, hasta 300 segundos). Al
alcanzar `max_retries` el evento queda sin recuperación automática. Un ciclo
no publica un mismo evento más de una vez.

PostgreSQL bloquea cada registro con `FOR UPDATE SKIP LOCKED` mientras se
publica y persiste el resultado, evitando que otra réplica lo reclame a la vez.
SQLite, usado en las pruebas, omite ese bloqueo y serializa los procesadores
dentro del proceso.

El worker espera antes de cada ciclo y captura errores transitorios sin morir.
Al recibir `SIGINT` o `SIGTERM`, o al terminar el servidor, este señaliza el
hilo y espera como máximo 10 segundos; una publicación en curso no bloquea
indefinidamente el cierre.

Variables configurables:

- `OUTBOX_POLL_INTERVAL_SECONDS`: pausa entre ciclos; predeterminado `5.0`.
- `OUTBOX_BATCH_SIZE`: máximo de eventos consultados por ciclo; predeterminado
  `20`.

El esquema agrega `next_retry_at` mediante una migración compatible con
PostgreSQL y SQLite. `process_outbox` también se ejecuta tras crear un caso,
para intentar la primera publicación sin esperar al primer ciclo del worker.
