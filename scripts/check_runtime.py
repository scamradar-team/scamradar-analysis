"""Comprobación de imagen con cuenta temporal y llamada de casos autorizada."""
import json
import os
import secrets
from uuid import uuid4

import grpc

from app.grpc.case_bindings import CasesStub
from app.grpc.generated import analysis_pb2, analysis_pb2_grpc, cases_pb2


def main() -> int:
    token = os.environ.get("INTERNAL_AUTH_TOKEN", "")
    if len(token) < 24:
        print("La comprobación requiere una credencial interna temporal.")
        return 1
    try:
        with grpc.insecure_channel(os.getenv("CHECK_GRPC_TARGET", "runtime:50051")) as channel:
            grpc.channel_ready_future(channel).result(timeout=15)
            accounts = analysis_pb2_grpc.AccountServiceStub(channel)
            metadata = (("x-internal-token", token),)
            email = f"arranque-{uuid4()}@example.test"
            account = accounts.Register(analysis_pb2.RegisterRequest(
                email=email, password=secrets.token_urlsafe(24),
            ), metadata=metadata, timeout=5)
            recovered = accounts.GetAccount(analysis_pb2.GetAccountRequest(
                account_id=account.id,
            ), metadata=metadata, timeout=5)
            if not account.id or recovered.email != email or recovered.role != analysis_pb2.USER:
                raise ValueError()
            identity = {"subjectId": account.id, "role": "USER",
                        "correlationId": str(uuid4()), "authVersion": 1}
            private_metadata = (*metadata, ("x-scamradar-identity", json.dumps(identity)))
            page = CasesStub(channel).ListCases(cases_pb2.ListCasesRequest(),
                                               metadata=private_metadata, timeout=5)
            if page.nodes or page.page_info.has_next_page:
                raise ValueError()
        print("Imagen iniciada: cuenta persistida y consulta privada gRPC comprobadas.")
        return 0
    except (grpc.RpcError, grpc.FutureTimeoutError, ValueError):
        print("No se pudo comprobar el arranque y la respuesta del servicio.")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
