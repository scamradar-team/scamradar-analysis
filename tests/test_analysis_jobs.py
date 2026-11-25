import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.analysis.job_store import (
    IdempotencyConflictError, InvalidJobTransitionError, JobNotFoundError,
    JobPermissionError, JobStore,
)
from app.models import Account, AnalysisJobStatus, AnalysisReport, Case
from app.models.base import Base


@pytest.fixture
def database():
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)
    with Session(engine, expire_on_commit=False) as session:
        accounts = [
            Account(email=f"{name}@example.test", full_name=name, hashed_password="test-hash")
            for name in ("owner", "other")
        ]
        session.add_all(accounts)
        session.commit()
        cases = [
            Case(
                account_id=account.id, title="Test case", summary="Test summary",
                offer_text="Test offer", declared_seller="Seller", status="COMPLETED",
            )
            for account in accounts
        ]
        session.add_all(cases)
        session.commit()
        yield session, accounts, cases
    engine.dispose()


def test_idempotency_is_scoped_to_account_and_rejects_changed_payload(database):
    session, accounts, cases = database
    store = JobStore(session)
    first = store.create_job(accounts[0].id, "request-1", {"text": "first"}, cases[0].id)
    repeated = store.create_job(accounts[0].id, "request-1", {"text": "first"}, cases[0].id)
    independent = store.create_job(accounts[1].id, "request-1", {"text": "different"}, cases[1].id)
    assert repeated.id == first.id
    assert independent.id != first.id
    assert repeated.request_payload == {"text": "first"}
    assert session.query(type(first)).count() == 2
    with pytest.raises(IdempotencyConflictError):
        store.create_job(accounts[0].id, "request-1", {"text": "different"}, cases[0].id)


def test_owner_checks_and_state_transitions_persist_report_once(database):
    session, accounts, cases = database
    store = JobStore(session)
    job = store.create_job(accounts[0].id, "request-2", case_id=cases[0].id)
    with pytest.raises(JobPermissionError):
        store.get_job(accounts[1].id, job.id)
    assert store.create_job(accounts[1].id, "request-2", case_id=cases[1].id).account_id == accounts[1].id
    assert store.mark_running(accounts[0].id, job.id).status == AnalysisJobStatus.RUNNING
    with pytest.raises(InvalidJobTransitionError):
        store.mark_running(accounts[0].id, job.id)
    report = store.complete_job(accounts[0].id, job.id, {"score": 17}, ["evidence://one"])
    duplicate = store.complete_job(accounts[0].id, job.id, {"score": 99}, [])
    assert duplicate.id == report.id
    assert report.status == AnalysisJobStatus.COMPLETED
    assert report.evidence_references == ["evidence://one"]
    assert session.query(AnalysisReport).count() == 1
    assert store.get_job(accounts[0].id, job.id).status == AnalysisJobStatus.COMPLETED
    with pytest.raises(InvalidJobTransitionError):
        store.fail_job(accounts[0].id, job.id)
    persisted = store.get_job(accounts[0].id, job.id)
    assert persisted.status == AnalysisJobStatus.COMPLETED
    assert persisted.report.result == {"score": 17}
    assert persisted.report.evidence_references == ["evidence://one"]


def test_jobs_can_fail_and_cannot_complete_before_running(database):
    session, accounts, cases = database
    store = JobStore(session)
    job = store.create_job(accounts[0].id, "request-3", case_id=cases[0].id)
    with pytest.raises(InvalidJobTransitionError):
        store.complete_job(accounts[0].id, job.id, {}, [])
    store.mark_running(accounts[0].id, job.id)
    failed = store.fail_job(accounts[0].id, job.id, "PROVIDER_UNAVAILABLE")
    assert failed.status == AnalysisJobStatus.FAILED
    assert failed.failure_code == "PROVIDER_UNAVAILABLE"
    store.retry_job(accounts[0].id, job.id, "retry-3")
    restarted = store.mark_running(accounts[0].id, job.id)
    assert restarted.status == AnalysisJobStatus.RUNNING
    assert restarted.attempt_count == 2 and restarted.failure_code is None
