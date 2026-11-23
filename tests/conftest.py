import os
import sys
from pathlib import Path

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.config import settings
from app.models import Account, Case
from app.models.base import Base


@pytest.fixture(scope="session")
def engine():
    database_url = os.getenv("TEST_DATABASE_URL", settings.database_url)
    options = {}
    if database_url.startswith("sqlite"):
        options = {"connect_args": {"check_same_thread": False}, "poolclass": StaticPool}
    engine = create_engine(database_url, future=True, **options)
    Base.metadata.create_all(bind=engine)
    yield engine


@pytest.fixture()
def session(engine):
    with Session(engine) as session_obj:
        yield session_obj
        session_obj.rollback()
        session_obj.query(Case).delete()
        session_obj.query(Account).delete()
        session_obj.commit()
