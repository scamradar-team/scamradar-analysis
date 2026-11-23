import os
import subprocess
import sys
from uuid import uuid4

import pytest
from sqlalchemy import create_engine, text


def test_migration_preserves_legacy_case_and_supports_downgrade(engine):
    schema = f"migration_{uuid4().hex}"
    url = os.environ["TEST_DATABASE_URL"]
    if url.startswith("sqlite"):
        pytest.skip("La prueba de migración de esquema usa operaciones PostgreSQL.")
    with engine.begin() as connection:
        connection.execute(text(f'CREATE SCHEMA "{schema}"'))
    isolated = create_engine(url, connect_args={"options": f"-csearch_path={schema}"})
    env = dict(os.environ, DATABASE_URL=url, PGOPTIONS=f"-csearch_path={schema}")

    def migrate(*arguments):
        result = subprocess.run([sys.executable, "-m", "alembic", *arguments], env=env, capture_output=True)
        assert result.returncode == 0, "La migración no completó correctamente."

    try:
        migrate("upgrade", "a813f4021c5e")
        owner_id, case_id = str(uuid4()), str(uuid4())
        with isolated.begin() as connection:
            connection.execute(text("INSERT INTO accounts (id,email,full_name,role,hashed_password) "
                                    "VALUES (:id,'anterior@example.test','Anterior','USER','hash-ficticio')"), {"id": owner_id})
            connection.execute(text("INSERT INTO cases (id,title,summary,is_private,account_id) "
                                    "VALUES (:id,'Título anterior','Texto original',true,:owner)"),
                               {"id": case_id, "owner": owner_id})
        migrate("upgrade", "head")
        with isolated.connect() as connection:
            row = connection.execute(text("SELECT title,summary,offer_text,declared_seller,status "
                                          "FROM cases WHERE id=:id"), {"id": case_id}).one()
            assert tuple(row) == ("Título anterior", "Texto original", "Texto original", "", "PENDING")
            assert connection.execute(text("SELECT count(*) FROM case_analyses")).scalar() == 0
        migrate("downgrade", "a813f4021c5e")
        with isolated.connect() as connection:
            assert connection.execute(text("SELECT summary FROM cases WHERE id=:id"), {"id": case_id}).scalar() == "Texto original"
        migrate("upgrade", "head")
    finally:
        isolated.dispose()
        with engine.begin() as connection:
            connection.execute(text(f'DROP SCHEMA "{schema}" CASCADE'))
