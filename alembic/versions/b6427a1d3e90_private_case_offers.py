"""Oferta y resultado inicial persistido de casos privados."""
from alembic import op
import sqlalchemy as sa

revision = "b6427a1d3e90"
down_revision = "a813f4021c5e"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("cases", sa.Column("offer_text", sa.Text(), nullable=True))
    op.execute("UPDATE cases SET offer_text = summary")
    op.alter_column("cases", "offer_text", nullable=False, server_default="")
    op.add_column("cases", sa.Column("offer_url", sa.String(2048), nullable=True))
    op.add_column("cases", sa.Column("declared_seller", sa.String(200), nullable=False, server_default=""))
    op.add_column("cases", sa.Column("domain", sa.String(253), nullable=True))
    op.add_column("cases", sa.Column("status", sa.String(16), nullable=False, server_default="PENDING"))
    op.create_check_constraint("case_status_constraint", "cases", "status IN ('PENDING','ANALYZING','COMPLETED','FAILED')")
    op.create_index("ix_cases_account_id", "cases", ["account_id"])
    op.create_table(
        "case_analyses",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("case_id", sa.String(36), sa.ForeignKey("cases.id", ondelete="CASCADE"), nullable=False, unique=True),
        sa.Column("snapshot", sa.JSON(), nullable=False),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=False),
    )


def downgrade() -> None:
    op.drop_table("case_analyses")
    op.drop_index("ix_cases_account_id", table_name="cases")
    op.drop_constraint("case_status_constraint", "cases", type_="check")
    for column in ["status", "domain", "declared_seller", "offer_url", "offer_text"]:
        op.drop_column("cases", column)
