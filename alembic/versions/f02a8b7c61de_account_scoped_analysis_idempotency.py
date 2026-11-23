"""Scope analysis idempotency to accounts and persist request hashes."""
import hashlib
import json

from alembic import op
import sqlalchemy as sa

revision = "f02a8b7c61de"
down_revision = "c15f0b37a9d2"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("analysis_jobs", sa.Column("request_hash", sa.String(64), nullable=True))
    connection = op.get_bind()
    rows = connection.execute(sa.text("SELECT id, request_payload FROM analysis_jobs"))
    for row in rows:
        payload = row.request_payload or {}
        canonical = json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
        digest = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
        connection.execute(
            sa.text("UPDATE analysis_jobs SET request_hash=:digest WHERE id=:job_id"),
            {"digest": digest, "job_id": row.id},
        )
    op.alter_column("analysis_jobs", "request_hash", nullable=False)
    op.drop_constraint("analysis_jobs_idempotency_key_key", "analysis_jobs", type_="unique")
    op.create_unique_constraint(
        "uq_analysis_job_account_idempotency", "analysis_jobs", ["account_id", "idempotency_key"]
    )
    op.drop_constraint("analysis_reports_idempotency_key_key", "analysis_reports", type_="unique")


def downgrade() -> None:
    op.create_unique_constraint(
        "analysis_reports_idempotency_key_key", "analysis_reports", ["idempotency_key"]
    )
    op.drop_constraint("uq_analysis_job_account_idempotency", "analysis_jobs", type_="unique")
    op.create_unique_constraint(
        "analysis_jobs_idempotency_key_key", "analysis_jobs", ["idempotency_key"]
    )
    op.drop_column("analysis_jobs", "request_hash")
