from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.analysis.job_errors import (
    IdempotencyConflictError, InvalidJobTransitionError, JobNotFoundError, JobPermissionError,
)
from app.analysis.job_validation import request_hash
from app.models import Account, AnalysisJob, AnalysisJobStatus, Case, InvestigationRetry


def validate_key(key):
    if not isinstance(key, str) or not key.strip() or len(key) > 255:
        raise ValueError("La clave debe contener entre 1 y 255 caracteres.")


class JobRequests:
    def __init__(self, session):
        self.session = session

    def _case(self, account_id, case_id):
        case = self.session.scalar(select(Case).where(
            Case.id == case_id, Case.account_id == account_id,
        ).with_for_update())
        if case is None:
            raise JobNotFoundError("No se encontró el caso.")

    def _create_request(self, account_id, key):
        return self.session.scalar(select(AnalysisJob).where(
            AnalysisJob.account_id == account_id, AnalysisJob.idempotency_key == key,
        ).execution_options(populate_existing=True))

    @staticmethod
    def _same(job, digest):
        if job.request_hash != digest:
            raise IdempotencyConflictError("La clave se utilizó con otros parámetros.")
        return job

    def create(self, account_id, key, payload, case_id):
        validate_key(key)
        if not isinstance(case_id, str) or not case_id:
            raise ValueError("La investigación requiere un caso.")
        digest = request_hash({} if payload is None else payload, case_id)
        if self.session.get(Account, account_id) is None:
            raise JobNotFoundError("No se encontró la cuenta.")
        self._case(account_id, case_id)
        previous = self._create_request(account_id, key)
        if previous:
            return self._same(previous, digest)
        job = AnalysisJob(account_id=account_id, case_id=case_id, idempotency_key=key,
                          request_hash=digest, request_payload=payload or {}, status=AnalysisJobStatus.PENDING)
        self.session.add(job)
        try:
            self.session.commit()
        except IntegrityError:
            self.session.rollback()
            previous = self._create_request(account_id, key)
            if previous:
                return self._same(previous, digest)
            raise IdempotencyConflictError("El caso ya tiene una investigación activa.") from None
        return job

    def retry(self, account_id, job_id, key):
        validate_key(key)
        job = self.session.get(AnalysisJob, job_id)
        if job is None:
            raise JobNotFoundError("No se encontró la investigación.")
        if job.account_id != account_id:
            raise JobPermissionError("La investigación pertenece a otra cuenta.")
        self._case(account_id, job.case_id)
        job = self.session.scalar(select(AnalysisJob).where(AnalysisJob.id == job_id)
                                  .with_for_update().execution_options(populate_existing=True))
        previous = self.session.scalar(select(InvestigationRetry).where(
            InvestigationRetry.account_id == account_id, InvestigationRetry.idempotency_key == key,
        ))
        if previous:
            if previous.job_id != job_id:
                raise IdempotencyConflictError("La clave corresponde a otra investigación.")
            return job
        if job.status != AnalysisJobStatus.FAILED or job.attempt_count >= job.max_attempts:
            raise InvalidJobTransitionError("Solo se reintentan fallos con intentos disponibles.")
        job.status, job.failure_code = AnalysisJobStatus.PENDING, None
        self.session.add(InvestigationRetry(account_id=account_id, job_id=job_id, idempotency_key=key))
        try:
            self.session.commit()
        except IntegrityError:
            self.session.rollback()
            raise IdempotencyConflictError("La clave o la investigación activa entra en conflicto.") from None
        self.session.refresh(job)
        return job
