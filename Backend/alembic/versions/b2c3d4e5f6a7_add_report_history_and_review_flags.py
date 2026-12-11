"""add_report_history_and_review_flags

Revision ID: b2c3d4e5f6a7
Revises: a1b2c3d4e5f6
Create Date: 2026-11-07 13:00:00.000000

"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'b2c3d4e5f6a7'
down_revision: Union[str, None] = 'a1b2c3d4e5f6'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 1. Add review flags to report_observations
    with op.batch_alter_table('report_observations') as batch_op:
        batch_op.add_column(sa.Column('needs_review', sa.Boolean(), server_default='0', nullable=False))
        batch_op.add_column(sa.Column('is_corrected', sa.Boolean(), server_default='0', nullable=False))

    # 2. Create report_history table
    op.create_table(
        'report_history',
        sa.Column('id', sa.String(length=36), nullable=False),
        sa.Column('report_id', sa.String(length=36), nullable=False),
        sa.Column('user_id', sa.String(length=36), nullable=False),
        sa.Column('action', sa.String(length=64), nullable=False),
        sa.Column('details', sa.JSON(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('(CURRENT_TIMESTAMP)'), nullable=False),
        sa.ForeignKeyConstraint(['report_id'], ['reports.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_report_history_report_id'), 'report_history', ['report_id'], unique=False)
    op.create_index(op.f('ix_report_history_user_id'), 'report_history', ['user_id'], unique=False)


def downgrade() -> None:
    op.drop_index(op.f('ix_report_history_user_id'), table_name='report_history')
    op.drop_index(op.f('ix_report_history_report_id'), table_name='report_history')
    op.drop_table('report_history')

    with op.batch_alter_table('report_observations') as batch_op:
        batch_op.drop_column('is_corrected')
        batch_op.drop_column('needs_review')

