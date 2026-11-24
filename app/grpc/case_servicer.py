from datetime import timezone

import grpc

from app.cases.errors import CaseFailure
from app.cases.service import CaseService
from app.grpc.case_identity import read_case_context
from app.grpc.generated import cases_pb2
from app.grpc.investigation_servicer import InvestigationJobMethods
from app.events.publisher import EventPublishError
from app.grpc.reports_client import ReportsClientError

_ERRORS = {
    "BAD_USER_INPUT": (grpc.StatusCode.INVALID_ARGUMENT, "Los datos del caso no son válidos."),
    "NOT_FOUND": (grpc.StatusCode.NOT_FOUND, "No se encontró el caso."),
    "UNAUTHENTICATED": (grpc.StatusCode.UNAUTHENTICATED, "La identidad no es válida."),
}


def case_message(case):
    result = cases_pb2.Case(
        id=case.id, offer_text=case.offer_text, declared_seller=case.declared_seller,
        status=cases_pb2.CaseStatus.Value(case.status),
        created_at=case.created_at.astimezone(timezone.utc).isoformat().replace("+00:00", "Z"),
        updated_at=case.updated_at.astimezone(timezone.utc).isoformat().replace("+00:00", "Z"),
    )
    if case.offer_url is not None:
        result.offer_url = case.offer_url
    if case.domain is not None:
        result.domain = case.domain
    return result


class CasesServicer(InvestigationJobMethods):
    def __init__(self, session_factory, reports_client=None, event_publisher=None):
        self.session_factory = session_factory
        self.reports_client = reports_client
        self.event_publisher = event_publisher

    def _execute(self, context, operation):
        identity = read_case_context(context)
        try:
            with self.session_factory() as session:
                service = CaseService(session, self.reports_client, self.event_publisher)
                return operation(service, identity)
        except CaseFailure as error:
            code, message = _ERRORS[error.code]
            context.abort(code, message)
        except (ReportsClientError, EventPublishError):
            context.abort(grpc.StatusCode.UNAVAILABLE, "Una integración externa no está disponible.")
        except Exception:
            context.abort(grpc.StatusCode.INTERNAL, "No se pudo completar la operación de casos.")

    def CreateCase(self, request, context):
        return self._execute(context, lambda service, subject: case_message(service.create(
            subject["subjectId"], request.offer_text, request.declared_seller,
            request.offer_url if request.HasField("offer_url") else None,
            correlation_id=subject["correlationId"],
        )))

    def GetCase(self, request, context):
        return self._execute(
            context, lambda service, identity: case_message(
                service.get(identity["subjectId"], request.case_id)
            )
        )

    def GetAnalysis(self, request, context):
        def operation(service, subject):
            snapshot = service.analysis(subject["subjectId"], request.case_id)
            if snapshot is None:
                return cases_pb2.AnalysisReply(found=False)
            return cases_pb2.AnalysisReply(found=True, analysis=cases_pb2.Analysis(**snapshot))
        return self._execute(context, operation)
