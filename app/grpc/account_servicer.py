from sqlalchemy.exc import IntegrityError

import grpc
from app.grpc.generated import analysis_pb2, analysis_pb2_grpc
from app.models import Account, AccountRole

_ROLE_TO_PROTO = {
    AccountRole.USER: analysis_pb2.USER,
    AccountRole.ADMIN: analysis_pb2.ADMIN,
    AccountRole.ANALYST: analysis_pb2.ANALYST,
    AccountRole.REVIEWER: analysis_pb2.REVIEWER,
}


class AccountServicer(analysis_pb2_grpc.AccountServiceServicer):
    def __init__(self, session_factory):
        self.session_factory = session_factory

    def Register(self, request, context):
        email = request.email.strip().lower()
        if not self._valid_email(email) or not request.password:
            context.abort(grpc.StatusCode.INVALID_ARGUMENT, "Valid email and password are required")
        name = request.full_name.strip() or email.split("@", 1)[0]
        account = Account(email=email, full_name=name, role=AccountRole.USER)
        account.set_password(request.password)
        with self.session_factory() as session:
            session.add(account)
            try:
                session.commit()
            except IntegrityError:
                session.rollback()
                context.abort(grpc.StatusCode.ALREADY_EXISTS, "Email is already registered")
            return self._response(account)

    def Authenticate(self, request, context):
        email = request.email.strip().lower()
        if not self._valid_email(email) or not request.password:
            context.abort(grpc.StatusCode.INVALID_ARGUMENT, "Valid email and password are required")
        with self.session_factory() as session:
            account = session.query(Account).filter_by(email=email).one_or_none()
            if account is None or not account.verify_password(request.password):
                context.abort(grpc.StatusCode.UNAUTHENTICATED, "Invalid credentials")
            return self._response(account)

    def GetAccount(self, request, context):
        if not request.account_id.strip():
            context.abort(grpc.StatusCode.INVALID_ARGUMENT, "Account ID is required")
        with self.session_factory() as session:
            account = session.get(Account, request.account_id)
            if account is None:
                context.abort(grpc.StatusCode.NOT_FOUND, "Account not found")
            return self._response(account)

    @staticmethod
    def _valid_email(email: str) -> bool:
        return email.count("@") == 1 and all(email.split("@"))

    @staticmethod
    def _response(account):
        return analysis_pb2.Account(
            id=account.id,
            email=account.email,
            full_name=account.full_name,
            role=_ROLE_TO_PROTO[account.role],
        )
