import json
import os
import time

import pika

_MAX_RETRIES = 5


class EventPublishError(RuntimeError):
    """Falló la publicación confirmada de un evento."""


class EventUnavailableError(EventPublishError):
    """RabbitMQ no confirmó el evento tras agotar los reintentos."""


class EventPublisher:
    def __init__(self, url=None, exchange=None, timeout=None, max_retries=None):
        self.url = url or os.getenv("RABBITMQ_URL")
        self.exchange = exchange or os.getenv("TRACKING_EXCHANGE", "scamradar.events")
        configured_timeout = os.getenv("RABBITMQ_TIMEOUT_SECONDS", "5")
        self.timeout = float(configured_timeout if timeout is None else timeout)
        self.max_retries = int(
            os.getenv("RABBITMQ_MAX_RETRIES", "2") if max_retries is None else max_retries
        )
        if not self.url or self.timeout <= 0 or not 0 <= self.max_retries <= _MAX_RETRIES:
            raise ValueError(f"RabbitMQ URL, positive timeout, and retries between 0 and {_MAX_RETRIES} are required.")

    def publish(self, event: dict, routing_key=None) -> None:
        routing_key = routing_key or os.getenv(
            "ANALYSIS_COMPLETED_ROUTING_KEY", "analysis.completed.v1"
        )
        if not isinstance(event, dict) or not isinstance(routing_key, str) or not routing_key:
            raise ValueError("Event object and routing key are required.")
        event_id = event.get("eventId")
        if not isinstance(event_id, str) or not event_id:
            raise ValueError("Event must contain a stable eventId for deduplication.")
        body = json.dumps(event, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
        for attempt in range(self.max_retries + 1):
            try:
                self._publish_once(body, event_id, routing_key)
                return
            except pika.exceptions.NackError as error:
                raise EventPublishError("RabbitMQ negatively acknowledged the event.") from error
            except (pika.exceptions.AMQPConnectionError, pika.exceptions.AMQPHeartbeatTimeout, OSError) as error:
                if attempt == self.max_retries:
                    raise EventUnavailableError(
                        f"RabbitMQ did not confirm event after {attempt + 1} attempts."
                    ) from error
                time.sleep(min(0.1 * (2 ** attempt), 1.0))

    def _publish_once(self, body, event_id, routing_key):
        params = pika.URLParameters(self.url)
        params.socket_timeout = self.timeout
        params.stack_timeout = self.timeout
        params.blocked_connection_timeout = self.timeout
        connection = pika.BlockingConnection(params)
        try:
            channel = connection.channel()
            channel.exchange_declare(exchange=self.exchange, exchange_type="topic", durable=True)
            channel.confirm_delivery()
            confirmed = channel.basic_publish(
                exchange=self.exchange,
                routing_key=routing_key,
                body=body,
                properties=pika.BasicProperties(
                    delivery_mode=2,
                    content_type="application/json",
                    message_id=event_id,
                ),
                mandatory=True,
            )
            if confirmed is False:
                raise EventPublishError("RabbitMQ negatively acknowledged the event.")
        finally:
            connection.close()
