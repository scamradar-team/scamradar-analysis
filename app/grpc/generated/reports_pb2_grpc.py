import grpc

from . import reports_pb2 as reports__pb2


class ReportsStub:
    def __init__(self, channel):
        self.NormalizeDomain = channel.unary_unary(
            "/reports.Reports/NormalizeDomain",
            request_serializer=reports__pb2.NormalizeDomainRequest.SerializeToString,
            response_deserializer=reports__pb2.NormalizeDomainResponse.FromString,
        )
        self.GetReportDetail = channel.unary_unary(
            "/reports.Reports/GetReportDetail",
            request_serializer=reports__pb2.ReportDetailRequest.SerializeToString,
            response_deserializer=reports__pb2.ReportDetail.FromString,
        )
        self.ListReportHistory = channel.unary_unary(
            "/reports.Reports/ListReportHistory",
            request_serializer=reports__pb2.ReportHistoryRequest.SerializeToString,
            response_deserializer=reports__pb2.ReportHistoryResponse.FromString,
        )
        self.ReviewAdministrative = channel.unary_unary(
            "/reports.Reports/ReviewAdministrative",
            request_serializer=reports__pb2.ReviewAdministrativeRequest.SerializeToString,
            response_deserializer=reports__pb2.ReviewAdministrativeResponse.FromString,
        )
