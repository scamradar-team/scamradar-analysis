import grpc
import pytest

from app.analysis.domain import normalize_domain
from app.grpc.generated import reports_pb2
from app.grpc.reports_client import ReportsClient, ReportsUnavailableError


class RpcFailure(grpc.RpcError):
    def __init__(self, status):
        self.status = status

    def code(self):
        return self.status


class Stub:
    def __init__(self, responses):
        self.responses = iter(responses)
        self.calls = []

    def ListReportHistory(self, request, timeout):
        self.calls.append((request, timeout))
        value = next(self.responses)
        if isinstance(value, Exception):
            raise value
        return value


def test_domain_normalization_and_active_status_separation():
    assert normalize_domain("  MÁRCA.Example. ") == "xn--mrca-5na.example"
    response = reports_pb2.ReportHistoryResponse(
        pending_count=1, validated_count=1, total_count=2,
        pending_items=[reports_pb2.ReportDetail(evidence_references=["pending-ref"])],
        validated_items=[reports_pb2.ReportDetail(evidence_references=["valid-ref"])],
    )
    stub = Stub([response])
    history = ReportsClient(stub=stub).get_domain_history("  MÁRCA.Example. ")
    assert (history.pending_count, history.validated_count, history.total_count) == (1, 1, 2)
    assert history.pending[0].evidence_references == ["pending-ref"]
    assert history.validated[0].evidence_references == ["valid-ref"]
    assert stub.calls[0][0].domain == "xn--mrca-5na.example"


def test_retries_transient_error_and_sets_rpc_timeout():
    result = reports_pb2.ReportHistoryResponse(pending_count=2)
    stub = Stub([RpcFailure(grpc.StatusCode.UNAVAILABLE), result])
    history = ReportsClient(stub=stub, timeout=0.4, max_retries=1).get_domain_history("example.com")
    assert history.pending_count == 2
    assert [call[1] for call in stub.calls] == [0.4, 0.4]


def test_exhausted_transport_failure_raises_instead_of_returning_empty_history():
    stub = Stub([
        RpcFailure(grpc.StatusCode.DEADLINE_EXCEEDED),
        RpcFailure(grpc.StatusCode.UNAVAILABLE),
    ])
    with pytest.raises(ReportsUnavailableError):
        ReportsClient(stub=stub, max_retries=1).get_domain_history("example.com")
    assert len(stub.calls) == 2


def test_invalid_domain_is_rejected_before_external_call():
    stub = Stub([])
    with pytest.raises(ValueError):
        ReportsClient(stub=stub).get_domain_history("https://example.com")
    assert stub.calls == []
