import grpc
import pytest

from app.grpc.generated import cases_pb2


def call(api, method, request, subject=None):
    return method(request, metadata=api.metadata(subject), timeout=3)


def test_investigation_job_rpc_lifecycle_and_account_ownership(case_api):
    created = call(
        case_api, case_api.stub.CreateInvestigationJob,
        cases_pb2.CreateInvestigationJobRequest(
            idempotency_key="investigation-1",
            request_payload_json='{"domain":"example.test"}',
        ),
    )
    assert created.status == "PENDING"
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
    with pytest.raises(grpc.RpcError) as failure:
        call(
            case_api, case_api.stub.GetInvestigationJob,
            cases_pb2.InvestigationJobRequest(job_id=created.id), case_api.ids[1],
        )
    assert failure.value.code() == grpc.StatusCode.PERMISSION_DENIED


def test_investigation_rpc_translates_conflict_and_invalid_transition(case_api):
    request = cases_pb2.CreateInvestigationJobRequest(
        idempotency_key="investigation-2", request_payload_json='{"value":1}'
    )
    created = call(case_api, case_api.stub.CreateInvestigationJob, request)
    with pytest.raises(grpc.RpcError) as conflict:
        call(case_api, case_api.stub.CreateInvestigationJob, cases_pb2.CreateInvestigationJobRequest(
            idempotency_key="investigation-2", request_payload_json='{"value":2}'
        ))
    assert conflict.value.code() == grpc.StatusCode.ALREADY_EXISTS
    with pytest.raises(grpc.RpcError) as transition:
        call(case_api, case_api.stub.CompleteInvestigationJob,
             cases_pb2.CompleteInvestigationJobRequest(job_id=created.id, result_json="{}"))
    assert transition.value.code() == grpc.StatusCode.FAILED_PRECONDITION
