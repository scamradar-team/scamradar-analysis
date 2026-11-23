from sqlalchemy import update
from sqlalchemy.exc import IntegrityError

from app.models import Account, AnalysisJob, AnalysisJobStatus, AnalysisReport


class JobNotFoundError(LookupError):
    """El trabajo no existe o no pertenece a la cuenta autenticada."""


class InvalidJobTransitionError(ValueError):
    """La transición solicitada no es válida."""


class JobStore:
    def __init__(self, session):
        self.session = session

    def create_job(self, account_id: str, idempotency_key: str, request_payload=None) -> AnalysisJob:
        if not isinstance(account_id, str) or not account_id:
            raise ValueError("Authenticated account is required.")
        if not isinstance(idempotency_key, str) or not idempotency_key.strip() or len(idempotency_key) > 255:
            raise ValueError("Idempotency key must contain 1 to 255 characters.")
        if request_payload is not None and not isinstance(request_payload, dict):
            raise ValueError("Job request payload must be an object.")
        if request_payload is None:
            request_payload = {}
        if self.session.get(Account, account_id) is None:
            raise JobNotFoundError("Authenticated account was not found.")
        job = self.session.query(AnalysisJob).filter_by(idempotency_key=idempotency_key).one_or_none()
        if job:
            return self._assert_owner(job, account_id)
        job = AnalysisJob(
            account_id=account_id, idempotency_key=idempotency_key,
            request_payload=request_payload or {}, status=AnalysisJobStatus.PENDING,
        )
        self.session.add(job)
        try:
            self.session.commit()
        except IntegrityError:
            self.session.rollback()
            existing = self.session.query(AnalysisJob).filter_by(idempotency_key=idempotency_key).one_or_none()
            if existing is None:
                raise
            return self._assert_owner(existing, account_id)
        return job

    def get_job(self, account_id: str, job_id: str) -> AnalysisJob:
        job = self.session.get(AnalysisJob, job_id)
        if job is None:
            raise JobNotFoundError("Analysis job was not found.")
        return self._assert_owner(job, account_id)

    def mark_running(self, account_id: str, job_id: str) -> AnalysisJob:
        job = self.get_job(account_id, job_id)
        if job.status != AnalysisJobStatus.PENDING:
            raise InvalidJobTransitionError("Only pending jobs can be claimed.")
        claimed = self.session.execute(
            update(AnalysisJob)
            .where(
                AnalysisJob.id == job_id,
                AnalysisJob.account_id == account_id,
                AnalysisJob.status == AnalysisJobStatus.PENDING,
            )
            .values(status=AnalysisJobStatus.RUNNING)
        )
        if claimed.rowcount != 1:
            self.session.rollback()
            raise InvalidJobTransitionError("Analysis job was already claimed.")
        self.session.commit()
        self.session.refresh(job)
        return job

    def complete_job(self, account_id: str, job_id: str, result: dict, evidence_references: list) -> AnalysisReport:
        if not isinstance(result, dict):
            raise ValueError("Analysis result must be an object.")
        if not isinstance(evidence_references, list) or not all(
            isinstance(reference, str) for reference in evidence_references
        ):
            raise ValueError("Evidence references must be a list of strings.")
        job = self.get_job(account_id, job_id)
        if job.status == AnalysisJobStatus.COMPLETED:
            if job.report is None:
                raise InvalidJobTransitionError("Completed job has no persisted report.")
            return job.report
        if job.status != AnalysisJobStatus.RUNNING:
            raise InvalidJobTransitionError("Only running jobs can complete.")
        report = AnalysisReport(
            job=job, idempotency_key=job.idempotency_key, status=AnalysisJobStatus.COMPLETED,
            result=result, evidence_references=evidence_references,
        )
        job.status = AnalysisJobStatus.COMPLETED
        self.session.add(report)
        self.session.commit()
        return report

    def fail_job(self, account_id: str, job_id: str) -> AnalysisJob:
        job = self.get_job(account_id, job_id)
        if job.status == AnalysisJobStatus.FAILED:
            return job
        if job.status not in {AnalysisJobStatus.PENDING, AnalysisJobStatus.RUNNING}:
            raise InvalidJobTransitionError("Only pending or running jobs can fail.")
        job.status = AnalysisJobStatus.FAILED
        self.session.commit()
        return job

    @staticmethod
    def _assert_owner(job: AnalysisJob, account_id: str) -> AnalysisJob:
        if job.account_id != account_id:
            raise JobNotFoundError("Analysis job was not found.")
        return job
