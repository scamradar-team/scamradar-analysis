"""add user account role

Revision ID: a813f4021c5e
Revises: dcd0ef340141
"""
from alembic import op

revision = "a813f4021c5e"
down_revision = "dcd0ef340141"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("ALTER TYPE account_role ADD VALUE IF NOT EXISTS 'USER'")


def downgrade() -> None:
    op.execute("UPDATE accounts SET role = 'ANALYST' WHERE role = 'USER'")
    op.execute("ALTER TABLE accounts ALTER COLUMN role TYPE VARCHAR(20) USING role::text")
    op.execute("DROP TYPE account_role")
    op.execute("CREATE TYPE account_role AS ENUM ('ADMIN', 'ANALYST', 'REVIEWER')")
    op.execute(
        "ALTER TABLE accounts ALTER COLUMN role TYPE account_role "
        "USING role::account_role"
    )
