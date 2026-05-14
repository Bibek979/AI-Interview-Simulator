"""add transcript text to interview attempts

Revision ID: 9f4f6dd6c2f1
Revises: 6d83b68f70b0
Create Date: 2026-04-17 01:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '9f4f6dd6c2f1'
down_revision: Union[str, Sequence[str], None] = '6d83b68f70b0'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column('interview_attempts', sa.Column('transcript_text', sa.Text(), nullable=True))


def downgrade() -> None:
    op.drop_column('interview_attempts', 'transcript_text')