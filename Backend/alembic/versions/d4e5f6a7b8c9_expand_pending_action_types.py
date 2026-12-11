"""expand_pending_action_types

Revision ID: d4e5f6a7b8c9
Revises: c3d4e5f6a7b8
Create Date: 2026-11-09 23:00:00.000000

"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'd4e5f6a7b8c9'
down_revision: Union[str, None] = 'c3d4e5f6a7b8'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # In SQLite, table check constraints cannot be altered with DROP CONSTRAINT directly
    # In PostgreSQL, we can replace the constraint
    bind = op.get_bind()
    if bind.dialect.name == "postgresql":
        op.drop_constraint("chk_action_type", "pending_actions", type_="check")
        op.create_check_constraint(
            "chk_action_type",
            "pending_actions",
            "action_type IN ('symptom', 'appointment', 'medication', 'check_in', 'reminder', 'emergency_contact', 'dose')",
        )


def downgrade() -> None:
    bind = op.get_bind()
    if bind.dialect.name == "postgresql":
        op.drop_constraint("chk_action_type", "pending_actions", type_="check")
        op.create_check_constraint(
            "chk_action_type",
            "pending_actions",
            "action_type IN ('symptom', 'appointment', 'medication', 'check_in', 'reminder')",
        )

