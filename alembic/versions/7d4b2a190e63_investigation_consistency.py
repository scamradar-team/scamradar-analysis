"""Unicidad de investigaciones activas e idempotencia de reintentos."""
from alembic import op
import sqlalchemy as sa

revision = "7d4b2a190e63"
down_revision = "3c6f91a2d8e4"
branch_labels = None
depends_on = None


def upgrade():
    duplicates = op.get_bind().execute(sa.text(
        "SELECT case_id FROM analysis_jobs WHERE case_id IS NOT NULL "
        "AND status IN ('PENDING', 'RUNNING') GROUP BY case_id HAVING COUNT(*) > 1"
    )).first()
    if duplicates:
        raise RuntimeError("Resolver las investigaciones activas duplicadas antes de migrar.")
    predicate = sa.text("status IN ('PENDING', 'RUNNING')")
    op.create_index("uq_analysis_job_active_case", "analysis_jobs", ["case_id"], unique=True,
                    postgresql_where=predicate, sqlite_where=predicate)
    op.create_table(
        "investigation_retries",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("account_id", sa.String(36), sa.ForeignKey("accounts.id", ondelete="CASCADE"), nullable=False),
        sa.Column("job_id", sa.String(36), sa.ForeignKey("analysis_jobs.id", ondelete="CASCADE"), nullable=False),
        sa.Column("idempotency_key", sa.String(255), nullable=False),
        sa.UniqueConstraint("account_id", "idempotency_key", name="uq_investigation_retry_account_key"),
    )


def downgrade():
    op.drop_table("investigation_retries")
    op.drop_index("uq_analysis_job_active_case", table_name="analysis_jobs")
