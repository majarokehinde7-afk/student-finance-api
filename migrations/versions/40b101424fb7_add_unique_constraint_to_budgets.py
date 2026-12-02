"""add unique constraint to budgets

Revision ID: 40b101424fb7
Revises:
Create Date: 2026-11-28 21:53:43.600946
"""

from typing import Sequence, Union

from alembic import op


revision: str = '40b101424fb7'
down_revision: Union[str, Sequence[str], None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    with op.batch_alter_table("budgets") as batch_op:
        batch_op.create_unique_constraint(
            "uq_budget_user_category",
            ["user_id", "category"]
        )


def downgrade() -> None:
    with op.batch_alter_table("budgets") as batch_op:
        batch_op.drop_constraint(
            "uq_budget_user_category",
            type_="unique"
        )