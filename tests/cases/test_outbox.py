from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from threading import Event
from uuid import uuid4

from sqlalchemy.orm import sessionmaker

from app.cases.service import CaseService
from app.events.outbox import event_envelope, process_outbox
from app.events.publisher import EventUnavailableError
from app.events.outbox_worker import OutboxWorker
from app.models import Account, Case, CaseAnalysis, OutboxEvent


class RecoveringPublisher:
    def __init__(self):
        self.available = False
        self.calls = []
        self.delivered = []

    def publish(self, event, routing_key=None):
        self.calls.append(event)
        if not self.available:
            raise EventUnavailableError("unavailable")
        self.delivered.append(event)


def test_case_and_exact_event_are_durable_until_rabbit_recovers(case_api):
    publisher = RecoveringPublisher()
    account_id = case_api.ids[0]
    correlation_id = str(uuid4())
    with case_api.factory() as session:
        case = CaseService(session, event_publisher=publisher).create(
            account_id, "Paga un anticipo.", "Vendedor", None, correlation_id,
        )
        event = session.get(OutboxEvent, session.query(CaseAnalysis).filter_by(case_id=case.id).one().id)
        assert event.status == "FAILED"
        assert session.query(Case).filter_by(id=case.id).count() == 1
        assert session.query(CaseAnalysis).filter_by(case_id=case.id).count() == 1
        envelope = event_envelope(event)
        assert set(envelope) == {
            "eventId", "eventType", "schemaVersion", "occurredAt", "correlationId", "payload",
        }
        assert envelope["schemaVersion"] == 1
        assert envelope["occurredAt"].endswith("Z")
        assert envelope["correlationId"] == correlation_id
        assert set(envelope["payload"]) == {"analysisId", "caseId", "subjectId", "domain"}
        assert envelope["payload"]["caseId"] == case.id
        assert envelope["payload"]["subjectId"] == account_id
        publisher.available = True
        event.next_retry_at = datetime.now(timezone.utc) - timedelta(seconds=1)
        session.commit()
        assert process_outbox(session, publisher) == 1
        assert session.get(OutboxEvent, event.event_id).status == "PUBLISHED"
        assert session.query(Case).filter_by(account_id=account_id).count() == 1
    assert len(publisher.delivered) == 1
    assert {attempt["eventId"] for attempt in publisher.calls} == {envelope["eventId"]}


def test_worker_recovers_event_without_creating_another_case(case_api):
    publisher = RecoveringPublisher()
    account_id = case_api.ids[0]
    with case_api.factory() as session:
        case = CaseService(session, event_publisher=publisher).create(
            account_id, "Paga un anticipo.", "Vendedor", None,
        )
        event_id = session.query(CaseAnalysis).filter_by(case_id=case.id).one().id
        event = session.get(OutboxEvent, event_id)
        event.next_retry_at = datetime.now(timezone.utc) - timedelta(seconds=1)
        session.commit()
        publisher.available = True
    delivered = Event()
    original_publish = publisher.publish

    def publish(event, routing_key=None):
        original_publish(event, routing_key)
        delivered.set()

    publisher.publish = publish
    worker = OutboxWorker(case_api.factory, publisher, poll_interval=0.01)
    worker.start()
    assert delivered.wait(2)
    worker.stop(timeout=1)
    with case_api.factory() as session:
        assert session.get(OutboxEvent, event_id).status == "PUBLISHED"
        assert session.query(Case).filter_by(account_id=account_id).count() == 1
    assert [item["eventId"] for item in publisher.delivered] == [event_id]
    assert not worker.is_alive()


def test_concurrent_processors_publish_once_and_worker_stops(case_api):
    publisher = RecoveringPublisher()
    with case_api.factory() as session:
        case = CaseService(session, event_publisher=publisher).create(
            case_api.ids[0], "Paga un anticipo.", "Vendedor", None,
        )
        event_id = session.query(CaseAnalysis).filter_by(case_id=case.id).one().id
        event = session.get(OutboxEvent, event_id)
        event.next_retry_at = datetime.now(timezone.utc) - timedelta(seconds=1)
        session.commit()
    publisher.available = True
    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(
            lambda _: _process_with_session(case_api.factory, publisher), range(2)
        ))
    assert sum(results) == 1
    assert [item["eventId"] for item in publisher.delivered] == [event_id]
    worker = OutboxWorker(case_api.factory, publisher, poll_interval=30)
    worker.start()
    worker.stop(timeout=1)
    assert not worker.is_alive()


def test_worker_shutdown_does_not_wait_indefinitely_for_publish(case_api):
    publisher = RecoveringPublisher()
    with case_api.factory() as session:
        case = CaseService(session, event_publisher=publisher).create(
            case_api.ids[0], "Paga un anticipo.", "Vendedor", None,
        )
        event = session.query(OutboxEvent).filter_by(
            event_id=session.query(CaseAnalysis).filter_by(case_id=case.id).one().id
        ).one()
        event.next_retry_at = datetime.now(timezone.utc) - timedelta(seconds=1)
        session.commit()
    started, release = Event(), Event()

    def blocked_publish(event, routing_key=None):
        started.set()
        release.wait(timeout=2)
        publisher.delivered.append(event)

    publisher.publish = blocked_publish
    worker = OutboxWorker(case_api.factory, publisher, poll_interval=0.01)
    worker.start()
    assert started.wait(1)
    worker.stop(timeout=0.01)
    assert worker.is_alive()
    release.set()
    worker.join(timeout=1)
    assert not worker.is_alive()


def _process_with_session(factory, publisher):
    with factory() as session:
        return process_outbox(session, publisher)
