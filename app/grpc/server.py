from concurrent import futures
import os
import signal

import grpc
from app.db.session import SessionLocal
from app.events.outbox_worker import OutboxWorker
from app.grpc.account_servicer import AccountServicer
from app.grpc.generated import analysis_pb2_grpc
from app.grpc.interceptors import InternalAuthInterceptor
from app.grpc.case_bindings import add_cases_to_server
from app.grpc.case_servicer import CasesServicer


def serve() -> None:
    port = int(os.getenv("GRPC_PORT", "50051"))
    server = grpc.server(
        futures.ThreadPoolExecutor(max_workers=10),
        interceptors=(InternalAuthInterceptor(),),
    )
    analysis_pb2_grpc.add_AccountServiceServicer_to_server(
        AccountServicer(SessionLocal), server
    )
    add_cases_to_server(CasesServicer(SessionLocal), server)
    server.add_insecure_port(f"[::]:{port}")
    server.start()
    worker = OutboxWorker(SessionLocal)
    worker.start()
    previous_handlers = {}

    def stop_server(signum, frame):
        server.stop(grace=10)

    try:
        for signal_name in ("SIGINT", "SIGTERM"):
            signal_value = getattr(signal, signal_name, None)
            if signal_value is not None:
                previous_handlers[signal_value] = signal.signal(signal_value, stop_server)
        server.wait_for_termination()
    finally:
        worker.stop(timeout=10)
        for signal_value, handler in previous_handlers.items():
            signal.signal(signal_value, handler)


if __name__ == "__main__":
    serve()
