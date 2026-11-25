from concurrent.futures import ThreadPoolExecutor
from datetime import datetime

import grpc
import pytest

from app.grpc.generated import cases_pb2 as pb
from app.models import AnalysisReport, InvestigationRetry


def invoke(api, name, request):
    return getattr(api.stub, name)(request, metadata=api.metadata(), timeout=5)


def create(api, key="create"):
    case = invoke(api, "CreateCase", pb.CreateCaseRequest(offer_text="Oferta", declared_seller="Vendedor"))
    return invoke(api, "CreateInvestigationJob", pb.CreateInvestigationJobRequest(case_id=case.id, idempotency_key=key))


def fail(api, job):
    invoke(api, "StartInvestigationJob", pb.InvestigationJobRequest(job_id=job.id))
    invoke(api, "FailInvestigationJob", pb.InvestigationJobRequest(job_id=job.id, failure_code="PROVIDER_UNAVAILABLE"))


def retry(api, job, key="retry"):
    return invoke(api, "RetryInvestigationJob", pb.RetryInvestigationJobRequest(job_id=job.id, idempotency_key=key))


def test_dates_and_retry_acceptance_survive_new_sessions(case_api):
    job = create(case_api)
    assert datetime.fromisoformat(job.created_at.replace("Z", "+00:00")).utcoffset() is not None
    fail(case_api, job)
    pending = retry(case_api, job)
    assert pending.status == "PENDING" and pending.attempt_count == 1
    running = invoke(case_api, "StartInvestigationJob", pb.InvestigationJobRequest(job_id=job.id))
    assert running.attempt_count == 2
    assert retry(case_api, job).status == "RUNNING"
    completed = invoke(case_api, "CompleteInvestigationJob", pb.CompleteInvestigationJobRequest(
        job_id=job.id, result_json='{"summary":"Prueba"}',
    ))
    repeated = retry(case_api, job)
    assert repeated == completed
    assert repeated.created_at == job.created_at
    found = invoke(case_api, "GetInvestigationJob", pb.InvestigationJobRequest(job_id=job.id))
    assert found.created_at == repeated.created_at and found.updated_at == repeated.updated_at
    with case_api.factory() as session:
        assert session.query(InvestigationRetry).count() == 1
        assert session.query(AnalysisReport).filter_by(job_id=job.id).count() == 1


def test_retry_key_cannot_be_reused_for_another_job(case_api):
    first, second = create(case_api, "first"), create(case_api, "second")
    fail(case_api, first)
    fail(case_api, second)
    retry(case_api, first)
    with pytest.raises(grpc.RpcError) as conflict:
        retry(case_api, second)
    assert conflict.value.code() == grpc.StatusCode.ALREADY_EXISTS


def test_failed_job_cannot_bypass_retry_or_replace_an_active_job(case_api):
    job = create(case_api)
    fail(case_api, job)
    with pytest.raises(grpc.RpcError) as invalid:
        invoke(case_api, "StartInvestigationJob", pb.InvestigationJobRequest(job_id=job.id))
    assert invalid.value.code() == grpc.StatusCode.FAILED_PRECONDITION
    invoke(case_api, "CreateInvestigationJob", pb.CreateInvestigationJobRequest(
        case_id=job.case_id, idempotency_key="new-active",
    ))
    with pytest.raises(grpc.RpcError) as conflict:
        retry(case_api, job)
    assert conflict.value.code() == grpc.StatusCode.ALREADY_EXISTS
    assert invoke(case_api, "GetInvestigationJob", pb.InvestigationJobRequest(job_id=job.id)).status == "FAILED"


def test_concurrent_creation_and_retry_are_serialized_in_postgres(case_api):
    with case_api.factory() as session:
        if session.get_bind().dialect.name != "postgresql":
            pytest.skip("La concurrencia entre sesiones requiere PostgreSQL.")
    case = invoke(case_api, "CreateCase", pb.CreateCaseRequest(offer_text="Oferta", declared_seller="Vendedor"))

    def attempt(key):
        try:
            return invoke(case_api, "CreateInvestigationJob", pb.CreateInvestigationJobRequest(
                case_id=case.id, idempotency_key=key,
            ))
        except grpc.RpcError as error:
            return error.code()

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(attempt, ["concurrent-one", "concurrent-two"]))
    assert results.count(grpc.StatusCode.ALREADY_EXISTS) == 1
    job = next(item for item in results if isinstance(item, pb.InvestigationJob))
    fail(case_api, job)
    with ThreadPoolExecutor(max_workers=2) as pool:
        accepted = list(pool.map(lambda _: retry(case_api, job), range(2)))
    assert all(item.id == job.id and item.status == "PENDING" for item in accepted)
    with case_api.factory() as session:
        assert session.query(InvestigationRetry).filter_by(job_id=job.id).count() == 1
