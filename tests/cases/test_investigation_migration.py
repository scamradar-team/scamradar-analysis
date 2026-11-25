import os
import subprocess
import sys
from uuid import uuid4

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session

from app.models import Account, AnalysisJob, Case


def test_existing_duplicate_jobs_are_preserved_and_require_resolution(engine):
    url = os.environ["TEST_DATABASE_URL"]
    if engine.dialect.name != "postgresql":
        pytest.skip("La migración transaccional requiere PostgreSQL.")
    schema = f"jobs_migration_{uuid4().hex}"
    with engine.begin() as connection:
        connection.execute(text(f'CREATE SCHEMA "{schema}"'))
    isolated = create_engine(url, connect_args={"options": f"-csearch_path={schema}"})
    env = dict(os.environ, DATABASE_URL=url, PGOPTIONS=f"-csearch_path={schema}")

    def migrate(target):
        return subprocess.run([sys.executable, "-m", "alembic", "upgrade", target],
                              env=env, capture_output=True).returncode

    try:
        assert migrate("3c6f91a2d8e4") == 0
        with Session(isolated) as session:
            owner = Account(email="migracion@example.test", full_name="Prueba", hashed_password="fixture")
            session.add(owner)
            session.flush()
            case = Case(account_id=owner.id, title="Prueba", summary="Prueba", is_private=True,
                        offer_text="Oferta", declared_seller="Vendedor", status="COMPLETED")
            session.add(case)
            session.flush()
            jobs = [AnalysisJob(account_id=owner.id, case_id=case.id, idempotency_key=key,
                                request_hash="a" * 64, request_payload={}) for key in ("one", "two")]
            session.add_all(jobs)
            session.commit()
        assert migrate("head") != 0
        with isolated.begin() as connection:
            assert connection.execute(text("SELECT count(*) FROM analysis_jobs")).scalar() == 2
            assert connection.execute(text("SELECT version_num FROM alembic_version")).scalar() == "3c6f91a2d8e4"
            connection.execute(text("UPDATE analysis_jobs SET status='FAILED' WHERE idempotency_key='two'"))
        assert migrate("head") == 0
        with isolated.connect() as connection:
            assert connection.execute(text("SELECT count(*) FROM analysis_jobs")).scalar() == 2
            assert connection.execute(text("SELECT count(*) FROM investigation_retries")).scalar() == 0
    finally:
        isolated.dispose()
        with engine.begin() as connection:
            connection.execute(text(f'DROP SCHEMA "{schema}" CASCADE'))
