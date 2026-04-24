"""add basic run mode

Revision ID: 002
Revises: 001
Create Date: 2026-04-24 00:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = '002'
down_revision: Union[str, None] = '001'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column('evaluation_runs', sa.Column('mode', sa.String(20), nullable=False, server_default='scored'))
    op.alter_column('evaluation_runs', 'config_id', existing_type=postgresql.UUID(as_uuid=True), nullable=True)
    op.alter_column('evaluation_runs', 'judge_model_id', existing_type=postgresql.UUID(as_uuid=True), nullable=True)


def downgrade() -> None:
    op.alter_column('evaluation_runs', 'judge_model_id', existing_type=postgresql.UUID(as_uuid=True), nullable=False)
    op.alter_column('evaluation_runs', 'config_id', existing_type=postgresql.UUID(as_uuid=True), nullable=False)
    op.drop_column('evaluation_runs', 'mode')
