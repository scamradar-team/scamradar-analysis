import pytest
from sqlalchemy.exc import IntegrityError

from app.models import Account, Case


def test_account_creation_hashes_password_and_verifies_it(session):
    account = Account(email="alice@example.com", full_name="Alice Analyst")
    account.set_password("StrongPass123!")
    session.add(account)
    session.commit()

    stored = session.query(Account).filter_by(email="alice@example.com").one()
    assert stored.hashed_password != "StrongPass123!"
    assert stored.verify_password("StrongPass123!") is True
    assert stored.verify_password("wrong-password") is False


def test_case_creation_stays_private_and_belongs_to_account(session):
    account = Account(email="analyst@example.com", full_name="Analyst User")
    account.set_password("AnotherPass456!")
    session.add(account)
    session.commit()

    case = Case(title="Phishing investigation", summary="Private research case", account_id=account.id)
    session.add(case)
    session.commit()

    saved = session.query(Case).filter_by(account_id=account.id).one()
    assert saved.is_private is True
    assert saved.account_id == account.id
    assert saved.account.email == "analyst@example.com"


def test_case_rejects_non_private_record(session):
    account = Account(email="reviewer@example.com", full_name="Reviewer User")
    account.set_password("ReviewerPass789!")
    session.add(account)
    session.commit()

    with pytest.raises(IntegrityError):
        session.add(Case(title="Public case", summary="This should fail", is_private=False, account_id=account.id))
        session.commit()
    session.rollback()
