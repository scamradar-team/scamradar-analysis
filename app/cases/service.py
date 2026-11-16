from datetime import datetime, timezone
from uuid import UUID, uuid4

from sqlalchemy import select

from app.cases.errors import CaseFailure
from app.cases.snapshot import build_snapshot
from app.cases.validation import validate_offer
from app.models import Account, Case, CaseAnalysis


class CaseService:
    def __init__(self, session):
        self.session = session

    def create(self, subject_id: str, text: str, seller: str, url: str | None) -> Case:
        values = validate_offer(text, seller, url)
        if self.session.get(Account, subject_id) is None:
            raise CaseFailure("UNAUTHENTICATED")
        now = datetime.now(timezone.utc)
        case_id = str(uuid4())
        snapshot = build_snapshot(case_id, values["offer_text"], now)
        case = Case(id=case_id, account_id=subject_id, title=values["declared_seller"],
                    summary=values["offer_text"][:2000], status="COMPLETED",
                    created_at=now, updated_at=now, **values)
        self.session.add(case)
        self.session.flush()
        self.session.add(CaseAnalysis(id=snapshot["id"], case_id=case_id, snapshot=snapshot, completed_at=now))
        self.session.commit()
        self.session.refresh(case)
        return case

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
