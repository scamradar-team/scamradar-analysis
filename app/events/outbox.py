from datetime import datetime, timezone

import pika
from sqlalchemy import select

from app.events.publisher import EventPublishError, EventPublisher
from app.models import OutboxEvent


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


def process_outbox(session, publisher=None, event_id=None) -> int:
    query = select(OutboxEvent.event_id).where(OutboxEvent.status.in_(("PENDING", "FAILED")))
    if event_id is not None:
        query = query.where(OutboxEvent.event_id == event_id)
    event_ids = session.scalars(query.order_by(OutboxEvent.created_at)).all()
    published = 0
    for current_id in event_ids:
        event = session.scalar(
            select(OutboxEvent).where(OutboxEvent.event_id == current_id).with_for_update()
        )
        if event is None or event.status not in {"PENDING", "FAILED"}:
            session.rollback()
            continue
        if event.status == "FAILED":
            event.status = "PENDING"
            event.retry_count = 0
        while event.retry_count < event.max_retries:
            event.retry_count += 1
            try:
                active_publisher = publisher or EventPublisher(max_retries=0)
                active_publisher.publish(event_envelope(event))
            except (EventPublishError, ValueError, OSError, pika.exceptions.AMQPError) as error:
                event.last_error = type(error).__name__
                event.status = "FAILED" if event.retry_count >= event.max_retries else "PENDING"
                if event.status == "FAILED":
                    break
            else:
                event.status = "PUBLISHED"
                event.published_at = datetime.now(timezone.utc)
                event.last_error = None
                published += 1
                break
        session.commit()
    return published
