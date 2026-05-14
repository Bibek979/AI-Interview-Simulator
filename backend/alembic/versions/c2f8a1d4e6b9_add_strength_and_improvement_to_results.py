"""add strength and improvement to interview results

Revision ID: c2f8a1d4e6b9
Revises: a4c1f2e9b7d3
Create Date: 2026-04-18 12:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'c2f8a1d4e6b9'
down_revision: Union[str, Sequence[str], None] = 'a4c1f2e9b7d3'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column('interview_results', sa.Column('strength', sa.Text(), nullable=True))
    op.add_column('interview_results', sa.Column('improvement', sa.Text(), nullable=True))

    op.execute("UPDATE interview_results SET strength = 'Strong communication of core concepts.' WHERE strength IS NULL")
    op.execute("UPDATE interview_results SET improvement = 'Provide more concrete examples and trade-offs.' WHERE improvement IS NULL")

    op.alter_column('interview_results', 'strength', nullable=False)
    op.alter_column('interview_results', 'improvement', nullable=False)


def downgrade() -> None:
    op.drop_column('interview_results', 'improvement')
    op.drop_column('interview_results', 'strength')
