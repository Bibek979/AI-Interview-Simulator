"""create interview attempts table

Revision ID: 6d83b68f70b0
Revises: be18aa0d4630
Create Date: 2026-04-17 00:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '6d83b68f70b0'
down_revision: Union[str, Sequence[str], None] = 'be18aa0d4630'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        'interview_attempts',
        sa.Column('id', sa.String(), nullable=False),
        sa.Column('user_email', sa.String(), nullable=False),
        sa.Column('topics', sa.JSON(), nullable=False),
        sa.Column('question', sa.Text(), nullable=False),
        sa.Column('score', sa.Integer(), nullable=True),
        sa.Column('result_summary', sa.Text(), nullable=True),
        sa.Column('audio_base64', sa.Text(), nullable=True),
        sa.Column('started_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('completed_at', sa.DateTime(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index(op.f('ix_interview_attempts_user_email'), 'interview_attempts', ['user_email'], unique=False)


def downgrade() -> None:
    op.drop_index(op.f('ix_interview_attempts_user_email'), table_name='interview_attempts')
    op.drop_table('interview_attempts')