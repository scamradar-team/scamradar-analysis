"""Codificación autenticada de cursores de historial de casos."""
import base64
import hashlib
import hmac
import json
from datetime import datetime, timezone
from uuid import UUID

from app.cases.errors import CaseFailure

MAX_CURSOR_LENGTH = 512


def encode_cursor(created_at: datetime, case_id: str, subject_id: str, secret: str) -> str:
    if not secret:
        raise RuntimeError("La credencial interna es necesaria para firmar cursores.")
    if created_at.tzinfo is None:
        created_at = created_at.replace(tzinfo=timezone.utc)
    payload = {
        "v": 1,
        "s": hashlib.sha256(subject_id.encode()).hexdigest(),
        "t": created_at.isoformat(),
        "i": case_id,
    }
    raw = json.dumps(payload, separators=(",", ":"), sort_keys=True).encode()
    signature = hmac.new(secret.encode(), b"cases:v1:" + raw, hashlib.sha256).digest()
    return _b64(raw) + "." + _b64(signature)


def decode_cursor(cursor: str, subject_id: str, secret: str) -> tuple[datetime, str]:
    try:
        if not cursor or len(cursor) > MAX_CURSOR_LENGTH or not secret:
            raise ValueError()
        payload_part, signature_part = cursor.split(".")
        raw, signature = _unb64(payload_part), _unb64(signature_part)
        if _b64(raw) != payload_part or _b64(signature) != signature_part:
            raise ValueError()
        expected = hmac.new(secret.encode(), b"cases:v1:" + raw, hashlib.sha256).digest()
        if not hmac.compare_digest(signature, expected):
            raise ValueError()
        payload = json.loads(raw)
        subject_hash = hashlib.sha256(subject_id.encode()).hexdigest()
        if set(payload) != {"v", "s", "t", "i"} or payload["v"] != 1:
            raise ValueError()
        if not hmac.compare_digest(payload["s"], subject_hash):
            raise ValueError()
        created_at = datetime.fromisoformat(payload["t"])
        if created_at.tzinfo is None:
            raise ValueError()
        case_id = str(UUID(payload["i"]))
        return created_at, case_id
    except (ValueError, TypeError, AttributeError, KeyError, json.JSONDecodeError):
        raise CaseFailure("BAD_USER_INPUT") from None


def _b64(value: bytes) -> str:
    return base64.urlsafe_b64encode(value).decode().rstrip("=")


def _unb64(value: str) -> bytes:
    return base64.urlsafe_b64decode(value + "=" * (-len(value) % 4))
