import os
from dataclasses import dataclass

import grpc

from app.analysis.domain import normalize_domain
from app.grpc.generated import reports_pb2, reports_pb2_grpc

_MAX_RETRIES = 5


class ReportsClientError(RuntimeError):
    """Error explícito devuelto al fallar una consulta a Reports."""


class ReportsUnavailableError(ReportsClientError):
    """Reports no está disponible tras agotar los reintentos."""


@dataclass(frozen=True)
class DomainReportHistory:
    pending: tuple[reports_pb2.ReportDetail, ...]
    validated: tuple[reports_pb2.ReportDetail, ...]
    pending_count: int
    validated_count: int
    total_count: int


class ReportsClient:
    def __init__(self, target=None, timeout=None, max_retries=None, stub=None):
        configured_timeout = os.getenv("REPORTS_GRPC_TIMEOUT_SECONDS", "3")
        self.timeout = float(configured_timeout if timeout is None else timeout)
        self.max_retries = int(
            os.getenv("REPORTS_GRPC_MAX_RETRIES", "2") if max_retries is None else max_retries
        )
        self.target = target or os.getenv("REPORTS_GRPC_TARGET", "scamradar-reports:50052")
        if self.timeout <= 0 or not 0 <= self.max_retries <= _MAX_RETRIES:
            raise ValueError(f"gRPC timeout must be positive and retries between 0 and {_MAX_RETRIES}.")
        self._channel = None
        if stub is None:
            self._channel = grpc.insecure_channel(self.target)
            stub = reports_pb2_grpc.ReportsStub(self._channel)
        self.stub = stub

    def close(self):
        if self._channel is not None:
            self._channel.close()

    def get_domain_history(self, domain: str) -> DomainReportHistory:
        normalized = normalize_domain(domain)
        request = reports_pb2.ReportHistoryRequest(domain=normalized)
        for attempt in range(self.max_retries + 1):
            try:
                response = self.stub.ListReportHistory(request, timeout=self.timeout)
                return DomainReportHistory(
                    pending=tuple(response.pending_items),
                    validated=tuple(response.validated_items),
                    pending_count=response.pending_count,
                    validated_count=response.validated_count,
                    total_count=response.total_count,
                )
            except grpc.RpcError as error:
                transient = error.code() in {
                    grpc.StatusCode.UNAVAILABLE,
                    grpc.StatusCode.DEADLINE_EXCEEDED,
                }
                if transient and attempt < self.max_retries:
                    continue
                if transient:
                    raise ReportsUnavailableError(
                        f"Reports query failed after {attempt + 1} attempts."
                    ) from error
                raise ReportsClientError("Reports rejected the domain history query.") from error
        raise ReportsUnavailableError("Reports query did not complete.")
