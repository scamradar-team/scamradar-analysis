"""Programar reintentos del outbox."""
from alembic import op
import sqlalchemy as sa

revision = "3c6f91a2d8e4"
down_revision = "91be30ac5f27"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("outbox_events", sa.Column("next_retry_at", sa.DateTime(timezone=True)))
    op.create_index("ix_outbox_events_next_retry_at", "outbox_events", ["next_retry_at"])


def downgrade() -> None:
    op.drop_index("ix_outbox_events_next_retry_at", table_name="outbox_events")
    op.drop_column("outbox_events", "next_retry_at")
