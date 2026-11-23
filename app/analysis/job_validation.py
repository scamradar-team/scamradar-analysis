import hashlib
import json


def request_hash(payload: dict, case_id: str) -> str:
    if not isinstance(payload, dict):
        raise ValueError("Job request payload must be an object.")
    try:
        canonical = json.dumps(
            {"caseId": case_id, "payload": payload}, sort_keys=True,
            separators=(",", ":"), ensure_ascii=False, allow_nan=False,
        )
    except (TypeError, ValueError) as error:
        raise ValueError("Job request payload must contain JSON values.") from error
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()
