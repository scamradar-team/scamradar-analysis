"""Enlaces gRPC compactos construidos a partir de los mensajes generados."""
import grpc

from app.grpc.generated import cases_pb2

SERVICE = "scamradar.cases.v1.Cases"
_OPERATIONS = {
    "CreateCase": (cases_pb2.CreateCaseRequest, cases_pb2.Case),
    "GetCase": (cases_pb2.CaseRequest, cases_pb2.Case),
    "ListCases": (cases_pb2.ListCasesRequest, cases_pb2.CaseConnection),
    "GetAnalysis": (cases_pb2.CaseRequest, cases_pb2.AnalysisReply),
    "CreateInvestigationJob": (
        cases_pb2.CreateInvestigationJobRequest, cases_pb2.InvestigationJob,
    ),
    "GetInvestigationJob": (
        cases_pb2.InvestigationJobRequest, cases_pb2.InvestigationJob,
    ),
    "RetryInvestigationJob": (
        cases_pb2.RetryInvestigationJobRequest, cases_pb2.InvestigationJob,
    ),
    "StartInvestigationJob": (
        cases_pb2.InvestigationJobRequest, cases_pb2.InvestigationJob,
    ),
    "CompleteInvestigationJob": (
        cases_pb2.CompleteInvestigationJobRequest, cases_pb2.InvestigationJob,
    ),
    "FailInvestigationJob": (
        cases_pb2.InvestigationJobRequest, cases_pb2.InvestigationJob,
    ),
}


class CasesStub:
    def __init__(self, channel):
        for name, (request, response) in _OPERATIONS.items():
            setattr(self, name, channel.unary_unary(
                f"/{SERVICE}/{name}", request_serializer=request.SerializeToString,
                response_deserializer=response.FromString,
            ))


def add_cases_to_server(servicer, server):
    handlers = {
        name: grpc.unary_unary_rpc_method_handler(
            getattr(servicer, name), request_deserializer=request.FromString,
            response_serializer=response.SerializeToString,
        )
        for name, (request, response) in _OPERATIONS.items()
    }
    server.add_generic_rpc_handlers((grpc.method_handlers_generic_handler(SERVICE, handlers),))
