import json
import os
from concurrent import futures
from types import SimpleNamespace
from uuid import uuid4

import grpc
import pytest
from sqlalchemy.orm import sessionmaker

from app.grpc.case_bindings import CasesStub, add_cases_to_server
from app.grpc.case_servicer import CasesServicer
from app.grpc.interceptors import InternalAuthInterceptor
from app.models import Account, AccountRole


@pytest.fixture
def case_api(session, engine):
    owners = []
    for index, role in enumerate([AccountRole.USER, AccountRole.USER, AccountRole.ADMIN]):
        account = Account(email=f"caso-{uuid4()}@example.test", full_name=f"Prueba {index}", role=role)
        account.set_password("ClaveTemporalDePrueba123!")
        session.add(account)
        owners.append(account)
    session.commit()
    ids = [account.id for account in owners]
    token = os.getenv("INTERNAL_AUTH_TOKEN", "credencial-exclusiva-de-pruebas")
    factory = sessionmaker(bind=engine, expire_on_commit=False)
    server = grpc.server(futures.ThreadPoolExecutor(max_workers=4), interceptors=(InternalAuthInterceptor(token),))
    add_cases_to_server(CasesServicer(factory), server)
    port = server.add_insecure_port("127.0.0.1:0")
    server.start()
    channel = grpc.insecure_channel(f"127.0.0.1:{port}")
    grpc.channel_ready_future(channel).result(timeout=5)

    def metadata(subject=None, role="USER"):
        identity = {"subjectId": subject or ids[0], "role": role, "correlationId": str(uuid4()), "authVersion": 1}
        return (("x-internal-token", token), ("x-scamradar-identity", json.dumps(identity)))

    yield SimpleNamespace(stub=CasesStub(channel), ids=ids, metadata=metadata, factory=factory, token=token)
    channel.close()
    server.stop(0).wait()
