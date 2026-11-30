"""Pruebas del cursor firmado de historial privado."""
from datetime import datetime, timedelta, timezone
from secrets import token_urlsafe
from uuid import uuid4

import pytest

from app.cases.cursor import decode_cursor, encode_cursor
from app.cases.errors import CaseFailure


@pytest.fixture
def cursor_credentials():
    return token_urlsafe(32), token_urlsafe(32)


def test_naive_datetime_is_encoded_as_utc_without_losing_precision(cursor_credentials):
    subject, secret = cursor_credentials
    case_id = str(uuid4())
    expected = datetime(2026, 11, 29, 23, 54, 30, 123456, tzinfo=timezone.utc)
    naive = expected.replace(tzinfo=None)

    decoded, decoded_id = decode_cursor(
        encode_cursor(naive, case_id, subject, secret), subject, secret
    )

    assert decoded.tzinfo is not None
    assert decoded.utcoffset() == timedelta(0)
    assert decoded == expected
    assert decoded.microsecond == expected.microsecond
    assert decoded_id == case_id


def test_aware_datetime_with_offset_preserves_instant_and_id(cursor_credentials):
    subject, secret = cursor_credentials
    case_id = str(uuid4())
    expected = datetime(
        2026, 11, 30, 10, 24, 30, 654321,
        tzinfo=timezone(timedelta(hours=10, minutes=30)),
    )

    decoded, decoded_id = decode_cursor(
        encode_cursor(expected, case_id, subject, secret), subject, secret
    )

    assert decoded.astimezone(timezone.utc) == expected.astimezone(timezone.utc)
    assert decoded.microsecond == expected.microsecond
    assert decoded_id == case_id


@pytest.mark.parametrize("wrong_subject,wrong_secret", [
    (True, False),
    (False, True),
])
def test_cursor_rejects_changed_subject_or_secret(
    cursor_credentials, wrong_subject, wrong_secret
):
    subject, secret = cursor_credentials
    cursor = encode_cursor(datetime.now(timezone.utc), str(uuid4()), subject, secret)
    rejected_subject = token_urlsafe(32) if wrong_subject else subject
    rejected_secret = token_urlsafe(32) if wrong_secret else secret

    with pytest.raises(CaseFailure) as error:
        decode_cursor(cursor, rejected_subject, rejected_secret)

    assert error.value.code == "BAD_USER_INPUT"


@pytest.mark.parametrize("malformed", ["", "sin-separador", "a.b.c", "%%% .%%%"])
def test_cursor_rejects_malformed_values(cursor_credentials, malformed):
    subject, secret = cursor_credentials

    with pytest.raises(CaseFailure) as error:
        decode_cursor(malformed, subject, secret)

    assert error.value.code == "BAD_USER_INPUT"
