"""add safe delete behavior for user dependencies

Revision ID: b7e0a9c1d2f3
Revises: aa4165a0e9ec
Create Date: 2026-12-11 12:00:00.000000

"""

from typing import Sequence, Union

from alembic import op

revision: str = "b7e0a9c1d2f3"
down_revision: Union[str, Sequence[str], None] = "aa4165a0e9ec"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.drop_constraint("user_roles_user_id_fkey", "user_roles", type_="foreignkey")
    op.create_foreign_key(
        "user_roles_user_id_fkey",
        "user_roles",
        "users",
        ["user_id"],
        ["id"],
        ondelete="CASCADE",
    )

    op.drop_constraint("cases_id_user_fkey", "cases", type_="foreignkey")
    op.create_foreign_key(
        "cases_id_user_fkey",
        "cases",
        "users",
        ["id_user"],
        ["id"],
        ondelete="SET NULL",
    )


def downgrade() -> None:
    op.drop_constraint("cases_id_user_fkey", "cases", type_="foreignkey")
    op.create_foreign_key("cases_id_user_fkey", "cases", "users", ["id_user"], ["id"])

    op.drop_constraint("user_roles_user_id_fkey", "user_roles", type_="foreignkey")
    op.create_foreign_key(
        "user_roles_user_id_fkey",
        "user_roles",
        "users",
        ["user_id"],
        ["id"],
    )
