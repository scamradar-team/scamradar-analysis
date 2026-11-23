from sqlalchemy import update
from sqlalchemy.exc import IntegrityError

from app.analysis.job_validation import request_hash
from app.models import Account, AnalysisJob, AnalysisJobStatus, AnalysisReport, Case

_FAILURE_CODES = {
    "PROVIDER_UNAVAILABLE", "TIME_LIMIT_EXCEEDED", "TOOL_UNAVAILABLE", "INTERNAL_ERROR",
}


class JobNotFoundError(LookupError):
    """El trabajo no existe."""


class JobPermissionError(PermissionError):
    """La cuenta autenticada no es propietaria del trabajo."""


class IdempotencyConflictError(ValueError):
    """Una clave idempotente se reutilizó con parámetros distintos."""


class InvalidJobTransitionError(ValueError):
    """La transición solicitada no es válida."""


class JobStore:
    def __init__(self, session):
        self.session = session

    def create_job(
        self, account_id: str, idempotency_key: str, request_payload=None, case_id=None,
    ) -> AnalysisJob:
        if not isinstance(account_id, str) or not account_id:
            raise ValueError("Authenticated account is required.")
        if not isinstance(idempotency_key, str) or not idempotency_key.strip() or len(idempotency_key) > 255:
            raise ValueError("Idempotency key must contain 1 to 255 characters.")
        if request_payload is None:
            request_payload = {}
        if not isinstance(case_id, str) or not case_id:
            raise ValueError("A case ID is required for an investigation.")
        payload_hash = request_hash(request_payload, case_id)
        if self.session.get(Account, account_id) is None:
            raise JobNotFoundError("Authenticated account was not found.")
        case = self.session.get(Case, case_id) if case_id else None
        if case is None or case.account_id != account_id:
            raise JobNotFoundError("Case was not found.")
        existing = self.session.query(AnalysisJob).filter_by(
            account_id=account_id, idempotency_key=idempotency_key
        ).one_or_none()
        if existing:
            return self._same_request(existing, payload_hash)
        job = AnalysisJob(
            account_id=account_id, idempotency_key=idempotency_key, request_hash=payload_hash,
            request_payload=request_payload, status=AnalysisJobStatus.PENDING, case_id=case_id,
        )
        self.session.add(job)
        try:
            self.session.commit()
        except IntegrityError:
            self.session.rollback()
            existing = self.session.query(AnalysisJob).filter_by(
                account_id=account_id, idempotency_key=idempotency_key
            ).one_or_none()
            if existing is None:
                raise
            return self._same_request(existing, payload_hash)
        return job

    def get_job(self, account_id: str, job_id: str) -> AnalysisJob:
        job = self.session.get(AnalysisJob, job_id)
        if job is None:
            raise JobNotFoundError("Analysis job was not found.")
        return self._assert_owner(job, account_id)

    def mark_running(self, account_id: str, job_id: str) -> AnalysisJob:
        job = self.get_job(account_id, job_id)
        result = self.session.execute(update(AnalysisJob).where(
            AnalysisJob.id == job_id, AnalysisJob.account_id == account_id,
            AnalysisJob.status.in_([AnalysisJobStatus.PENDING, AnalysisJobStatus.FAILED]),
            AnalysisJob.attempt_count < AnalysisJob.max_attempts,
        ).values(
            status=AnalysisJobStatus.RUNNING,
            attempt_count=AnalysisJob.attempt_count + 1,
            failure_code=None,
        ))
        return self._finish_transition(
            job, result.rowcount, "Only retryable jobs with attempts remaining can be claimed."
        )

    def complete_job(self, account_id: str, job_id: str, result: dict, evidence_references: list) -> AnalysisReport:
        if not isinstance(result, dict):
            raise ValueError("Analysis result must be an object.")
        if not isinstance(evidence_references, list) or not all(
            isinstance(reference, str) for reference in evidence_references
        ):
            raise ValueError("Evidence references must be a list of strings.")
        job = self.get_job(account_id, job_id)
        if job.status == AnalysisJobStatus.COMPLETED and job.report is not None:
            return job.report
        updated = self.session.execute(update(AnalysisJob).where(
            AnalysisJob.id == job_id, AnalysisJob.account_id == account_id,
            AnalysisJob.status == AnalysisJobStatus.RUNNING,
        ).values(status=AnalysisJobStatus.COMPLETED))
        if updated.rowcount != 1:
            self.session.rollback()
            raise InvalidJobTransitionError("Only running jobs can complete.")
        report = AnalysisReport(
            job_id=job_id, idempotency_key=job.idempotency_key, status=AnalysisJobStatus.COMPLETED,
            result=result, evidence_references=evidence_references,
        )
        self.session.add(report)
        self.session.commit()
        return report

    def fail_job(self, account_id: str, job_id: str, failure_code="INTERNAL_ERROR") -> AnalysisJob:
        if failure_code not in _FAILURE_CODES:
            raise ValueError("Failure code is not part of the investigation contract.")
        job = self.get_job(account_id, job_id)
        updated = self.session.execute(update(AnalysisJob).where(
            AnalysisJob.id == job_id, AnalysisJob.account_id == account_id,
            AnalysisJob.status == AnalysisJobStatus.RUNNING,
        ).values(status=AnalysisJobStatus.FAILED, failure_code=failure_code))
        return self._finish_transition(job, updated.rowcount, "Only running jobs can fail.")

    def _finish_transition(self, job, rowcount, message):
        if rowcount != 1:
            self.session.rollback()
            raise InvalidJobTransitionError(message)
        self.session.commit()
        self.session.refresh(job)
        return job

    @staticmethod
    def _same_request(job, request_hash):
        if job.request_hash != request_hash:
            raise IdempotencyConflictError("Idempotency key was reused with a different payload.")
        return job

    @staticmethod
    def _assert_owner(job, account_id):
        if job.account_id != account_id:
            raise JobPermissionError("Analysis job belongs to another account.")
        return job
