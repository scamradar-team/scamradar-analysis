from uuid import uuid4

from app.cases.service import CaseService
from app.events.outbox import event_envelope, process_outbox
from app.events.publisher import EventUnavailableError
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
        assert process_outbox(session, publisher) == 1
        assert session.get(OutboxEvent, event.event_id).status == "PUBLISHED"
        assert session.query(Case).filter_by(account_id=account_id).count() == 1
    assert len(publisher.delivered) == 1
    assert {attempt["eventId"] for attempt in publisher.calls} == {envelope["eventId"]}
