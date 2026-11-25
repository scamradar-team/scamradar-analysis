import json
from datetime import timezone

import grpc

from app.analysis.job_store import (
    IdempotencyConflictError, InvalidJobTransitionError, JobNotFoundError,
    JobPermissionError, JobStore,
)
from app.grpc.case_identity import read_case_identity
from app.grpc.generated import cases_pb2


class InvestigationJobMethods:
    def CreateInvestigationJob(self, request, context):
        return self._job_call(context, lambda store, account: store.create_job(
            account, request.idempotency_key, _object(request.request_payload_json), request.case_id
        ))

    def GetInvestigationJob(self, request, context):
        return self._job_call(context, lambda store, account: store.get_job(account, request.job_id))

    def RetryInvestigationJob(self, request, context):
        return self._job_call(context, lambda store, account: store.retry_job(
            account, request.job_id, request.idempotency_key
        ))

    def StartInvestigationJob(self, request, context):
        return self._job_call(context, lambda store, account: store.mark_running(account, request.job_id))

    def CompleteInvestigationJob(self, request, context):
        def complete(store, account):
            return store.complete_job(
                account, request.job_id, _object(request.result_json),
                list(request.evidence_references),
            )
        return self._job_call(context, complete, report=True)

    def FailInvestigationJob(self, request, context):
        return self._job_call(context, lambda store, account: store.fail_job(
            account, request.job_id, request.failure_code or "INTERNAL_ERROR"
        ))

    def _job_call(self, context, operation, report=False):
        account_id = read_case_identity(context)
        try:
            with self.session_factory() as session:
                result = operation(JobStore(session), account_id)
                job = result.job if report else result
                return _message(job, result if report else job.report)
        except IdempotencyConflictError as error:
            context.abort(grpc.StatusCode.ALREADY_EXISTS, str(error))
        except InvalidJobTransitionError as error:
            context.abort(grpc.StatusCode.FAILED_PRECONDITION, str(error))
        except JobNotFoundError as error:
            context.abort(grpc.StatusCode.NOT_FOUND, str(error))
        except JobPermissionError as error:
            context.abort(grpc.StatusCode.PERMISSION_DENIED, str(error))
        except (ValueError, TypeError, json.JSONDecodeError) as error:
            context.abort(grpc.StatusCode.INVALID_ARGUMENT, str(error))
        except Exception:
            context.abort(grpc.StatusCode.INTERNAL, "No se pudo completar la operación de investigación.")


def _object(value):
    try:
        result = json.loads(value) if value else {}
    except json.JSONDecodeError as error:
        raise ValueError("JSON request data is invalid.") from error
    if not isinstance(result, dict):
        raise ValueError("JSON request data must be an object.")
    return result


def _message(job, report=None):
    return cases_pb2.InvestigationJob(
        id=job.id, status=job.status.value, case_id=job.case_id or "",
        attempt_count=job.attempt_count, max_attempts=job.max_attempts,
        failure_code=job.failure_code or "",
        created_at=_timestamp(job.created_at), updated_at=_timestamp(job.updated_at),
        request_payload_json=json.dumps(job.request_payload, separators=(",", ":"), ensure_ascii=False),
        result_json=json.dumps(report.result, separators=(",", ":"), ensure_ascii=False) if report else "",
        evidence_references=report.evidence_references if report else [],
    )


def _timestamp(value):
    if value.tzinfo is None:
        value = value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")
