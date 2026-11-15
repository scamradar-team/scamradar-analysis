from concurrent import futures

import grpc
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.grpc.account_servicer import AccountServicer
from app.grpc.generated import analysis_pb2, analysis_pb2_grpc
from app.grpc.interceptors import InternalAuthInterceptor
from app.models import Account
from app.models.base import Base

TOKEN = "test-only-internal-token"


@pytest.fixture
def grpc_stub(monkeypatch):
    monkeypatch.setenv("INTERNAL_AUTH_TOKEN", TOKEN)
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    sessions = sessionmaker(bind=engine, expire_on_commit=False)
    server = grpc.server(
        futures.ThreadPoolExecutor(max_workers=2),
        interceptors=(InternalAuthInterceptor(),),
    )
    analysis_pb2_grpc.add_AccountServiceServicer_to_server(
        AccountServicer(sessions), server
    )
    port = server.add_insecure_port("localhost:0")
    server.start()
    channel = grpc.insecure_channel(f"localhost:{port}")
    grpc.channel_ready_future(channel).result(timeout=5)
    yield analysis_pb2_grpc.AccountServiceStub(channel), sessions
    channel.close()
    server.stop(0).wait()
    engine.dispose()


def call(method, request):
    return method(request, metadata=(("x-internal-token", TOKEN),))


def test_register_uses_default_name_and_user_role_without_exposing_hash(grpc_stub):
    stub, sessions = grpc_stub
    default_name = call(
        stub.Register,
        analysis_pb2.RegisterRequest(email="default@example.com", password="secret"),
    )
    named = call(
        stub.Register,
        analysis_pb2.RegisterRequest(
            email="named@example.com", password="secret", full_name="Named User"
        ),
    )
    assert default_name.full_name == "default"
    assert named.full_name == "Named User"
    assert default_name.role == analysis_pb2.USER
    assert not hasattr(default_name, "hashed_password")
    with sessions() as session:
        stored = session.query(Account).filter_by(email=default_name.email).one()
        assert stored.hashed_password != "secret"
        assert stored.verify_password("secret")


def test_register_duplicate_and_invalid_arguments(grpc_stub):
    stub, _ = grpc_stub
    request = analysis_pb2.RegisterRequest(email="same@example.com", password="secret")
    call(stub.Register, request)
    with pytest.raises(grpc.RpcError) as duplicate:
        call(stub.Register, request)
    assert duplicate.value.code() == grpc.StatusCode.ALREADY_EXISTS
    with pytest.raises(grpc.RpcError) as invalid:
        call(stub.Register, analysis_pb2.RegisterRequest(email="bad", password="secret"))
    assert invalid.value.code() == grpc.StatusCode.INVALID_ARGUMENT


def test_authenticate_validates_credentials_without_exposing_hash(grpc_stub):
    stub, _ = grpc_stub
    call(stub.Register, analysis_pb2.RegisterRequest(email="auth@example.com", password="secret"))
    account = call(
        stub.Authenticate,
        analysis_pb2.AuthenticateRequest(email="auth@example.com", password="secret"),
    )
    assert account.email == "auth@example.com"
    assert not hasattr(account, "hashed_password")
    with pytest.raises(grpc.RpcError) as invalid:
        call(
            stub.Authenticate,
            analysis_pb2.AuthenticateRequest(email="auth@example.com", password="wrong"),
        )
    assert invalid.value.code() == grpc.StatusCode.UNAUTHENTICATED


def test_get_account_returns_existing_and_not_found(grpc_stub):
    stub, _ = grpc_stub
    created = call(
        stub.Register,
        analysis_pb2.RegisterRequest(email="lookup@example.com", password="secret"),
    )
    found = call(stub.GetAccount, analysis_pb2.GetAccountRequest(account_id=created.id))
    assert (found.id, found.email, found.role) == (created.id, created.email, analysis_pb2.USER)
    with pytest.raises(grpc.RpcError) as missing:
        call(stub.GetAccount, analysis_pb2.GetAccountRequest(account_id="missing"))
    assert missing.value.code() == grpc.StatusCode.NOT_FOUND


def test_internal_token_is_required(grpc_stub):
    stub, _ = grpc_stub
    for metadata in ((), (("x-internal-token", "wrong-token"),)):
        with pytest.raises(grpc.RpcError) as rejected:
            stub.Register(
                analysis_pb2.RegisterRequest(email="guard@example.com", password="secret"),
                metadata=metadata,
            )
        assert rejected.value.code() == grpc.StatusCode.UNAUTHENTICATED
