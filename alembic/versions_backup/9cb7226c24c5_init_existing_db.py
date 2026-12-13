"""init_existing_db

Revision ID: 9cb7226c24c5
Revises:
Create Date: 2026-05-18 14:21:05.191368

"""

from collections.abc import Sequence

# revision identifiers, used by Alembic.
revision: str = "9cb7226c24c5"
down_revision: str | Sequence[str] | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Upgrade schema."""


def downgrade() -> None:
    """Downgrade schema."""
