#!/usr/bin/env python3
"""Run Alembic after validating and waiting for the configured database."""

import os
import subprocess
import sys
import time

from sqlalchemy import create_engine
from sqlalchemy.engine import make_url
from sqlalchemy.exc import ArgumentError, SQLAlchemyError
from sqlalchemy.pool import NullPool

MAX_WAIT_SECONDS = 30
RETRY_INTERVAL_SECONDS = 1
CONNECT_TIMEOUT_SECONDS = 2
PLACEHOLDERS = ("change_me", "changeme", "placeholder", "replace_me", "your_", "<", ">")


def validate_database_url(value: str | None = None) -> str:
    """Return a usable URL or fail before Alembic can connect."""
    database_url = (value if value is not None else os.getenv("DATABASE_URL", "")).strip()
    if not database_url or any(token in database_url.lower() for token in PLACEHOLDERS):
        raise ValueError("DATABASE_URL is missing, empty, or contains a placeholder.")
    try:
        parsed = make_url(database_url)
    except ArgumentError as error:
        raise ValueError("DATABASE_URL is not a valid SQLAlchemy URL.") from error
    if parsed.drivername.startswith("postgresql"):
        if not all((parsed.username, parsed.password, parsed.host, parsed.database)):
            raise ValueError("DATABASE_URL must include PostgreSQL credentials, host, and database.")
    elif parsed.drivername not in ("sqlite", "sqlite+pysqlite"):
        raise ValueError("DATABASE_URL must use PostgreSQL or SQLite.")
    return database_url


def wait_for_database(database_url: str) -> None:
    """Wait for PostgreSQL, with a bounded connection timeout and retry window."""
    if not database_url.startswith("postgresql"):
        return
    deadline = time.monotonic() + MAX_WAIT_SECONDS
    engine = create_engine(
        database_url,
        connect_args={"connect_timeout": CONNECT_TIMEOUT_SECONDS},
        poolclass=NullPool,
    )
    last_error = None
    try:
        while True:
            try:
                with engine.connect():
                    return
            except SQLAlchemyError as error:
                last_error = error
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    break
                time.sleep(min(RETRY_INTERVAL_SECONDS, remaining))
    finally:
        engine.dispose()
    raise RuntimeError(f"PostgreSQL was not available within {MAX_WAIT_SECONDS} seconds.") from last_error


def main() -> int:
    try:
        database_url = validate_database_url()
        wait_for_database(database_url)
    except (ValueError, RuntimeError) as error:
        print(str(error), file=sys.stderr)
        return 1
    return subprocess.run(["alembic", "upgrade", "head"], check=False).returncode


if __name__ == "__main__":
    raise SystemExit(main())
