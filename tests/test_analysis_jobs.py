import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.analysis.job_store import InvalidJobTransitionError, JobNotFoundError, JobStore
from app.models import Account, AnalysisJobStatus, AnalysisReport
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
        yield session, accounts
    engine.dispose()


def test_duplicate_idempotency_key_returns_same_job_without_reprocessing(database):
    session, accounts = database
    store = JobStore(session)
    first = store.create_job(accounts[0].id, "request-1", {"text": "first"})
    repeated = store.create_job(accounts[0].id, "request-1", {"text": "different"})
    assert repeated.id == first.id
    assert repeated.request_payload == {"text": "first"}
    assert session.query(type(first)).count() == 1


def test_owner_checks_and_state_transitions_persist_report_once(database):
    session, accounts = database
    store = JobStore(session)
    job = store.create_job(accounts[0].id, "request-2")
    with pytest.raises(JobNotFoundError):
        store.get_job(accounts[1].id, job.id)
    with pytest.raises(JobNotFoundError):
        store.create_job(accounts[1].id, "request-2")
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


def test_jobs_can_fail_and_cannot_complete_before_running(database):
    session, accounts = database
    store = JobStore(session)
    job = store.create_job(accounts[0].id, "request-3")
    with pytest.raises(InvalidJobTransitionError):
        store.complete_job(accounts[0].id, job.id, {}, [])
    assert store.fail_job(accounts[0].id, job.id).status == AnalysisJobStatus.FAILED
