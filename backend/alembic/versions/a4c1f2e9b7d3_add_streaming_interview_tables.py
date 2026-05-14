"""add streaming interview tables

Revision ID: a4c1f2e9b7d3
Revises: 9f4f6dd6c2f1
Create Date: 2026-04-18 10:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'a4c1f2e9b7d3'
down_revision: Union[str, Sequence[str], None] = '9f4f6dd6c2f1'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column('interview_attempts', sa.Column('topic', sa.String(), nullable=True))
    op.add_column('interview_attempts', sa.Column('created_at', sa.DateTime(timezone=True), nullable=True))

    op.execute("UPDATE interview_attempts SET topic = COALESCE(topics->>0, 'General') WHERE topic IS NULL")
    op.execute("UPDATE interview_attempts SET created_at = started_at WHERE created_at IS NULL")

    op.alter_column('interview_attempts', 'topic', nullable=False)
    op.alter_column('interview_attempts', 'created_at', nullable=False)

    op.create_table(
        'interview_questions',
        sa.Column('id', sa.String(), nullable=False),
        sa.Column('attempt_id', sa.String(), nullable=False),
        sa.Column('question_text', sa.Text(), nullable=False),
        sa.Column('question_index', sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(['attempt_id'], ['interview_attempts.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('attempt_id', 'question_index', name='uq_interview_questions_attempt_index'),
    )
    op.create_index(op.f('ix_interview_questions_attempt_id'), 'interview_questions', ['attempt_id'], unique=False)

    op.create_table(
        'interview_answers',
        sa.Column('id', sa.String(), nullable=False),
        sa.Column('attempt_id', sa.String(), nullable=False),
        sa.Column('question_index', sa.Integer(), nullable=False),
        sa.Column('transcript', sa.Text(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(['attempt_id'], ['interview_attempts.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('attempt_id', 'question_index', name='uq_interview_answers_attempt_index'),
    )
    op.create_index(op.f('ix_interview_answers_attempt_id'), 'interview_answers', ['attempt_id'], unique=False)

    op.create_table(
        'interview_results',
        sa.Column('id', sa.String(), nullable=False),
        sa.Column('attempt_id', sa.String(), nullable=False),
        sa.Column('score', sa.Integer(), nullable=False),
        sa.Column('feedback', sa.Text(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(['attempt_id'], ['interview_attempts.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('attempt_id', name='uq_interview_results_attempt'),
    )
    op.create_index(op.f('ix_interview_results_attempt_id'), 'interview_results', ['attempt_id'], unique=False)


def downgrade() -> None:
    op.drop_index(op.f('ix_interview_results_attempt_id'), table_name='interview_results')
    op.drop_table('interview_results')

    op.drop_index(op.f('ix_interview_answers_attempt_id'), table_name='interview_answers')
    op.drop_table('interview_answers')

    op.drop_index(op.f('ix_interview_questions_attempt_id'), table_name='interview_questions')
    op.drop_table('interview_questions')

    op.drop_column('interview_attempts', 'created_at')
    op.drop_column('interview_attempts', 'topic')
