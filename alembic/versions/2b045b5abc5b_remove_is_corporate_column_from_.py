"""Remove is_corporate column from subscription_types

Revision ID: 2b045b5abc5b
Revises: 
Create Date: 2024-09-05 16:06:43.422059

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = '2b045b5abc5b'
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Drop the is_corporate column from the subscription_types table
    op.drop_column('subscription_types', 'is_corporate')


def downgrade() -> None:
    # Add the is_corporate column back to the subscription_types table
    op.add_column('subscription_types', sa.Column('is_corporate', sa.Boolean(), nullable=True))
