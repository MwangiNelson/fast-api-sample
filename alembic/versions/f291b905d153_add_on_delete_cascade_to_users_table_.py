"""Add ON DELETE CASCADE to users table for corporate_id and others

Revision ID: f291b905d153
Revises: 9f991ec7da0f
Create Date: 2024-10-07 13:44:17.148375

"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import mysql
from sqlalchemy.sql import text

# revision identifiers, used by Alembic.
revision: str = 'f291b905d153'
down_revision: Union[str, None] = '9f991ec7da0f'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


# Migration code
def upgrade():
    # Check if the foreign key constraint exists before trying to drop it
    conn = op.get_bind()
    result = conn.execute(text("SHOW KEYS FROM users WHERE Key_name = 'users_corporate_fk'"))
    if result.fetchone():
        op.drop_constraint('users_corporate_fk', 'users', type_='foreignkey')

    # Add your new foreign key constraint with ON DELETE CASCADE
    op.create_foreign_key('users_corporate_fk', 'users', 'corporates', ['corporate_id'], ['id'], ondelete='CASCADE')

    # Repeat the process for other tables as needed

    #for kyc_documents
    result = conn.execute(text("SHOW KEYS FROM kyc_documents WHERE Key_name = 'kyc_documents_corporate_fk'"))
    if result.fetchone():
        op.drop_constraint('kyc_documents_corporate_fk', 'kyc_documents', type_='foreignkey')

    op.create_foreign_key('kyc_documents_corporate_fk', 'kyc_documents', 'corporates', ['corporate_id'], ['id'], ondelete='CASCADE')

    #for subscriptions
    result = conn.execute(text("SHOW KEYS FROM subscriptions WHERE Key_name = 'subscriptions_corporate_fk'"))
    if result.fetchone():
        op.drop_constraint('subscriptions_corporate_fk', 'subscriptions', type_='foreignkey')

    op.create_foreign_key('subscriptions_corporate_fk', 'subscriptions', 'corporates', ['corporate_id'], ['id'], ondelete='CASCADE')

    #for wallets

    result = conn.execute(text("SHOW KEYS FROM wallets WHERE Key_name = 'wallets_corporate_fk'"))
    if result.fetchone():
        op.drop_constraint('wallets_corporate_fk', 'wallets', type_='foreignkey')

    op.create_foreign_key('wallets_corporate_fk', 'wallets', 'corporates', ['corporate_id'], ['id'], ondelete='CASCADE')

    #for payment_methods

    result = conn.execute(text("SHOW KEYS FROM payment_methods WHERE Key_name = 'payment_methods_corporate_fk'"))
    if result.fetchone():
        op.drop_constraint('payment_methods_corporate_fk', 'payment_methods', type_='foreignkey')

    op.create_foreign_key('payment_methods_corporate_fk', 'payment_methods', 'corporates', ['corporate_id'], ['id'], ondelete='CASCADE')

    #for billing_details

    result = conn.execute(text("SHOW KEYS FROM billing_details WHERE Key_name = 'billing_details_corporate_fk'"))
    if result.fetchone():
        op.drop_constraint('billing_details_corporate_fk', 'billing_details', type_='foreignkey')

    op.create_foreign_key('billing_details_corporate_fk', 'billing_details', 'corporates', ['corporate_id'], ['id'], ondelete='CASCADE')

def downgrade() -> None:
    # Here we drop the foreign key constraints we added in the upgrade function
    op.drop_constraint('users_corporate_fk', 'users', type_='foreignkey')
    op.drop_constraint('kyc_documents_corporate_fk', 'kyc_documents', type_='foreignkey')
    op.drop_constraint('subscriptions_corporate_fk', 'subscriptions', type_='foreignkey')
    op.drop_constraint('wallets_corporate_fk', 'wallets', type_='foreignkey')
    op.drop_constraint('payment_methods_corporate_fk', 'payment_methods', type_='foreignkey')
    op.drop_constraint('billing_details_corporate_fk', 'billing_details', type_='foreignkey')