"""Store review creation time as a timezone-aware timestamp."""

from alembic import op
import sqlalchemy as sa


revision = "b2d41d1f0001"
down_revision = "a4a185ad9f81"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("SET LOCAL TIME ZONE 'UTC'")
    op.alter_column("reviews", "created_at", server_default=None)
    op.alter_column(
        "reviews",
        "created_at",
        existing_type=sa.String(),
        type_=sa.DateTime(timezone=True),
        existing_nullable=False,
        postgresql_using="created_at::timestamptz",
    )
    op.alter_column("reviews", "created_at", server_default=sa.text("CURRENT_TIMESTAMP"))


def downgrade() -> None:
    op.execute("SET LOCAL TIME ZONE 'UTC'")
    op.alter_column("reviews", "created_at", server_default=None)
    op.alter_column(
        "reviews",
        "created_at",
        existing_type=sa.DateTime(timezone=True),
        type_=sa.String(),
        existing_nullable=False,
        postgresql_using="created_at::text",
    )
    op.alter_column("reviews", "created_at", server_default=sa.text("CURRENT_TIMESTAMP"))
