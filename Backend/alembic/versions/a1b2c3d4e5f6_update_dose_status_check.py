"""update_dose_status_check

Revision ID: a1b2c3d4e5f6
Revises: 881c7fb23085
Create Date: 2026-11-07 12:45:00.000000

"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'a1b2c3d4e5f6'
down_revision: Union[str, None] = '881c7fb23085'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Update check constraint on doses to include 'skipped' status
    bind = op.get_bind()
    if bind.engine.name == "postgresql":
        op.drop_constraint('chk_dose_status', 'doses', type_='check')
        op.create_check_constraint(
            'chk_dose_status',
            'doses',
            "status IN ('taken', 'missed', 'skipped', 'pending')"
        )
    else:
        # SQLite batch table recreation
        with op.batch_alter_table('doses', recreate='always') as batch_op:
            batch_op.create_check_constraint(
                'chk_dose_status',
                "status IN ('taken', 'missed', 'skipped', 'pending')"
            )


def downgrade() -> None:
    bind = op.get_bind()
    if bind.engine.name == "postgresql":
        op.drop_constraint('chk_dose_status', 'doses', type_='check')
        op.create_check_constraint(
            'chk_dose_status',
            'doses',
            "status IN ('taken', 'missed', 'pending')"
        )
    else:
        with op.batch_alter_table('doses', recreate='always') as batch_op:
            batch_op.create_check_constraint(
                'chk_dose_status',
                "status IN ('taken', 'missed', 'pending')"
            )

