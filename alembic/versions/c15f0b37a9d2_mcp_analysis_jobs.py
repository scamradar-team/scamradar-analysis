"""Persistencia idempotente de trabajos e informes MCP."""
from alembic import op
import sqlalchemy as sa

revision = "c15f0b37a9d2"
down_revision = "b6427a1d3e90"
branch_labels = None
depends_on = None

_STATUSES = ("PENDING", "RUNNING", "COMPLETED", "FAILED")


def _status_enum(name):
    return sa.Enum(*_STATUSES, name=name, native_enum=False, create_constraint=True)


def upgrade() -> None:
    op.create_table(
        "analysis_jobs",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("account_id", sa.String(36), sa.ForeignKey("accounts.id", ondelete="CASCADE"), nullable=False),
        sa.Column("idempotency_key", sa.String(255), nullable=False, unique=True),
        sa.Column("status", _status_enum("analysis_job_status"), nullable=False),
        sa.Column("request_payload", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("ix_analysis_jobs_account_id", "analysis_jobs", ["account_id"])
    op.create_table(
        "analysis_reports",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("job_id", sa.String(36), sa.ForeignKey("analysis_jobs.id", ondelete="CASCADE"), nullable=False, unique=True),
        sa.Column("idempotency_key", sa.String(255), nullable=False, unique=True),
        sa.Column("status", _status_enum("analysis_report_status"), nullable=False),
        sa.Column("result", sa.JSON(), nullable=False),
        sa.Column("evidence_references", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )


def downgrade() -> None:
    op.drop_table("analysis_reports")
    op.drop_index("ix_analysis_jobs_account_id", table_name="analysis_jobs")
    op.drop_table("analysis_jobs")
