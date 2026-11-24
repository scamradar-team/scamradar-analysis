from datetime import datetime, timedelta, timezone
import threading

import pika
from sqlalchemy import or_, select

from app.config import settings
from app.events.publisher import EventPublishError, EventPublisher
from app.models import OutboxEvent

_SQLITE_LOCK = threading.Lock()


def event_envelope(event: OutboxEvent) -> dict:
    occurred_at = event.occurred_at
    if occurred_at.tzinfo is None:
        occurred_at = occurred_at.replace(tzinfo=timezone.utc)
    return {
        "eventId": event.event_id,
        "eventType": event.event_type,
        "schemaVersion": event.schema_version,
        "occurredAt": occurred_at.astimezone(timezone.utc).isoformat().replace("+00:00", "Z"),
        "correlationId": event.correlation_id,
        "payload": event.payload,
    }


def _process(session, publisher, event_id, batch_size):
    now = datetime.now(timezone.utc)
    query = select(OutboxEvent.event_id).where(
        OutboxEvent.status.in_(("PENDING", "FAILED")),
        OutboxEvent.retry_count < OutboxEvent.max_retries,
        or_(OutboxEvent.next_retry_at.is_(None), OutboxEvent.next_retry_at <= now),
    )
    if event_id is not None:
        query = query.where(OutboxEvent.event_id == event_id)
    ids = session.scalars(query.order_by(OutboxEvent.created_at).limit(batch_size)).all()
    published = 0
    for current_id in ids:
        event = session.scalar(
            select(OutboxEvent).where(OutboxEvent.event_id == current_id)
            .with_for_update(skip_locked=True)
        )
        if event is None or event.status not in {"PENDING", "FAILED"}:
            session.rollback()
            continue
        retry_at = event.next_retry_at
        if retry_at is not None and retry_at.tzinfo is None:
            retry_at = retry_at.replace(tzinfo=timezone.utc)
        if event.retry_count >= event.max_retries or (
            retry_at and retry_at > datetime.now(timezone.utc)
        ):
            session.rollback()
            continue
        event.retry_count += 1
        try:
            (publisher or EventPublisher(max_retries=0)).publish(event_envelope(event))
        except (EventPublishError, ValueError, OSError, pika.exceptions.AMQPError) as error:
            event.last_error = type(error).__name__
            event.status = "FAILED"
            delay = min(2 ** event.retry_count, 300)
            event.next_retry_at = datetime.now(timezone.utc) + timedelta(seconds=delay)
        else:
            event.status = "PUBLISHED"
            event.published_at = datetime.now(timezone.utc)
            event.next_retry_at = None
            event.last_error = None
            published += 1
        session.commit()
    return published


def process_outbox(session, publisher=None, event_id=None, batch_size=None) -> int:
    size = settings.outbox_batch_size if batch_size is None else batch_size
    if size < 1:
        raise ValueError("Outbox batch size must be positive.")
    if session.get_bind().dialect.name == "sqlite":
        with _SQLITE_LOCK:
            return _process(session, publisher, event_id, size)
    return _process(session, publisher, event_id, size)
