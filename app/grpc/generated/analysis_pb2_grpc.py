# Generado por el complemento compilador de gRPC para Python.
import grpc
from . import analysis_pb2 as analysis__pb2


class AccountServiceStub:
    def __init__(self, channel):
        self.Register = channel.unary_unary(
            "/scamradar.analysis.v1.AccountService/Register",
            request_serializer=analysis__pb2.RegisterRequest.SerializeToString,
            response_deserializer=analysis__pb2.Account.FromString,
        )
        self.Authenticate = channel.unary_unary(
            "/scamradar.analysis.v1.AccountService/Authenticate",
            request_serializer=analysis__pb2.AuthenticateRequest.SerializeToString,
            response_deserializer=analysis__pb2.Account.FromString,
        )
        self.GetAccount = channel.unary_unary(
            "/scamradar.analysis.v1.AccountService/GetAccount",
            request_serializer=analysis__pb2.GetAccountRequest.SerializeToString,
            response_deserializer=analysis__pb2.Account.FromString,
        )


class AccountServiceServicer:
    def Register(self, request, context):
        context.abort(grpc.StatusCode.UNIMPLEMENTED, "Method not implemented")

    def Authenticate(self, request, context):
        context.abort(grpc.StatusCode.UNIMPLEMENTED, "Method not implemented")

    def GetAccount(self, request, context):
        context.abort(grpc.StatusCode.UNIMPLEMENTED, "Method not implemented")


def add_AccountServiceServicer_to_server(servicer, server):
    handlers = {
        "Register": grpc.unary_unary_rpc_method_handler(
            servicer.Register,
            request_deserializer=analysis__pb2.RegisterRequest.FromString,
            response_serializer=analysis__pb2.Account.SerializeToString,
        ),
        "Authenticate": grpc.unary_unary_rpc_method_handler(
            servicer.Authenticate,
            request_deserializer=analysis__pb2.AuthenticateRequest.FromString,
            response_serializer=analysis__pb2.Account.SerializeToString,
        ),
        "GetAccount": grpc.unary_unary_rpc_method_handler(
            servicer.GetAccount,
            request_deserializer=analysis__pb2.GetAccountRequest.FromString,
            response_serializer=analysis__pb2.Account.SerializeToString,
        ),
    }
    server.add_generic_rpc_handlers(
        (grpc.method_handlers_generic_handler("scamradar.analysis.v1.AccountService", handlers),)
    )
