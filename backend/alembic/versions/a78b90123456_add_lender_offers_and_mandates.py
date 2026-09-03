"""Add lender_offers, offer_acceptances, payment_mandates, and audit_logs tables

Revision ID: a78b90123456
Revises: 704b507ce854
Create Date: 2026-08-25 16:53:00.000000

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = 'a78b90123456'
down_revision = '704b507ce854'
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        'lender_offers',
        sa.Column('id', sa.CHAR(36), primary_key=True),
        sa.Column('application_id', sa.CHAR(36), sa.ForeignKey('loan_applications.id', ondelete='CASCADE'), nullable=False),
        sa.Column('lender_id', sa.CHAR(36), sa.ForeignKey('lenders.id', ondelete='CASCADE'), nullable=False),
        sa.Column('offered_amount', sa.Numeric(12, 2), nullable=False),
        sa.Column('annual_interest_rate_pct', sa.Numeric(6, 3), nullable=False),
        sa.Column('tenure_months', sa.Integer(), nullable=False),
        sa.Column('processing_fee', sa.Numeric(12, 2), server_default='0'),
        sa.Column('other_charges', sa.Numeric(12, 2), server_default='0'),
        sa.Column('repayment_frequency', sa.String(32), server_default='MONTHLY'),
        sa.Column('monthly_emi', sa.Numeric(12, 2), nullable=False),
        sa.Column('total_repayment_amount', sa.Numeric(12, 2), nullable=False),
        sa.Column('expiry_date', sa.Date(), nullable=True),
        sa.Column('terms_and_conditions', sa.Text(), nullable=True),
        sa.Column('status', sa.String(64), server_default='PENDING_EMPLOYEE_ACCEPTANCE'),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('CURRENT_TIMESTAMP')),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('CURRENT_TIMESTAMP')),
    )

    op.create_table(
        'offer_acceptances',
        sa.Column('id', sa.CHAR(36), primary_key=True),
        sa.Column('offer_id', sa.CHAR(36), sa.ForeignKey('lender_offers.id', ondelete='CASCADE'), nullable=False, unique=True),
        sa.Column('application_id', sa.CHAR(36), sa.ForeignKey('loan_applications.id', ondelete='CASCADE'), nullable=False),
        sa.Column('employee_id', sa.CHAR(36), sa.ForeignKey('employees.id'), nullable=False),
        sa.Column('lender_id', sa.CHAR(36), sa.ForeignKey('lenders.id'), nullable=False),
        sa.Column('accepted_amount', sa.Numeric(12, 2), nullable=False),
        sa.Column('accepted_interest_rate_pct', sa.Numeric(6, 3), nullable=False),
        sa.Column('accepted_tenure_months', sa.Integer(), nullable=False),
        sa.Column('accepted_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('ip_address', sa.String(64), nullable=True),
        sa.Column('device_info', sa.String(255), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('CURRENT_TIMESTAMP')),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('CURRENT_TIMESTAMP')),
    )

    op.create_table(
        'payment_mandates',
        sa.Column('id', sa.CHAR(36), primary_key=True),
        sa.Column('application_id', sa.CHAR(36), sa.ForeignKey('loan_applications.id', ondelete='CASCADE'), nullable=False),
        sa.Column('loan_id', sa.CHAR(36), sa.ForeignKey('loans.id'), nullable=True),
        sa.Column('employee_id', sa.CHAR(36), sa.ForeignKey('employees.id'), nullable=False),
        sa.Column('provider', sa.String(64), nullable=False),
        sa.Column('mandate_reference_id', sa.String(128), nullable=False, unique=True),
        sa.Column('status', sa.String(64), server_default='PAYMENT_INTEGRATION_REQUIRED'),
        sa.Column('amount', sa.Numeric(12, 2), nullable=False),
        sa.Column('frequency', sa.String(32), server_default='MONTHLY'),
        sa.Column('start_date', sa.Date(), nullable=True),
        sa.Column('end_date', sa.Date(), nullable=True),
        sa.Column('meta', sa.JSON(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('CURRENT_TIMESTAMP')),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('CURRENT_TIMESTAMP')),
    )

    op.create_table(
        'audit_logs',
        sa.Column('id', sa.CHAR(36), primary_key=True),
        sa.Column('user_id', sa.CHAR(36), sa.ForeignKey('users.id'), nullable=True),
        sa.Column('role', sa.String(64), nullable=True),
        sa.Column('action', sa.String(128), nullable=False),
        sa.Column('entity_name', sa.String(64), nullable=False),
        sa.Column('entity_id', sa.String(128), nullable=True),
        sa.Column('meta', sa.JSON(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('CURRENT_TIMESTAMP')),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('CURRENT_TIMESTAMP')),
    )


def downgrade():
    op.drop_table('audit_logs')
    op.drop_table('payment_mandates')
    op.drop_table('offer_acceptances')
    op.drop_table('lender_offers')
