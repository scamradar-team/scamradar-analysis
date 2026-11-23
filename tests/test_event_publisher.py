from unittest.mock import Mock, patch

import pika
import pytest

from app.events.publisher import EventPublisher, EventUnavailableError


def make_connection(channel):
    connection = Mock()
    connection.channel.return_value = channel
    return connection


def test_publisher_confirms_durable_event_and_uses_stable_id():
    channel = Mock()
    connection = make_connection(channel)
    with patch("app.events.publisher.pika.BlockingConnection", return_value=connection) as connect:
        EventPublisher("amqp://localhost/", timeout=0.2).publish(
            {"eventId": "stable-id", "status": "Validated"}
        )
    params = connect.call_args.args[0]
    assert params.socket_timeout == params.blocked_connection_timeout == 0.2
    channel.confirm_delivery.assert_called_once()
    channel.basic_publish.assert_called_once()
    assert channel.basic_publish.call_args.kwargs["properties"].message_id == "stable-id"
    assert channel.basic_publish.call_args.kwargs["properties"].delivery_mode == 2


def test_publisher_retries_transient_failure_with_the_same_message_id():
    channel = Mock()
    channel.basic_publish.side_effect = [OSError("temporary"), True]
    connections = [make_connection(channel), make_connection(channel)]
    with patch("app.events.publisher.pika.BlockingConnection", side_effect=connections), \
            patch("app.events.publisher.time.sleep"):
        EventPublisher("amqp://localhost/", max_retries=1).publish({"eventId": "same"})
    assert channel.basic_publish.call_count == 2
    assert all(call.kwargs["properties"].message_id == "same" for call in channel.basic_publish.call_args_list)


def test_publisher_surfaces_timeout_and_requires_event_id():
    channel = Mock()
    channel.basic_publish.side_effect = pika.exceptions.AMQPHeartbeatTimeout()
    with patch("app.events.publisher.pika.BlockingConnection", return_value=make_connection(channel)), \
            patch("app.events.publisher.time.sleep"):
        publisher = EventPublisher("amqp://localhost/", max_retries=1)
        with pytest.raises(EventUnavailableError):
            publisher.publish({"eventId": "failed"})
        with pytest.raises(ValueError):
            publisher.publish({"status": "Validated"})


def test_default_exchange_and_analysis_routing_key(monkeypatch):
    monkeypatch.delenv("TRACKING_EXCHANGE", raising=False)
    monkeypatch.delenv("ANALYSIS_COMPLETED_ROUTING_KEY", raising=False)
    channel = Mock()
    with patch("app.events.publisher.pika.BlockingConnection", return_value=make_connection(channel)):
        EventPublisher("amqp://localhost/").publish({"eventId": "analysis-id"})
    assert channel.exchange_declare.call_args.kwargs["exchange"] == "scamradar.events"
    assert channel.basic_publish.call_args.kwargs["routing_key"] == "analysis.completed.v1"
