# Publicación y recuperación de eventos

Este paquete conecta el outbox PostgreSQL con RabbitMQ. El flujo y el sobre están
documentados en [outbox](../../docs/outbox.md). `__init__.py` identifica el paquete.

- `publisher.py`: `EventPublisher(url, exchange, timeout, max_retries)` toma valores
  explícitos o del entorno. `publish(event, routing_key)` devuelve `None` tras
  confirmación, exige `eventId` estable y publica mensajes persistentes. Los
  reintentos de conexión se limitan a cinco; `EventPublishError` indica fallo y
  `EventUnavailableError` agotamiento de intentos. No equivale a entrega al consumidor.
- `outbox.py`: `event_envelope(event)` devuelve el sobre versionado con fecha UTC.
  `process_outbox(session, publisher, event_id, batch_size)` devuelve la cantidad
  publicada; selecciona pendientes/fallidos elegibles, bloquea filas en PostgreSQL,
  persiste cada resultado y programa reintentos con espera limitada. Recibe una
  sesión del llamador y permite un publicador de prueba explícito.
- `outbox_worker.py`: `OutboxWorker(session_factory, publisher, poll_interval,
  batch_size)` crea un hilo de recuperación. `run()` abre una sesión por ciclo y
  procesa lotes; `stop(timeout=10)` solicita detenerlo y espera hasta el plazo.
  El servidor gRPC controla su ciclo de vida. Requiere PostgreSQL y configuración
  RabbitMQ disponible; no inventa confirmaciones si falla la conexión.
