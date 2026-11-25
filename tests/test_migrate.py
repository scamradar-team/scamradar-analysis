import pytest

from scripts import migrate


def test_migration_rejects_missing_database_url(monkeypatch):
    monkeypatch.delenv("DATABASE_URL", raising=False)

    assert migrate.main() == 1


@pytest.mark.parametrize(
    "database_url",
    ["", "postgresql://user:change_me@db/analysis", "not-a-database-url"],
)
def test_migration_rejects_invalid_database_url(monkeypatch, database_url):
    monkeypatch.setenv("DATABASE_URL", database_url)

    assert migrate.main() == 1


def test_migration_runs_alembic_for_valid_database_url(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", "sqlite:///:memory:")
    calls = []
    monkeypatch.setattr(migrate, "wait_for_database", lambda url: calls.append(("wait", url)))
    monkeypatch.setattr(
        migrate.subprocess,
        "run",
        lambda command, check: calls.append((command, check)) or type("Result", (), {"returncode": 0})(),
    )

    assert migrate.main() == 0
    assert calls == [
        ("wait", "sqlite:///:memory:"),
        (["alembic", "upgrade", "head"], False),
    ]
