"""add revoked tokens table

Revision ID: 014e7ce10f3f
Revises: 40b101424fb7
Create Date: 2026-11-29 19:08:04.261035

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '014e7ce10f3f'
down_revision: Union[str, Sequence[str], None] = '40b101424fb7'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        'revoked_tokens',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('token', sa.String(), nullable=False),
        sa.Column(
            'revoked_at',
            sa.DateTime(timezone=True),
            server_default=sa.text('(CURRENT_TIMESTAMP)'),
            nullable=False
        ),
        sa.PrimaryKeyConstraint('id')
    )

    op.create_index(
        op.f('ix_revoked_tokens_id'),
        'revoked_tokens',
        ['id'],
        unique=False
    )

    op.create_index(
        op.f('ix_revoked_tokens_token'),
        'revoked_tokens',
        ['token'],
        unique=True
    )


def downgrade() -> None:
    op.drop_index(
        op.f('ix_revoked_tokens_token'),
        table_name='revoked_tokens'
    )

    op.drop_index(
        op.f('ix_revoked_tokens_id'),
        table_name='revoked_tokens'
    )

    op.drop_table('revoked_tokens')
