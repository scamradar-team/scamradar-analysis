"""Persistir eventos y ampliar el ciclo de vida de investigaciones."""
from alembic import op
import sqlalchemy as sa

revision = "91be30ac5f27"
down_revision = "f02a8b7c61de"
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table("analysis_jobs") as batch:
        batch.add_column(sa.Column("case_id", sa.String(36), nullable=True))
        batch.create_foreign_key(
            "fk_analysis_jobs_case_id_cases", "cases", ["case_id"], ["id"], ondelete="CASCADE"
        )
        batch.create_index("ix_analysis_jobs_case_id", ["case_id"])
        batch.add_column(sa.Column("attempt_count", sa.Integer(), nullable=False, server_default="0"))
        batch.add_column(sa.Column("max_attempts", sa.Integer(), nullable=False, server_default="3"))
        batch.add_column(sa.Column("failure_code", sa.String(64), nullable=True))
    op.create_table(
        "outbox_events",
        sa.Column("event_id", sa.String(36), primary_key=True),
        sa.Column("event_type", sa.String(100), nullable=False),
        sa.Column("schema_version", sa.Integer(), nullable=False),
        sa.Column("occurred_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("correlation_id", sa.String(36), nullable=False),
        sa.Column("payload", sa.JSON(), nullable=False),
        sa.Column("status", sa.String(16), nullable=False, server_default="PENDING"),
        sa.Column("retry_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("max_retries", sa.Integer(), nullable=False, server_default="5"),
        sa.Column("last_error", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("published_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint(
            "status IN ('PENDING','PUBLISHED','FAILED')",
            name="outbox_event_status_constraint",
        ),
    )
    op.create_index("ix_outbox_events_status", "outbox_events", ["status"])


def downgrade() -> None:
    op.drop_index("ix_outbox_events_status", table_name="outbox_events")
    op.drop_table("outbox_events")
    with op.batch_alter_table("analysis_jobs") as batch:
        batch.drop_column("failure_code")
        batch.drop_column("max_attempts")
        batch.drop_column("attempt_count")
        batch.drop_index("ix_analysis_jobs_case_id")
        batch.drop_constraint("fk_analysis_jobs_case_id_cases", type_="foreignkey")
        batch.drop_column("case_id")
