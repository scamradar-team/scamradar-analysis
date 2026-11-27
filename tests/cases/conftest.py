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
from app.grpc.reports_client import DomainReportHistory
from app.grpc.generated import reports_pb2
from app.models import Account, AccountRole


@pytest.fixture
def case_api(session, engine):
    class Reports:
        def __init__(self):
            self.domains = []
            self.failure = None

        def get_domain_history(self, domain):
            self.domains.append(domain)
            if self.failure:
                raise self.failure
            pending = reports_pb2.ReportDetail(
                report_id="pending-report", title="Pendiente",
                evidence_references=["evidence://pending"],
            )
            validated = reports_pb2.ReportDetail(
                report_id="validated-report", title="Validado",
                evidence_references=["evidence://validated"],
            )
            return DomainReportHistory((pending,), (validated,), 1, 1, 2)

    class Publisher:
        def __init__(self):
            self.events = []

        def publish(self, event, routing_key=None):
            self.events.append((event, routing_key or "analysis.completed.v1"))

    reports, publisher = Reports(), Publisher()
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
    add_cases_to_server(CasesServicer(factory, reports, publisher, token), server)
    port = server.add_insecure_port("127.0.0.1:0")
    server.start()
    channel = grpc.insecure_channel(f"127.0.0.1:{port}")
    grpc.channel_ready_future(channel).result(timeout=5)

    def metadata(subject=None, role="USER"):
        identity = {"subjectId": subject or ids[0], "role": role, "correlationId": str(uuid4()), "authVersion": 1}
        return (("x-internal-token", token), ("x-scamradar-identity", json.dumps(identity)))

    yield SimpleNamespace(
        stub=CasesStub(channel), ids=ids, metadata=metadata, factory=factory,
        token=token, reports=reports, publisher=publisher,
    )
    channel.close()
    server.stop(0).wait()
