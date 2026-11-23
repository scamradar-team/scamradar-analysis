import json
import os
import socket
import subprocess
import sys
from uuid import uuid4

import grpc
import pytest

from app.grpc.case_bindings import CasesStub
from app.grpc.generated import analysis_pb2, analysis_pb2_grpc, cases_pb2


def test_production_server_registers_cases_and_preserves_results_after_restart(session):
    if os.getenv("TEST_DATABASE_URL", "").startswith("sqlite"):
        pytest.skip("La prueba de reinicio entre procesos requiere persistencia PostgreSQL.")
    with socket.socket() as reserve:
        reserve.bind(("127.0.0.1", 0))
        port = reserve.getsockname()[1]
    processes, channels = [], []
    token = os.environ["INTERNAL_AUTH_TOKEN"]

    def start():
        process = subprocess.Popen([sys.executable, "-m", "app.grpc.server"],
                                   env=dict(os.environ, GRPC_PORT=str(port)),
                                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        processes.append(process)
        channel = grpc.insecure_channel(f"127.0.0.1:{port}")
        channels.append(channel)
        grpc.channel_ready_future(channel).result(timeout=10)
        return channel

    try:
        channel = start()
        accounts = analysis_pb2_grpc.AccountServiceStub(channel)
        account = accounts.Register(analysis_pb2.RegisterRequest(
            email=f"proceso-{uuid4()}@example.test", password="ClaveTemporalDePrueba123!"
        ), metadata=(("x-internal-token", token),), timeout=3)
        metadata = (("x-internal-token", token), ("x-scamradar-identity", json.dumps({
            "subjectId": account.id, "role": "USER", "correlationId": str(uuid4()), "authVersion": 1,
        })))
        cases = CasesStub(channel)
        created = cases.CreateCase(cases_pb2.CreateCaseRequest(
            offer_text="Paga un anticipo.", declared_seller="Vendedor declarado"
        ), metadata=metadata, timeout=3)
        request = cases_pb2.CaseRequest(case_id=created.id)
        original = cases.GetAnalysis(request, metadata=metadata, timeout=3)
        assert original.found and original.analysis.score == 40
        channel.close()
        processes[0].terminate()
        processes[0].wait(timeout=5)
        restarted = CasesStub(start())
        assert restarted.GetCase(request, metadata=metadata, timeout=3) == created
        assert restarted.GetAnalysis(request, metadata=metadata, timeout=3) == original
    finally:
        for channel in channels:
            channel.close()
        for process in processes:
            if process.poll() is None:
                process.terminate()
                process.wait(timeout=5)
