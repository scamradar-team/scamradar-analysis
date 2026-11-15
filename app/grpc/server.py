from concurrent import futures
import os

import grpc
from app.db.session import SessionLocal
from app.grpc.account_servicer import AccountServicer
from app.grpc.generated import analysis_pb2_grpc
from app.grpc.interceptors import InternalAuthInterceptor


def serve() -> None:
    port = int(os.getenv("GRPC_PORT", "50051"))
    server = grpc.server(
        futures.ThreadPoolExecutor(max_workers=10),
        interceptors=(InternalAuthInterceptor(),),
    )
    analysis_pb2_grpc.add_AccountServiceServicer_to_server(
        AccountServicer(SessionLocal), server
    )
    server.add_insecure_port(f"[::]:{port}")
    server.start()
    server.wait_for_termination()


if __name__ == "__main__":
    serve()
