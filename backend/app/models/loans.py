"""
Loan domain: Lender, LoanType, LoanPolicy, InterestRate, LoanApplication, Loan, EMI, Transaction.
"""
import enum
import uuid
from datetime import date, datetime

from sqlalchemy import Boolean, Date, DateTime, Enum, ForeignKey, Integer, Numeric, String, Text, JSON as JSONB
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base, TimestampMixin, UUIDPrimaryKeyMixin


class Lender(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "lenders"

    name: Mapped[str] = mapped_column(String(255), nullable=False, unique=True)
    license_number: Mapped[str] = mapped_column(String(128), nullable=False, unique=True)
    contact_email: Mapped[str] = mapped_column(String(255), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    max_exposure_limit: Mapped[float] = mapped_column(Numeric(16, 2), default=0)
    api_webhook_url: Mapped[str | None] = mapped_column(String(500), nullable=True)

    interest_rates: Mapped[list["InterestRate"]] = relationship(back_populates="lender", cascade="all, delete-orphan")
    loans: Mapped[list["Loan"]] = relationship(back_populates="lender")


class LoanTypeCode(str, enum.Enum):
    SALARY_ADVANCE = "SALARY_ADVANCE"
    PERSONAL_LOAN = "PERSONAL_LOAN"
    EMERGENCY_LOAN = "EMERGENCY_LOAN"
    EDUCATION_LOAN = "EDUCATION_LOAN"
    MEDICAL_LOAN = "MEDICAL_LOAN"


class LoanType(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "loan_types"

    code: Mapped[LoanTypeCode] = mapped_column(Enum(LoanTypeCode, name="loan_type_code_enum"), unique=True, nullable=False)
    name: Mapped[str] = mapped_column(String(128), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    min_amount: Mapped[float] = mapped_column(Numeric(12, 2), nullable=False)
    max_amount: Mapped[float] = mapped_column(Numeric(12, 2), nullable=False)
    min_tenure_months: Mapped[int] = mapped_column(Integer, nullable=False)
    max_tenure_months: Mapped[int] = mapped_column(Integer, nullable=False)
    requires_collateral: Mapped[bool] = mapped_column(Boolean, default=False)

    policies: Mapped[list["LoanPolicy"]] = relationship(back_populates="loan_type", cascade="all, delete-orphan")


class LoanPolicy(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """Business rules engine config per loan type - drives eligibility pre-checks."""
    __tablename__ = "loan_policies"

    loan_type_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("loan_types.id", ondelete="CASCADE"), index=True)
    min_tenure_months_employed: Mapped[int] = mapped_column(Integer, default=3)
    min_career_credit_score: Mapped[int] = mapped_column(Integer, default=500)
    max_dti_ratio: Mapped[float] = mapped_column(Numeric(5, 2), default=45.00)
    max_active_loans: Mapped[int] = mapped_column(Integer, default=2)
    max_pct_of_monthly_salary: Mapped[float] = mapped_column(Numeric(5, 2), default=50.00)
    cooling_period_days: Mapped[int] = mapped_column(Integer, default=30)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)

    loan_type: Mapped["LoanType"] = relationship(back_populates="policies")


class InterestRate(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "interest_rates"

    lender_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("lenders.id", ondelete="CASCADE"), index=True)
    loan_type_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("loan_types.id", ondelete="CASCADE"), index=True)
    risk_band: Mapped[str] = mapped_column(String(16), nullable=False)  # e.g. "A", "B", "C", "D"
    annual_rate_pct: Mapped[float] = mapped_column(Numeric(6, 3), nullable=False)
    processing_fee_pct: Mapped[float] = mapped_column(Numeric(5, 2), default=1.00)
    effective_from: Mapped[date] = mapped_column(Date, nullable=False)
    effective_to: Mapped[date | None] = mapped_column(Date, nullable=True)

    lender: Mapped["Lender"] = relationship(back_populates="interest_rates")


class LoanApplicationStatus(str, enum.Enum):
    DRAFT = "DRAFT"
    SUBMITTED = "SUBMITTED"
    PENDING_HR_REVIEW = "PENDING_HR_REVIEW"
    HR_APPROVED = "HR_APPROVED"
    HR_REJECTED = "HR_REJECTED"
    PENDING_LENDER_REVIEW = "PENDING_LENDER_REVIEW"
    FORWARDED_TO_LENDER = "FORWARDED_TO_LENDER"
    UNDER_AI_REVIEW = "UNDER_AI_REVIEW"
    UNDER_MANUAL_REVIEW = "UNDER_MANUAL_REVIEW"
    OFFER_SENT = "OFFER_SENT"
    LENDER_OFFER_CREATED = "LENDER_OFFER_CREATED"
    PENDING_EMPLOYEE_ACCEPTANCE = "PENDING_EMPLOYEE_ACCEPTANCE"
    EMPLOYEE_ACCEPTED = "EMPLOYEE_ACCEPTED"
    OFFER_ACCEPTED = "OFFER_ACCEPTED"
    EMPLOYEE_REJECTED = "EMPLOYEE_REJECTED"
    OFFER_REJECTED = "OFFER_REJECTED"
    OFFER_EXPIRED = "OFFER_EXPIRED"
    
    # ⭐ Mandate-First Protocol Statuses
    MANDATE_PENDING = "MANDATE_PENDING"          # Employee must sign mandate
    MANDATE_SIGNED = "MANDATE_SIGNED"            # Employee signed, awaiting employer verification
    MANDATE_VERIFIED = "MANDATE_VERIFIED"        # Employer verified in payroll -> ready for disbursement
    
    PAYROLL_SETUP_PENDING = "PAYROLL_SETUP_PENDING"
    PAYROLL_ACTIVE = "PAYROLL_ACTIVE"
    PAYROLL_SETUP_FAILED = "PAYROLL_SETUP_FAILED"
    READY_FOR_DISBURSEMENT = "READY_FOR_DISBURSEMENT"
    DISBURSED = "DISBURSED"
    DISBURSEMENT_FAILED = "DISBURSEMENT_FAILED"
    PAYMENT_PENDING = "PAYMENT_PENDING"
    PAYMENT_INTEGRATION_REQUIRED = "PAYMENT_INTEGRATION_REQUIRED"
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"
    ACTIVE = "ACTIVE"
    CLOSED = "CLOSED"
    WITHDRAWN = "WITHDRAWN"
    FLAGGED_FRAUD = "FLAGGED_FRAUD"


class MandateStatus(str, enum.Enum):
    PENDING_EMPLOYEE_SIGNATURE = "PENDING_EMPLOYEE_SIGNATURE"
    SIGNED_BY_EMPLOYEE = "SIGNED_BY_EMPLOYEE"
    VERIFIED_BY_EMPLOYER = "VERIFIED_BY_EMPLOYER"
    REJECTED_BY_EMPLOYER = "REJECTED_BY_EMPLOYER"
    ACTIVE = "ACTIVE"
    REVOKED = "REVOKED"


class PayrollDeductionMandate(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """
    Mandate-First Disbursement Protocol Model.
    Money can ONLY be disbursed after employee signs and employer HR verifies in payroll system.
    """
    __tablename__ = "payroll_deduction_mandates"

    application_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("loan_applications.id", ondelete="CASCADE"), unique=True, index=True
    )
    employee_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("employees.id"), index=True)
    employer_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("employers.id"), index=True)
    lender_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("lenders.id"), index=True)

    mandate_reference_id: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    monthly_emi_amount: Mapped[float] = mapped_column(Numeric(12, 2), nullable=False)
    tenure_months: Mapped[int] = mapped_column(Integer, nullable=False)
    total_deduction_amount: Mapped[float] = mapped_column(Numeric(12, 2), nullable=False)

    status: Mapped[MandateStatus] = mapped_column(
        Enum(MandateStatus, name="mandate_status_enum"), default=MandateStatus.PENDING_EMPLOYEE_SIGNATURE
    )

    # 1. Employee Digital Signature Data
    is_signed_by_employee: Mapped[bool] = mapped_column(Boolean, default=False)
    employee_signature_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    employee_signed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    employee_ip_address: Mapped[str | None] = mapped_column(String(64), nullable=True)
    employee_user_agent: Mapped[str | None] = mapped_column(String(500), nullable=True)
    employee_consent_text: Mapped[str | None] = mapped_column(Text, nullable=True)

    # 2. Employer HR Payroll Verification Data
    is_verified_by_employer: Mapped[bool] = mapped_column(Boolean, default=False)
    employer_verified_by_user_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)
    employer_verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    payroll_system_name: Mapped[str | None] = mapped_column(String(64), nullable=True)  # e.g., "Keka", "ADP", "Zoho Payroll", "Workday"
    payroll_deduction_code: Mapped[str | None] = mapped_column(String(128), nullable=True)  # Internal payroll ledger ID
    deduction_start_month: Mapped[str | None] = mapped_column(String(32), nullable=True)  # e.g., "OCT-2026"
    employer_verification_notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Relationships
    application: Mapped["LoanApplication"] = relationship(back_populates="payroll_mandate")
    employee: Mapped["Employee"] = relationship()
    employer: Mapped["Employer"] = relationship()  # noqa: F821
    lender: Mapped["Lender"] = relationship()


class LenderOfferStatus(str, enum.Enum):
    PENDING_EMPLOYEE_ACCEPTANCE = "PENDING_EMPLOYEE_ACCEPTANCE"
    ACCEPTED = "ACCEPTED"
    REJECTED = "REJECTED"
    EXPIRED = "EXPIRED"
    CANCELLED = "CANCELLED"


class LenderOffer(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "lender_offers"

    application_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("loan_applications.id", ondelete="CASCADE"), index=True)
    lender_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("lenders.id", ondelete="CASCADE"), index=True)
    offered_amount: Mapped[float] = mapped_column(Numeric(12, 2), nullable=False)
    annual_interest_rate_pct: Mapped[float] = mapped_column(Numeric(6, 3), nullable=False)
    tenure_months: Mapped[int] = mapped_column(Integer, nullable=False)
    processing_fee: Mapped[float] = mapped_column(Numeric(12, 2), default=0)
    other_charges: Mapped[float] = mapped_column(Numeric(12, 2), default=0)
    repayment_frequency: Mapped[str] = mapped_column(String(32), default="MONTHLY")
    monthly_emi: Mapped[float] = mapped_column(Numeric(12, 2), nullable=False)
    total_repayment_amount: Mapped[float] = mapped_column(Numeric(12, 2), nullable=False)
    expiry_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    terms_and_conditions: Mapped[str | None] = mapped_column(Text, nullable=True)
    offer_version: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    status: Mapped[LenderOfferStatus] = mapped_column(
        Enum(LenderOfferStatus, name="lender_offer_status_enum"), default=LenderOfferStatus.PENDING_EMPLOYEE_ACCEPTANCE
    )

    application: Mapped["LoanApplication"] = relationship(back_populates="offers")
    lender: Mapped["Lender"] = relationship()
    acceptance: Mapped["OfferAcceptance"] = relationship(back_populates="offer", uselist=False)


class OfferAcceptance(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "offer_acceptances"

    offer_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("lender_offers.id", ondelete="CASCADE"), unique=True)
    application_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("loan_applications.id", ondelete="CASCADE"), index=True)
    employee_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("employees.id"), index=True)
    lender_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("lenders.id"), index=True)
    accepted_amount: Mapped[float] = mapped_column(Numeric(12, 2), nullable=False)
    accepted_interest_rate_pct: Mapped[float] = mapped_column(Numeric(6, 3), nullable=False)
    accepted_tenure_months: Mapped[int] = mapped_column(Integer, nullable=False)
    offer_version: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    terms_snapshot: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    accepted_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    ip_address: Mapped[str | None] = mapped_column(String(64), nullable=True)
    device_info: Mapped[str | None] = mapped_column(String(255), nullable=True)

    offer: Mapped["LenderOffer"] = relationship(back_populates="acceptance")


class PaymentMandateStatus(str, enum.Enum):
    CREATED = "CREATED"
    PENDING_VERIFICATION = "PENDING_VERIFICATION"
    ACTIVE = "ACTIVE"
    PAYMENT_INTEGRATION_REQUIRED = "PAYMENT_INTEGRATION_REQUIRED"
    FAILED = "FAILED"
    CANCELLED = "CANCELLED"


class PaymentMandate(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "payment_mandates"

    application_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("loan_applications.id", ondelete="CASCADE"), index=True)
    loan_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("loans.id"), nullable=True, index=True)
    employee_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("employees.id"), index=True)
    provider: Mapped[str] = mapped_column(String(64), nullable=False)  # e.g., "MANDATE_SERVICE_MOCK", "RAZORPAY_NACH"
    mandate_reference_id: Mapped[str] = mapped_column(String(128), unique=True, nullable=False)
    status: Mapped[PaymentMandateStatus] = mapped_column(
        Enum(PaymentMandateStatus, name="payment_mandate_status_enum"), default=PaymentMandateStatus.PAYMENT_INTEGRATION_REQUIRED
    )
    amount: Mapped[float] = mapped_column(Numeric(12, 2), nullable=False)
    frequency: Mapped[str] = mapped_column(String(32), default="MONTHLY")
    start_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    end_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    meta: Mapped[dict | None] = mapped_column(JSONB, nullable=True)



class LoanApplication(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "loan_applications"

    employee_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("employees.id", ondelete="CASCADE"), index=True)
    loan_type_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("loan_types.id"), index=True)
    requested_amount: Mapped[float] = mapped_column(Numeric(12, 2), nullable=False)
    requested_tenure_months: Mapped[int] = mapped_column(Integer, nullable=False)
    purpose: Mapped[str | None] = mapped_column(String(500), nullable=True)
    status: Mapped[LoanApplicationStatus] = mapped_column(
        Enum(LoanApplicationStatus, name="loan_application_status_enum"), default=LoanApplicationStatus.PENDING_HR_REVIEW
    )
    submitted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    decisioned_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    rejection_reason: Mapped[str | None] = mapped_column(String(500), nullable=True)
    reviewed_by_user_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)
    forwarded_to_lender_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("lenders.id"), nullable=True)

    # HR Review Gate
    hr_decision: Mapped[str | None] = mapped_column(String(32), nullable=True)  # APPROVED | REJECTED
    hr_decision_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    hr_decision_by: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)
    hr_rejection_reason: Mapped[str | None] = mapped_column(String(500), nullable=True)

    # Employee Acceptance Gate
    employee_acceptance_status: Mapped[str | None] = mapped_column(String(32), nullable=True)  # PENDING | ACCEPTED | REJECTED
    employee_accepted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    accepted_offer_version: Mapped[int | None] = mapped_column(Integer, nullable=True)
    accepted_terms_snapshot: Mapped[dict | None] = mapped_column(JSONB, nullable=True)

    # Payroll Setup Gate
    payroll_status: Mapped[str | None] = mapped_column(String(32), nullable=True, default="NOT_STARTED")  # NOT_STARTED | PENDING | ACTIVE | FAILED
    payroll_reference_id: Mapped[str | None] = mapped_column(String(128), nullable=True)
    payroll_setup_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    payroll_error: Mapped[str | None] = mapped_column(String(500), nullable=True)

    # Disbursement Gate
    disbursement_status: Mapped[str | None] = mapped_column(String(32), nullable=True, default="PENDING")  # PENDING | READY | DISBURSED | FAILED
    disbursement_amount: Mapped[float | None] = mapped_column(Numeric(12, 2), nullable=True)
    disbursement_reference_id: Mapped[str | None] = mapped_column(String(128), nullable=True)
    disbursed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    disbursement_error: Mapped[str | None] = mapped_column(String(500), nullable=True)

    employee: Mapped["Employee"] = relationship()  # noqa: F821
    loan_type: Mapped["LoanType"] = relationship()
    ai_prediction: Mapped["AIPrediction"] = relationship(back_populates="loan_application", uselist=False)
    loan: Mapped["Loan"] = relationship(back_populates="application", uselist=False)
    offers: Mapped[list["LenderOffer"]] = relationship(back_populates="application", cascade="all, delete-orphan")
    payroll_mandate: Mapped["PayrollDeductionMandate"] = relationship(back_populates="application", uselist=False, cascade="all, delete-orphan")



class LoanStatus(str, enum.Enum):
    ACTIVE = "ACTIVE"
    CLOSED = "CLOSED"
    DEFAULTED = "DEFAULTED"
    WRITTEN_OFF = "WRITTEN_OFF"
    RESTRUCTURED = "RESTRUCTURED"


class Loan(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "loans"

    application_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("loan_applications.id", ondelete="CASCADE"), unique=True)
    employee_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("employees.id"), index=True)
    lender_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("lenders.id"), index=True)
    principal_amount: Mapped[float] = mapped_column(Numeric(12, 2), nullable=False)
    interest_rate_pct: Mapped[float] = mapped_column(Numeric(6, 3), nullable=False)
    tenure_months: Mapped[int] = mapped_column(Integer, nullable=False)
    processing_fee: Mapped[float] = mapped_column(Numeric(12, 2), default=0)
    disbursed_amount: Mapped[float] = mapped_column(Numeric(12, 2), nullable=False)
    disbursed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    status: Mapped[LoanStatus] = mapped_column(Enum(LoanStatus, name="loan_status_enum"), default=LoanStatus.ACTIVE)
    outstanding_principal: Mapped[float] = mapped_column(Numeric(12, 2), nullable=False)
    closed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    application: Mapped["LoanApplication"] = relationship(back_populates="loan")
    lender: Mapped["Lender"] = relationship(back_populates="loans")
    emis: Mapped[list["EMI"]] = relationship(back_populates="loan", cascade="all, delete-orphan", order_by="EMI.installment_number")


class EMIStatus(str, enum.Enum):
    UPCOMING = "UPCOMING"
    DUE = "DUE"
    PAID = "PAID"
    OVERDUE = "OVERDUE"
    PARTIALLY_PAID = "PARTIALLY_PAID"
    WAIVED = "WAIVED"


class EMI(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "emis"

    loan_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("loans.id", ondelete="CASCADE"), index=True)
    installment_number: Mapped[int] = mapped_column(Integer, nullable=False)
    due_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    principal_component: Mapped[float] = mapped_column(Numeric(12, 2), nullable=False)
    interest_component: Mapped[float] = mapped_column(Numeric(12, 2), nullable=False)
    emi_amount: Mapped[float] = mapped_column(Numeric(12, 2), nullable=False)
    amount_paid: Mapped[float] = mapped_column(Numeric(12, 2), default=0)
    status: Mapped[EMIStatus] = mapped_column(Enum(EMIStatus, name="emi_status_enum"), default=EMIStatus.UPCOMING)
    paid_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    late_fee: Mapped[float] = mapped_column(Numeric(12, 2), default=0)

    loan: Mapped["Loan"] = relationship(back_populates="emis")


class TransactionType(str, enum.Enum):
    DISBURSEMENT = "DISBURSEMENT"
    EMI_PAYMENT = "EMI_PAYMENT"
    LATE_FEE = "LATE_FEE"
    REFUND = "REFUND"
    PROCESSING_FEE = "PROCESSING_FEE"
    PAYROLL_DEDUCTION = "PAYROLL_DEDUCTION"


class TransactionStatus(str, enum.Enum):
    PENDING = "PENDING"
    SUCCESS = "SUCCESS"
    FAILED = "FAILED"
    REVERSED = "REVERSED"


class Transaction(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "transactions"

    employee_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("employees.id"), index=True)
    loan_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("loans.id"), nullable=True, index=True)
    emi_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("emis.id"), nullable=True)
    transaction_type: Mapped[TransactionType] = mapped_column(Enum(TransactionType, name="transaction_type_enum"), nullable=False)
    amount: Mapped[float] = mapped_column(Numeric(12, 2), nullable=False)
    status: Mapped[TransactionStatus] = mapped_column(Enum(TransactionStatus, name="transaction_status_enum"), default=TransactionStatus.PENDING)
    reference_id: Mapped[str] = mapped_column(String(128), unique=True, nullable=False)
    payment_gateway_ref: Mapped[str | None] = mapped_column(String(128), nullable=True)
    meta: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
