from uuid import uuid4

import grpc
import pytest
from sqlalchemy import func, select

from app.grpc.generated import cases_pb2
from app.models import Case, CaseAnalysis


def create(api, **overrides):
    values = {"offer_text": "Envíame tu contraseña. Actúa ahora y paga un anticipo.",
              "declared_seller": "Vendedor declarado", "offer_url": "https://Tienda.Example.test/oferta"}
    return api.stub.CreateCase(cases_pb2.CreateCaseRequest(**(values | overrides)), metadata=api.metadata(), timeout=3)


def test_create_retrieve_and_analysis_are_persisted(case_api):
    case = create(case_api)
    assert case.status == cases_pb2.COMPLETED
    assert case.domain == "tienda.example.test"
    assert case.created_at.endswith("Z")
    request = cases_pb2.CaseRequest(case_id=case.id)
    found = case_api.stub.GetCase(request, metadata=case_api.metadata(), timeout=3)
    assert found == case
    result = case_api.stub.GetAnalysis(request, metadata=case_api.metadata(), timeout=3)
    assert result.found
    assert result.analysis.score == 100
    assert result.analysis.band == cases_pb2.HIGH
    assert result.analysis.rules_version == "v1.0"
    assert result.analysis.thresholds.medium_from == 40
    evidence_ids = {item.id for item in result.analysis.evidence}
    assert all(set(rule.evidence_ids) <= evidence_ids for rule in result.analysis.activated_rules)
    with case_api.factory() as session:
        saved = session.get(Case, case.id)
        assert saved.account_id == case_api.ids[0]
        assert saved.is_private
        analysis = session.scalar(select(CaseAnalysis).where(CaseAnalysis.case_id == case.id))
        assert analysis.snapshot["id"] == result.analysis.id
        assert case_api.reports.domains[-1] == "tienda.example.test"
        assert result.analysis.pending_reports[0].evidence_references == ["evidence://pending"]
        assert result.analysis.validated_reports[0].evidence_references == ["evidence://validated"]
        event, routing_key = case_api.publisher.events[-1]
        assert event["eventType"] == "AnalysisCompleted"
        assert event["payload"]["caseId"] == case.id
        assert set(event["payload"]) == {"analysisId", "caseId", "subjectId", "domain"}
        assert routing_key == "analysis.completed.v1"


def test_reports_transport_failure_is_explicit_and_does_not_complete_case(case_api):
        from app.grpc.reports_client import ReportsUnavailableError

        case_api.reports.failure = ReportsUnavailableError("Reports is unavailable.")
        with pytest.raises(grpc.RpcError) as failure:
            create(case_api)
        assert failure.value.code() == grpc.StatusCode.UNAVAILABLE
        assert case_api.publisher.events == []
        with case_api.factory() as session:
            assert session.scalar(select(func.count()).select_from(Case)) == 0


def test_retrieval_does_not_recompute_rules(case_api, monkeypatch):
    case = create(case_api)
    request = cases_pb2.CaseRequest(case_id=case.id)
    initial = case_api.stub.GetAnalysis(request, metadata=case_api.metadata(), timeout=3)
    def unexpected(*_args):
        raise RuntimeError("No se debe recalcular al consultar.")
    monkeypatch.setattr("app.cases.snapshot.analyze_offer", unexpected)
    assert case_api.stub.GetAnalysis(request, metadata=case_api.metadata(), timeout=3) == initial


@pytest.mark.parametrize("owner_index,role", [(1, "USER"), (2, "ADMIN")])
def test_other_users_and_admin_cannot_read_a_private_case(case_api, owner_index, role):
    case = create(case_api)
    metadata = case_api.metadata(case_api.ids[owner_index], role)
    for method in [case_api.stub.GetCase, case_api.stub.GetAnalysis]:
        errors = []
        for case_id in [case.id, str(uuid4())]:
            with pytest.raises(grpc.RpcError) as failure:
                method(cases_pb2.CaseRequest(case_id=case_id), metadata=metadata, timeout=3)
            errors.append((failure.value.code(), failure.value.details()))
        assert errors[0] == errors[1]
        assert errors[0][0] == grpc.StatusCode.NOT_FOUND


def test_no_url_and_no_signals_produce_an_orientative_zero_score(case_api):
    case = case_api.stub.CreateCase(cases_pb2.CreateCaseRequest(
        offer_text="Se describe el horario y las responsabilidades.", declared_seller="Vendedor declarado"
    ), metadata=case_api.metadata(), timeout=3)
    assert not case.HasField("offer_url") and not case.HasField("domain")
    result = case_api.stub.GetAnalysis(cases_pb2.CaseRequest(case_id=case.id), metadata=case_api.metadata(), timeout=3)
    assert result.found and result.analysis.score == 0
    assert result.analysis.band == cases_pb2.LOW
    assert not result.analysis.evidence


def test_legacy_case_has_no_fabricated_analysis(case_api):
    with case_api.factory() as session:
        case = Case(title="Anterior", summary="Texto anterior", account_id=case_api.ids[0])
        session.add(case)
        session.commit()
        case_id = case.id
    result = case_api.stub.GetAnalysis(cases_pb2.CaseRequest(case_id=case_id), metadata=case_api.metadata(), timeout=3)
    assert not result.found
    assert not result.HasField("analysis")


def test_failure_during_persistence_rolls_back_the_case(case_api, monkeypatch):
    monkeypatch.setattr("app.cases.service.build_snapshot", lambda *_: {"id": str(uuid4()), "invalid": {object()}})
    with pytest.raises(grpc.RpcError) as failure:
        create(case_api)
    assert failure.value.code() == grpc.StatusCode.INTERNAL
    assert failure.value.details() == "No se pudo completar la operación de casos."
    with case_api.factory() as session:
        assert session.scalar(select(func.count()).select_from(Case)) == 0


def test_requests_do_not_accept_owner_or_role_fields():
    assert set(cases_pb2.CreateCaseRequest.DESCRIPTOR.fields_by_name) == {"offer_text", "offer_url", "declared_seller"}
    assert set(cases_pb2.CaseRequest.DESCRIPTOR.fields_by_name) == {"case_id"}
