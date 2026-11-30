from datetime import datetime, timezone
from uuid import UUID, uuid4

from sqlalchemy import and_, or_, select

from app.cases.errors import CaseFailure
from app.cases.cursor import decode_cursor, encode_cursor
from app.cases.snapshot import build_snapshot
from app.cases.validation import validate_offer
from app.events.outbox import process_outbox
from app.events.publisher import EventPublisher
from app.grpc.reports_client import ReportsClient
from app.models import Account, Case, CaseAnalysis, OutboxEvent


class CaseService:
    def __init__(self, session, reports_client=None, event_publisher=None):
        self.session = session
        self.reports_client = reports_client
        self.event_publisher = event_publisher

    def create(
        self, subject_id: str, text: str, seller: str, url: str | None,
        correlation_id: str | None = None,
    ) -> Case:
        values = validate_offer(text, seller, url)
        if self.session.get(Account, subject_id) is None:
            raise CaseFailure("UNAUTHENTICATED")
        now = datetime.now(timezone.utc)
        case_id = str(uuid4())
        history = self._get_history(values["domain"])
        snapshot = build_snapshot(case_id, values["offer_text"], now, history)
        case = Case(id=case_id, account_id=subject_id, title=values["declared_seller"],
                    summary=values["offer_text"][:2000], status="COMPLETED",
                    created_at=now, updated_at=now, **values)
        self.session.add(case)
        self.session.flush()
        self.session.add(CaseAnalysis(id=snapshot["id"], case_id=case_id, snapshot=snapshot, completed_at=now))
        event_id = snapshot["id"]
        event = OutboxEvent(
            event_id=event_id, event_type="AnalysisCompleted", schema_version=1,
            occurred_at=now, correlation_id=correlation_id or str(uuid4()),
            payload={
                "analysisId": snapshot["id"], "caseId": case_id,
                "subjectId": subject_id, "domain": values["domain"],
            },
        )
        self.session.add(event)
        self.session.commit()
        self.session.refresh(case)
        process_outbox(self.session, self.event_publisher, event_id)
        return case

    def _get_history(self, domain):
        if domain is None:
            return None
        client = self.reports_client or ReportsClient()
        try:
            return client.get_domain_history(domain)
        finally:
            if self.reports_client is None:
                client.close()

    def get(self, subject_id: str, case_id: str) -> Case:
        try:
            UUID(case_id)
        except (ValueError, TypeError, AttributeError):
            raise CaseFailure("BAD_USER_INPUT") from None
        case = self.session.scalar(select(Case).where(Case.id == case_id, Case.account_id == subject_id))
        if case is None:
            raise CaseFailure("NOT_FOUND")
        return case

    def analysis(self, subject_id: str, case_id: str) -> dict | None:
        self.get(subject_id, case_id)
        result = self.session.scalar(select(CaseAnalysis).where(CaseAnalysis.case_id == case_id))
        return result.snapshot if result else None

    def list_cases(self, subject_id: str, first: int, after: str, secret: str):
        if type(first) is not int or not 1 <= first <= 100:
            raise CaseFailure("BAD_USER_INPUT")
        statement = select(Case).where(Case.account_id == subject_id)
        if after:
            created_at, case_id = decode_cursor(after, subject_id, secret)
            statement = statement.where(
                or_(
                    Case.created_at < created_at,
                    and_(Case.created_at == created_at, Case.id < case_id),
                )
            )
        rows = self.session.scalars(
            statement.order_by(Case.created_at.desc(), Case.id.desc()).limit(first + 1)
        ).all()
        has_next = len(rows) > first
        nodes = rows[:first]
        end_cursor = encode_cursor(nodes[-1].created_at, nodes[-1].id, subject_id, secret) if nodes else ""
        return nodes, end_cursor, has_next
