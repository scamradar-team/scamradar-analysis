import hmac
import os

import grpc


class InternalAuthInterceptor(grpc.ServerInterceptor):
    def __init__(self, token: str | None = None):
        self.token = token if token is not None else os.getenv("INTERNAL_AUTH_TOKEN", "")

    def intercept_service(self, continuation, handler_call_details):
        handler = continuation(handler_call_details)
        if handler is None or self._is_authorized(handler_call_details.invocation_metadata):
            return handler
        return grpc.unary_unary_rpc_method_handler(
            self._reject,
            request_deserializer=handler.request_deserializer,
            response_serializer=handler.response_serializer,
        )

    def _is_authorized(self, metadata) -> bool:
        supplied = next(
            (value for key, value in metadata if key.lower() == "x-internal-token"),
            "",
        )
        return (
            bool(self.token)
            and isinstance(supplied, str)
            and hmac.compare_digest(supplied, self.token)
        )

    @staticmethod
    def _reject(request, context):
        context.abort(grpc.StatusCode.UNAUTHENTICATED, "Invalid internal token")
