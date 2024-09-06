"""Add back is_corporate column to subscription_types

Revision ID: 9f991ec7da0f
Revises: 2b045b5abc5b
Create Date: 2024-09-06 14:31:49.020357

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '9f991ec7da0f'
down_revision: Union[str, None] = '2b045b5abc5b'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Add the is_corporate column back to the subscription_types table
    op.add_column('subscription_types', sa.Column('is_corporate', sa.Boolean(), nullable=True))


def downgrade() -> None:
    # Remove the is_corporate column from the subscription_types table
    op.drop_column('subscription_types', 'is_corporate')
