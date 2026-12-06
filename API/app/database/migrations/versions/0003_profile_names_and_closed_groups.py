from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0003"
down_revision: str | None = "0002"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    with op.batch_alter_table("users") as batch:
        batch.alter_column("name", new_column_name="first_name", existing_type=sa.String(length=80), existing_nullable=False)
        batch.add_column(sa.Column("last_name", sa.String(length=80), nullable=True))

    with op.batch_alter_table("groups") as batch:
        batch.add_column(sa.Column("closed_at", sa.DateTime(timezone=True), nullable=True))
        batch.drop_constraint(op.f("ck_groups_status"), type_="check")
        batch.create_check_constraint(op.f("ck_groups_status"), "status IN ('open', 'drawn', 'revealed', 'closed')")


def downgrade() -> None:
    op.execute("UPDATE groups SET status = 'revealed' WHERE status = 'closed'")
    with op.batch_alter_table("groups") as batch:
        batch.drop_constraint(op.f("ck_groups_status"), type_="check")
        batch.create_check_constraint(op.f("ck_groups_status"), "status IN ('open', 'drawn', 'revealed')")
        batch.drop_column("closed_at")

    op.execute("UPDATE users SET first_name = first_name || ' ' || last_name WHERE last_name IS NOT NULL")
    with op.batch_alter_table("users") as batch:
        batch.drop_column("last_name")
        batch.alter_column("first_name", new_column_name="name", existing_type=sa.String(length=80), existing_nullable=False)
