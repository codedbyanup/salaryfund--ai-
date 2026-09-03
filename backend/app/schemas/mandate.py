import uuid
from datetime import datetime
from decimal import Decimal
from pydantic import BaseModel, ConfigDict, Field

from app.models.loans import MandateStatus


class MandateSignRequest(BaseModel):
    signature_name: str = Field(..., min_length=2, max_length=255, description="Full Legal Name for digital signature")
    consent_acknowledged: bool = Field(..., description="Must be true to authorize employer salary deductions")
    aadhaar_last_4: str | None = Field(None, min_length=4, max_length=4)


class MandateVerifyRequest(BaseModel):
    payroll_system_name: str = Field(..., min_length=2, max_length=64, description="E.g., Keka, ADP, Zoho, Workday, Excel")
    payroll_deduction_code: str = Field(..., min_length=2, max_length=128, description="Payroll internal deduction item code")
    deduction_start_month: str = Field(..., description="E.g., 2026-10 or Oct 2026")
    verification_notes: str | None = Field(None, max_length=500)


class MandateRejectRequest(BaseModel):
    rejection_reason: str = Field(..., min_length=3, max_length=500)


class MandateDetailsResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    application_id: uuid.UUID
    employee_id: uuid.UUID
    employer_id: uuid.UUID
    lender_id: uuid.UUID
    mandate_reference_id: str
    monthly_emi_amount: Decimal
    tenure_months: int
    total_deduction_amount: Decimal
    status: MandateStatus

    # Employee Digital Signature Data
    is_signed_by_employee: bool
    employee_signature_name: str | None = None
    employee_signed_at: datetime | None = None
    employee_consent_text: str | None = None

    # Employer HR Payroll Verification Data
    is_verified_by_employer: bool
    employer_verified_at: datetime | None = None
    payroll_system_name: str | None = None
    payroll_deduction_code: str | None = None
    deduction_start_month: str | None = None
    employer_verification_notes: str | None = None

    # Computed flags
    ready_for_disbursement: bool = False
    employee_name: str | None = None
    employer_name: str | None = None
    lender_name: str | None = None


class PendingEmployerMandateResponse(BaseModel):
    id: uuid.UUID
    application_id: uuid.UUID
    mandate_reference_id: str
    employee_id: uuid.UUID
    employee_name: str
    employee_code: str | None = None
    monthly_emi_amount: Decimal
    tenure_months: int
    total_deduction_amount: Decimal
    employee_signed_at: datetime | None = None
    status: MandateStatus
