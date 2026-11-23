import json
from uuid import UUID

import grpc


def read_case_context(context) -> dict:
    values = [value for key, value in context.invocation_metadata() if key == "x-scamradar-identity"]
    try:
        if len(values) != 1 or not isinstance(values[0], str) or len(values[0]) > 1024:
            raise ValueError()
        identity = json.loads(values[0])
        if not isinstance(identity, dict) or set(identity) != {"subjectId", "role", "correlationId", "authVersion"}:
            raise ValueError()
        if type(identity["authVersion"]) is not int or identity["authVersion"] != 1:
            raise ValueError()
        if identity["role"] not in {"USER", "ADMIN"}:
            raise ValueError()
        UUID(identity["subjectId"])
        UUID(identity["correlationId"])
        return identity
    except (ValueError, TypeError, AttributeError):
        context.abort(grpc.StatusCode.UNAUTHENTICATED, "La identidad interna no es válida.")


def read_case_identity(context) -> str:
    return read_case_context(context)["subjectId"]
