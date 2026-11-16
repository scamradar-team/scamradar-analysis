import json
from uuid import uuid4

import grpc
import pytest

from app.cases.errors import CaseFailure
from app.cases.validation import validate_offer
from app.grpc.generated import cases_pb2


@pytest.mark.parametrize("values", [
    {"offer_text": ""}, {"offer_text": " "}, {"offer_text": "x" * 10001},
    {"declared_seller": ""}, {"declared_seller": "x" * 201},
    {"offer_url": ""}, {"offer_url": "javascript:alert(1)"},
    {"offer_url": "https://usuario:clave@example.test/oferta"},
    {"offer_url": "https://localhost/"}, {"offer_url": "https://127.0.0.1/"},
    {"offer_url": "https://example.test:99999/"}, {"offer_url": "https://example.test/\ntexto"},
    {"offer_url": "https://example.test/" + "x" * 2048},
])
def test_invalid_offer_is_rejected_over_grpc(case_api, values):
    request = {"offer_text": "Oferta", "declared_seller": "Vendedor"} | values
    with pytest.raises(grpc.RpcError) as failure:
        case_api.stub.CreateCase(cases_pb2.CreateCaseRequest(**request), metadata=case_api.metadata(), timeout=3)
    assert failure.value.code() == grpc.StatusCode.INVALID_ARGUMENT


@pytest.mark.parametrize("identity", [
    None, {}, {"subjectId": "otro"},
    {"subjectId": str(uuid4()), "role": "ADMIN", "correlationId": str(uuid4()), "authVersion": True},
    {"subjectId": str(uuid4()), "role": "ANALYST", "correlationId": str(uuid4()), "authVersion": 1},
    {"subjectId": str(uuid4()), "role": [], "correlationId": str(uuid4()), "authVersion": 1},
])
def test_missing_or_invalid_identity_is_rejected(case_api, identity):
    metadata = [("x-internal-token", case_api.token)]
    if identity is not None:
        metadata.append(("x-scamradar-identity", json.dumps(identity)))
    with pytest.raises(grpc.RpcError) as failure:
        case_api.stub.GetCase(cases_pb2.CaseRequest(case_id=str(uuid4())), metadata=metadata, timeout=3)
    assert failure.value.code() == grpc.StatusCode.UNAUTHENTICATED


def test_internal_token_is_required_before_trusting_identity(case_api):
    metadata = [(key, value) for key, value in case_api.metadata() if key != "x-internal-token"]
    with pytest.raises(grpc.RpcError) as failure:
        case_api.stub.GetCase(cases_pb2.CaseRequest(case_id=str(uuid4())), metadata=metadata, timeout=3)
    assert failure.value.code() == grpc.StatusCode.UNAUTHENTICATED


def test_duplicate_identity_header_is_rejected(case_api):
    metadata = case_api.metadata()
    with pytest.raises(grpc.RpcError) as failure:
        case_api.stub.GetCase(cases_pb2.CaseRequest(case_id=str(uuid4())), metadata=metadata + (metadata[1],), timeout=3)
    assert failure.value.code() == grpc.StatusCode.UNAUTHENTICATED


def test_invalid_case_id_and_nonexistent_actor_are_distinct_input_errors(case_api):
    with pytest.raises(grpc.RpcError) as failure:
        case_api.stub.GetCase(cases_pb2.CaseRequest(case_id="../otro"), metadata=case_api.metadata(), timeout=3)
    assert failure.value.code() == grpc.StatusCode.INVALID_ARGUMENT
    with pytest.raises(grpc.RpcError) as failure:
        case_api.stub.CreateCase(cases_pb2.CreateCaseRequest(offer_text="Oferta", declared_seller="Vendedor"),
                                metadata=case_api.metadata(str(uuid4())), timeout=3)
    assert failure.value.code() == grpc.StatusCode.UNAUTHENTICATED


def test_normalizes_idna_without_visiting_the_url():
    result = validate_offer(" Oferta ", " Vendedor ", "https://WWW.Ñandú.test./ruta")
    assert result["domain"] == "www.xn--and-6ma2c.test"
    assert result["offer_text"] == "Oferta"
    assert result["declared_seller"] == "Vendedor"
    with pytest.raises(CaseFailure):
        validate_offer("Oferta", "Vendedor", "https://-invalido.test")
