import grpc
import pytest

from app.grpc.generated import cases_pb2


def call(api, method, request, subject=None):
    return method(request, metadata=api.metadata(subject), timeout=3)


def create_case(api, subject=None):
    return call(
        api, api.stub.CreateCase,
        cases_pb2.CreateCaseRequest(offer_text="Oferta de prueba", declared_seller="Vendedor"),
        subject,
    )


def test_investigation_job_rpc_lifecycle_and_account_ownership(case_api):
    case = create_case(case_api)
    created = call(
        case_api, case_api.stub.CreateInvestigationJob,
        cases_pb2.CreateInvestigationJobRequest(
            idempotency_key="investigation-1",
            request_payload_json='{"domain":"example.test"}',
            case_id=case.id,
        ),
    )
    assert created.status == "PENDING"
    assert created.case_id == case.id
    assert created.attempt_count == 0 and created.max_attempts == 3
    started = call(
        case_api, case_api.stub.StartInvestigationJob,
        cases_pb2.InvestigationJobRequest(job_id=created.id),
    )
    assert started.status == "RUNNING"
    completed = call(
        case_api, case_api.stub.CompleteInvestigationJob,
        cases_pb2.CompleteInvestigationJobRequest(
            job_id=created.id, result_json='{"score":8}',
            evidence_references=["evidence://one"],
        ),
    )
    assert completed.status == "COMPLETED"
    assert completed.result_json == '{"score":8}'
    found = call(
        case_api, case_api.stub.GetInvestigationJob,
        cases_pb2.InvestigationJobRequest(job_id=created.id),
    )
    assert found == completed
    with pytest.raises(grpc.RpcError) as completed_transition:
        call(case_api, case_api.stub.StartInvestigationJob,
             cases_pb2.InvestigationJobRequest(job_id=created.id))
    assert completed_transition.value.code() == grpc.StatusCode.FAILED_PRECONDITION
    with pytest.raises(grpc.RpcError) as failure:
        call(
            case_api, case_api.stub.GetInvestigationJob,
            cases_pb2.InvestigationJobRequest(job_id=created.id), case_api.ids[1],
        )
    assert failure.value.code() == grpc.StatusCode.PERMISSION_DENIED


def test_investigation_rpc_translates_conflict_and_invalid_transition(case_api):
    case = create_case(case_api)
    request = cases_pb2.CreateInvestigationJobRequest(
        idempotency_key="investigation-2", request_payload_json='{"value":1}', case_id=case.id
    )
    created = call(case_api, case_api.stub.CreateInvestigationJob, request)
    with pytest.raises(grpc.RpcError) as conflict:
        call(case_api, case_api.stub.CreateInvestigationJob, cases_pb2.CreateInvestigationJobRequest(
            idempotency_key="investigation-2", request_payload_json='{"value":2}', case_id=case.id,
        ))
    assert conflict.value.code() == grpc.StatusCode.ALREADY_EXISTS
    with pytest.raises(grpc.RpcError) as transition:
        call(case_api, case_api.stub.CompleteInvestigationJob,
             cases_pb2.CompleteInvestigationJobRequest(job_id=created.id, result_json="{}"))
    assert transition.value.code() == grpc.StatusCode.FAILED_PRECONDITION


def test_investigation_retries_are_bounded_and_case_link_is_validated(case_api):
    case = create_case(case_api)
    with pytest.raises(grpc.RpcError) as missing:
        call(case_api, case_api.stub.CreateInvestigationJob, cases_pb2.CreateInvestigationJobRequest(
            idempotency_key="missing-case",
        ))
    assert missing.value.code() == grpc.StatusCode.INVALID_ARGUMENT

    with pytest.raises(grpc.RpcError) as foreign:
        call(case_api, case_api.stub.CreateInvestigationJob, cases_pb2.CreateInvestigationJobRequest(
            idempotency_key="foreign-case", case_id=case.id,
        ), case_api.ids[1])
    assert foreign.value.code() == grpc.StatusCode.NOT_FOUND

    job = call(case_api, case_api.stub.CreateInvestigationJob, cases_pb2.CreateInvestigationJobRequest(
        idempotency_key="bounded-retry", case_id=case.id,
    ))
    for attempt in range(1, job.max_attempts + 1):
        if attempt > 1:
            call(case_api, case_api.stub.RetryInvestigationJob,
                 cases_pb2.RetryInvestigationJobRequest(job_id=job.id, idempotency_key=f"retry-{attempt}"))
        started = call(case_api, case_api.stub.StartInvestigationJob,
                       cases_pb2.InvestigationJobRequest(job_id=job.id))
        assert started.attempt_count == attempt
        failed = call(case_api, case_api.stub.FailInvestigationJob,
                      cases_pb2.InvestigationJobRequest(
                          job_id=job.id, failure_code="PROVIDER_UNAVAILABLE",
                      ))
        assert failed.failure_code == "PROVIDER_UNAVAILABLE"
    with pytest.raises(grpc.RpcError) as exhausted:
        call(case_api, case_api.stub.StartInvestigationJob,
             cases_pb2.InvestigationJobRequest(job_id=job.id))
    assert exhausted.value.code() == grpc.StatusCode.FAILED_PRECONDITION
