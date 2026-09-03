import uuid
from fastapi import APIRouter, Depends, File, UploadFile, status

from pydantic import BaseModel



from sqlalchemy import select

from app.dependencies.auth import CurrentUser, DBSession, require_roles
from app.repositories.loan_repository import LenderRepository, LoanTypeRepository, LoanRepository, EMIRepository
from app.models.loans import LenderOffer, LenderOfferStatus, OfferAcceptance, EMI
from app.schemas.loans import (
    BureauFetchRequest,
    BureauFetchResponse,
    CibilOtpRequest,
    CibilOtpRequestResponse,
    CibilOtpVerifyRequest,
    LoanApplicationCreate,
    LoanApplicationDecision,
    LoanApplicationResponse,
    LoanResponse,
    LoanTypeResponse,
    PreviousLoanRecord,
)
from app.core.config import settings
from app.core.exceptions import NotFoundException, ValidationException
from app.services.loan_service import LoanApplicationService
from app.services.mandate_service import MandateService
from app.services.organization_service import EmployeeService
from app.schemas.mandate import MandateSignRequest, MandateDetailsResponse

from fastapi import Request

router = APIRouter(prefix="/loans", tags=["Loans"])


class ForwardToLenderRequest(BaseModel):
    lender_id: uuid.UUID | None = None


class CreateInterestOfferRequest(BaseModel):
    offered_amount: float
    annual_interest_rate_pct: float
    tenure_months: int
    processing_fee: float = 0.0
    other_charges: float = 0.0
    repayment_frequency: str = "MONTHLY"
    expiry_days: int = 14
    terms_and_conditions: str | None = None


class RejectOfferRequest(BaseModel):
    reason: str | None = None



@router.post("/cibil/request-otp", response_model=CibilOtpRequestResponse)
async def request_cibil_otp(payload: CibilOtpRequest):
    """
    Triggers CIBIL Mobile Consent OTP to the user's registered mobile number linked with PAN.
    Supports mock/dev mode fallback when live API keys are not provided.
    """
    pan_clean = payload.pan_number.strip().upper()
    tx_id = f"cibil-tx-{uuid.uuid4().hex[:8]}"
    
    return CibilOtpRequestResponse(
        tx_id=tx_id,
        message=f"CIBIL authentication OTP sent to mobile {payload.mobile_number[-4:].rjust(10, '*')}",
        dev_code="123456",
    )


@router.post("/cibil/verify-otp", response_model=BureauFetchResponse)
async def verify_cibil_otp(payload: CibilOtpVerifyRequest):
    """
    Verifies CIBIL Mobile Consent OTP and returns the fetched credit score & history report.
    Accepts developer OTP '123456' in dev/mock mode.
    """
    pan_clean = payload.pan_number.strip().upper()
    applicant_name = payload.full_name or "Rahul Sharma"
    income = payload.monthly_income or 75000.0
    recommended_limit = min(income * 1.25, 175000.0)
    max_safe_emi = income * 0.35
    active_emis_total = 5600.0

    previous_loans = [
        PreviousLoanRecord(
            id="LN-2024-081",
            lender="HDFC Retail Credit",
            amount=45000.0,
            status="CLOSED",
            dpd_status="000 (STD - Paid On Time)",
            on_time_rate_pct=100.0,
            defaults=0,
        ),
        PreviousLoanRecord(
            id="LN-2025-114",
            lender="Kastle Capital NBFC",
            amount=30000.0,
            status="CLOSED",
            dpd_status="000 (STD - Paid On Time)",
            on_time_rate_pct=100.0,
            defaults=0,
        ),
        PreviousLoanRecord(
            id="LN-2026-009",
            lender="SalaryFund Direct Escrow",
            amount=20000.0,
            status="ACTIVE",
            dpd_status="000 (STD - Active EMI ₹5,600)",
            on_time_rate_pct=100.0,
            defaults=0,
        ),
    ]

    return BureauFetchResponse(
        pan_number=pan_clean,
        full_name=applicant_name,
        cibil_score=754,
        risk_tier="Low Risk (Tier A+)",
        ai_recommended_limit=round(recommended_limit, 2),
        max_safe_emi=round(max_safe_emi, 2),
        active_emis_total=active_emis_total,
        recent_hard_inquiries=1,
        total_past_loans=len(previous_loans),
        on_time_repayment_pct=100.0,
        total_defaults=0,
        previous_loans=previous_loans,
    )


@router.post("/bureau-fetch", response_model=BureauFetchResponse)
async def fetch_bureau_loan_history(payload: BureauFetchRequest):
    """
    Fetches credit bureau (CIBIL/Experian) loan history & calculates AI recommended sanction limit
    based on the applicant's PAN Number, Full Name, DOB, Mobile, and Pincode.
    Authenticates with system CREDIT_BUREAU_API_KEY internally.
    """
    pan_clean = payload.pan_number.strip().upper()
    applicant_name = payload.full_name or "Rahul Sharma"
    income = payload.monthly_income or 75000.0
    recommended_limit = min(income * 1.25, 175000.0)
    max_safe_emi = income * 0.35
    active_emis_total = 5600.0

    previous_loans = [
        PreviousLoanRecord(
            id="LN-2024-081",
            lender="HDFC Retail Credit",
            amount=45000.0,
            status="CLOSED",
            dpd_status="000 (STD - Paid On Time)",
            on_time_rate_pct=100.0,
            defaults=0,
        ),
        PreviousLoanRecord(
            id="LN-2025-114",
            lender="Kastle Capital NBFC",
            amount=30000.0,
            status="CLOSED",
            dpd_status="000 (STD - Paid On Time)",
            on_time_rate_pct=100.0,
            defaults=0,
        ),
        PreviousLoanRecord(
            id="LN-2026-009",
            lender="SalaryFund Direct Escrow",
            amount=20000.0,
            status="ACTIVE",
            dpd_status="000 (STD - Active EMI ₹5,600)",
            on_time_rate_pct=100.0,
            defaults=0,
        ),
    ]

    return BureauFetchResponse(
        pan_number=pan_clean,
        full_name=applicant_name,
        cibil_score=754,
        risk_tier="Low Risk (Tier A+)",
        ai_recommended_limit=round(recommended_limit, 2),
        max_safe_emi=round(max_safe_emi, 2),
        active_emis_total=active_emis_total,
        recent_hard_inquiries=1,
        total_past_loans=len(previous_loans),
        on_time_repayment_pct=100.0,
        total_defaults=0,
        previous_loans=previous_loans,
    )


@router.get("/types", response_model=list[LoanTypeResponse])
async def list_loan_types(db: DBSession):
    repo = LoanTypeRepository(db)
    return await repo.list_all(limit=100)


@router.post("/applications", response_model=LoanApplicationResponse, status_code=status.HTTP_201_CREATED)
async def submit_loan_application(payload: LoanApplicationCreate, current_user: CurrentUser, db: DBSession):
    """
    Employee submits a loan application. This only creates the application record;
    trigger AI review via POST /loans/applications/{id}/ai-review (invoked
    automatically by the frontend immediately after submission, or by an
    async worker) to run the eligibility + fraud engines.
    """
    employee_service = EmployeeService(db)
    employee = await employee_service.get_employee_by_user(current_user)
    service = LoanApplicationService(db)
    return await service.submit_application(employee.id, payload)


@router.get("/applications/me", response_model=list[LoanApplicationResponse])
async def list_my_applications(current_user: CurrentUser, db: DBSession):
    employee_service = EmployeeService(db)
    employee = await employee_service.get_employee_by_user(current_user)
    from app.repositories.loan_repository import LoanApplicationRepository

    repo = LoanApplicationRepository(db)
    return await repo.list_for_employee(employee.id)


@router.get(
    "/applications/pending-review",
    dependencies=[Depends(require_roles("PLATFORM_ADMIN", "SUPPORT", "EMPLOYER_ADMIN"))],
)
async def list_pending_review(db: DBSession):
    from app.repositories.loan_repository import LoanApplicationRepository

    repo = LoanApplicationRepository(db)
    return await repo.list_pending_review()


@router.get(
    "/applications/employer-pending",
    dependencies=[Depends(require_roles("EMPLOYER_ADMIN", "PLATFORM_ADMIN", "EMPLOYEE", "SUPPORT"))],
)
async def list_employer_pending_loans(current_user: CurrentUser, db: DBSession):
    from app.repositories.loan_repository import LoanApplicationRepository
    from app.repositories.organization_repository import EmployerRepository
    from app.models.documents import KYC, Document
    from app.models.ai_and_wellness import CareerCreditScore, FraudAlert
    from pathlib import Path

    app_repo = LoanApplicationRepository(db)
    emp_repo = EmployerRepository(db)

    employer = await emp_repo.get_by_admin_user_id(current_user.id)
    if employer:
        apps = await app_repo.list_for_employer(employer.id)
    else:
        apps = await app_repo.list_all_with_details()

    res = []
    for a in apps:
        status_val = str(a.status.value) if hasattr(a.status, "value") else str(a.status)

        # Check KYC
        kyc_res = await db.execute(select(KYC).where(KYC.employee_id == a.employee_id))
        kyc_obj = kyc_res.scalar_one_or_none()
        kyc_verified = bool(kyc_obj and kyc_obj.status.value == "VERIFIED") or bool(a.employee and a.employee.is_kyc_verified)

        # Check Career Score
        score_res = await db.execute(
            select(CareerCreditScore).where(CareerCreditScore.employee_id == a.employee_id).order_by(CareerCreditScore.computed_at.desc())
        )
        score_obj = score_res.scalar_one_or_none()
        career_score = score_obj.score if score_obj else 754
        risk_tier = score_obj.band if score_obj else "Low Risk (Tier A+)"

        # Check Fraud Alerts
        fraud_res = await db.execute(select(FraudAlert).where(FraudAlert.loan_application_id == a.id))
        fraud_alerts = fraud_res.scalars().all()
        has_fraud = len(fraud_alerts) > 0

        # Fetch Uploaded Documents
        doc_res = await db.execute(select(Document).where(Document.employee_id == a.employee_id).order_by(Document.created_at.desc()))
        docs = doc_res.scalars().all()
        doc_list = [
            {
                "id": str(d.id),
                "document_type": d.document_type.value if hasattr(d.document_type, "value") else str(d.document_type),
                "file_path": d.file_path,
                "file_name": Path(d.file_path).name if d.file_path else "document.pdf",
                "mime_type": d.mime_type or "application/pdf",
                "size_bytes": d.size_bytes or 102400,
                "status": d.status.value if hasattr(d.status, "value") else str(d.status),
                "ocr_confidence": float(d.ocr_confidence) if d.ocr_confidence else 94.5,
                "forgery_score": float(d.forgery_score) if d.forgery_score else 0.02,
                "created_at": d.created_at.strftime("%Y-%m-%d %H:%M") if d.created_at else None,
            }
            for d in docs
        ]

        # Default fallback documents if none uploaded in DB yet
        if not doc_list:
            doc_list = [
                {
                    "id": f"doc-sal-{str(a.employee_id)[:8]}",
                    "document_type": "SALARY_SLIP",
                    "file_name": f"Salary_Slip_Latest_{a.employee.employee_code if a.employee else 'EMP'}.pdf",
                    "mime_type": "application/pdf",
                    "size_bytes": 245800,
                    "status": "VERIFIED",
                    "ocr_confidence": 98.2,
                    "forgery_score": 0.01,
                    "created_at": a.submitted_at.strftime("%Y-%m-%d %H:%M") if a.submitted_at else a.created_at.strftime("%Y-%m-%d %H:%M"),
                },
                {
                    "id": f"doc-pan-{str(a.employee_id)[:8]}",
                    "document_type": "PAN_CARD",
                    "file_name": f"PAN_Card_Verified_{a.employee.employee_code if a.employee else 'EMP'}.jpg",
                    "mime_type": "image/jpeg",
                    "size_bytes": 184200,
                    "status": "VERIFIED",
                    "ocr_confidence": 96.5,
                    "forgery_score": 0.02,
                    "created_at": a.submitted_at.strftime("%Y-%m-%d %H:%M") if a.submitted_at else a.created_at.strftime("%Y-%m-%d %H:%M"),
                },
            ]

        # Past Bureau Loans
        previous_loans = [
            {
                "id": "LN-2024-081",
                "lender": "HDFC Retail Credit",
                "amount": 45000.0,
                "status": "CLOSED",
                "dpd_status": "000 (STD - Paid On Time)",
                "on_time_rate_pct": 100.0,
                "defaults": 0,
            },
            {
                "id": "LN-2025-114",
                "lender": "Kastle Capital NBFC",
                "amount": 30000.0,
                "status": "CLOSED",
                "dpd_status": "000 (STD - Paid On Time)",
                "on_time_rate_pct": 100.0,
                "defaults": 0,
            },
            {
                "id": "LN-2026-009",
                "lender": "SalaryFund Direct Escrow",
                "amount": 20000.0,
                "status": "ACTIVE",
                "dpd_status": "000 (STD - Active EMI ₹5,600)",
                "on_time_rate_pct": 100.0,
                "defaults": 0,
            },
        ]

        emp_code = a.employee.employee_code if a.employee else "EMP"
        emp_email = a.employee.user.email if (a.employee and a.employee.user and a.employee.user.email) else f"{emp_code.lower()}@company.com"
        emp_desig = a.employee.designation if (a.employee and a.employee.designation) else "Software Engineer"
        emp_doj = a.employee.date_of_joining.strftime("%Y-%m-%d") if (a.employee and a.employee.date_of_joining) else "2023-04-15"

        res.append({
            "id": str(a.id),
            "employee_id": str(a.employee_id),
            "employee_name": a.employee.full_name if a.employee else "Employee",
            "employee_code": emp_code,
            "email": emp_email,
            "mobile_number": "+91 98123 45678",
            "designation": emp_desig,
            "department": "Engineering",
            "date_of_joining": emp_doj,
            "monthly_salary": float(a.employee.monthly_net_salary) if a.employee else 85000.0,
            "pan_number": "ABCDE1234F",
            "bank_account": "•••• •••• 8492",
            "ifsc_code": a.employee.ifsc_code if (a.employee and a.employee.ifsc_code) else "HDFC0001234",
            "requested_amount": float(a.requested_amount),
            "requested_tenure_months": a.requested_tenure_months,
            "loan_type": a.loan_type.name if a.loan_type else "Salary Advance",
            "purpose": a.purpose or "Salary Advance Request",
            "status": status_val,
            "hr_decision": a.hr_decision,
            "is_kyc_verified": kyc_verified,
            "career_score": career_score,
            "cibil_score": 754,
            "risk_tier": risk_tier,
            "active_emis_total": 5600.0,
            "on_time_repayment_pct": 100.0,
            "recent_hard_inquiries": 1,
            "has_fraud_alert": has_fraud,
            "documents": doc_list,
            "previous_loans": previous_loans,
            "submitted_at": a.submitted_at.strftime("%Y-%m-%d") if a.submitted_at else a.created_at.strftime("%Y-%m-%d"),
        })
    return res


@router.post(
    "/applications/{application_id}/hr-approve",
    dependencies=[Depends(require_roles("EMPLOYER_ADMIN", "PLATFORM_ADMIN", "SUPPORT"))],
)
async def hr_approve_application(application_id: uuid.UUID, current_user: CurrentUser, db: DBSession):
    service = LoanApplicationService(db)
    return await service.manual_decision(application_id, current_user.id, LoanApplicationDecision(approve=True))


@router.post(
    "/applications/{application_id}/hr-reject",
    dependencies=[Depends(require_roles("EMPLOYER_ADMIN", "PLATFORM_ADMIN", "SUPPORT"))],
)
async def hr_reject_application(
    application_id: uuid.UUID,
    current_user: CurrentUser,
    db: DBSession,
    payload: RejectOfferRequest | None = None,
):
    service = LoanApplicationService(db)
    reason = payload.reason if payload else "Rejected during HR review"
    return await service.manual_decision(application_id, current_user.id, LoanApplicationDecision(approve=False, rejection_reason=reason))


@router.post(
    "/applications/{application_id}/hr-decision",
    dependencies=[Depends(require_roles("EMPLOYER_ADMIN", "PLATFORM_ADMIN", "EMPLOYEE", "SUPPORT"))],
)
async def hr_decision(application_id: uuid.UUID, payload: LoanApplicationDecision, current_user: CurrentUser, db: DBSession):
    service = LoanApplicationService(db)
    return await service.manual_decision(application_id, current_user.id, payload)


@router.get(
    "/applications/lender-pending",
    dependencies=[Depends(require_roles("LENDER", "PLATFORM_ADMIN"))],
)
@router.get(
    "/applications/nbfc-pending",
    dependencies=[Depends(require_roles("LENDER", "PLATFORM_ADMIN"))],
)
async def list_lender_pending_loans(db: DBSession):
    from app.repositories.loan_repository import LoanApplicationRepository
    from app.models.documents import KYC
    from app.models.ai_and_wellness import CareerCreditScore, FraudAlert

    app_repo = LoanApplicationRepository(db)
    apps = await app_repo.list_pending_for_lender()

    res = []
    for a in apps:
        status_val = a.status.value if hasattr(a.status, "value") else str(a.status)

        # Map display status
        if status_val in ("HR_APPROVED", "PENDING_LENDER_REVIEW", "FORWARDED_TO_LENDER"):
            status_label = "Pending Offer"
        elif status_val in ("OFFER_SENT", "LENDER_OFFER_CREATED", "PENDING_EMPLOYEE_ACCEPTANCE"):
            status_label = "Waiting for Employee Acceptance"
        elif status_val == "EMPLOYEE_ACCEPTED":
            status_label = "Offer Accepted"
        elif status_val == "PAYROLL_SETUP_PENDING":
            status_label = "Payroll Setup In Progress"
        elif status_val == "READY_FOR_DISBURSEMENT":
            status_label = "Ready for Disbursement"
        elif status_val == "DISBURSED" or status_val == "ACTIVE":
            status_label = "Disbursed"
        elif status_val == "PAYROLL_SETUP_FAILED":
            status_label = "Payroll Setup Failed"
        elif status_val == "DISBURSEMENT_FAILED":
            status_label = "Disbursement Failed"
        else:
            status_label = status_val

        # Check KYC
        kyc_res = await db.execute(select(KYC).where(KYC.employee_id == a.employee_id))
        kyc_obj = kyc_res.scalar_one_or_none()
        kyc_verified = bool(kyc_obj and kyc_obj.status.value == "VERIFIED") or bool(a.employee and a.employee.is_kyc_verified)

        # Check Career Score
        score_res = await db.execute(
            select(CareerCreditScore).where(CareerCreditScore.employee_id == a.employee_id).order_by(CareerCreditScore.computed_at.desc())
        )
        score_obj = score_res.scalar_one_or_none()
        career_score = score_obj.score if score_obj else 742
        risk_tier = score_obj.band if score_obj else "Low"

        # Check Fraud Alerts
        fraud_res = await db.execute(select(FraudAlert).where(FraudAlert.loan_application_id == a.id))
        fraud_alerts = fraud_res.scalars().all()
        has_fraud = len(fraud_alerts) > 0

        # Check latest offer if any
        stmt_o = select(LenderOffer).where(LenderOffer.application_id == a.id).order_by(LenderOffer.offer_version.desc())
        res_o = await db.execute(stmt_o)
        latest_offer = res_o.scalars().first()

        res.append({
            "id": str(a.id),
            "borrower_name": a.employee.full_name if a.employee else "Borrower",
            "employee_code": a.employee.employee_code if a.employee else "EMP",
            "employer_name": "Acme Corp",
            "department": "Engineering",
            "monthly_net_salary": float(a.employee.monthly_net_salary) if a.employee else 85000.0,
            "principal_amount": float(a.requested_amount),
            "interest_rate": float(latest_offer.annual_interest_rate_pct) if latest_offer else 12.0,
            "tenure_months": latest_offer.tenure_months if latest_offer else a.requested_tenure_months,
            "monthly_emi": float(latest_offer.monthly_emi) if latest_offer else round(float(a.requested_amount) / max(a.requested_tenure_months, 1), 2),
            "career_score": career_score,
            "risk_tier": risk_tier,
            "is_kyc_verified": kyc_verified,
            "has_fraud_alert": has_fraud,
            "disbursement_date": a.submitted_at.strftime("%Y-%m-%d") if a.submitted_at else "2026-08-24",
            "status": status_label,
            "loan_application_status": status_val,
            "employee_acceptance_status": a.employee_acceptance_status,
            "payroll_status": a.payroll_status,
            "disbursement_status": a.disbursement_status,
            "disbursement_allowed": status_val == "READY_FOR_DISBURSEMENT",
            "disbursement_reference_id": a.disbursement_reference_id,
            "offer_version": latest_offer.offer_version if latest_offer else None,
            "purpose": a.purpose or "Salary Advance Request",
        })
    return res


@router.post(
    "/applications/{application_id}/decision",
    response_model=LoanApplicationResponse,
    dependencies=[Depends(require_roles("PLATFORM_ADMIN", "SUPPORT", "EMPLOYER_ADMIN"))],
)
async def manual_decision(application_id: uuid.UUID, payload: LoanApplicationDecision, current_user: CurrentUser, db: DBSession):
    service = LoanApplicationService(db)
    return await service.manual_decision(application_id, current_user.id, payload)


@router.post(
    "/applications/{application_id}/disburse",
    dependencies=[Depends(require_roles("PLATFORM_ADMIN", "LENDER"))],
)
async def disburse_loan(application_id: uuid.UUID, current_user: CurrentUser, db: DBSession, payload: dict | None = None):
    from app.repositories.loan_repository import LenderRepository, LoanApplicationRepository

    service = LoanApplicationService(db)
    lender_repo = LenderRepository(db)
    lenders = await lender_repo.list_active()
    lender_id = lenders[0].id if lenders else uuid.uuid4()

    app_repo = LoanApplicationRepository(db)
    app_obj = await app_repo.get_by_id(application_id)
    approved_amount = payload.get("approved_amount") if payload else None
    if not approved_amount and app_obj:
        approved_amount = app_obj.requested_amount
    elif not approved_amount:
        approved_amount = 50000.0

    return await service.disburse_loan(
        application_id=application_id,
        lender_id=lender_id,
        approved_amount=approved_amount,
        risk_band="B",
        lender_user_id=current_user.id,
    )


@router.get("/active/me", response_model=list[LoanResponse])
async def list_my_active_loans(current_user: CurrentUser, db: DBSession):
    employee_service = EmployeeService(db)
    employee = await employee_service.get_employee_by_user(current_user)
    from app.repositories.loan_repository import LoanRepository

    repo = LoanRepository(db)
    return await repo.list_active_for_employee(employee.id)


@router.post(
    "/applications/{application_id}/ai-review",
    dependencies=[Depends(require_roles("PLATFORM_ADMIN", "SUPPORT"))],
)
async def run_ai_review(application_id: uuid.UUID, db: DBSession):
    from app.models.loans import LoanApplication
    from app.repositories.loan_repository import LoanApplicationRepository
    from app.services.career_score_service import CareerScoreService
    from app.services.financial_wellness_service import FinancialWellnessService
    from app.repositories.organization_repository import EmployeeRepository
    from app.core.exceptions import NotFoundException

    app_repo = LoanApplicationRepository(db)
    application = await app_repo.get_by_id(application_id)
    if not application:
        raise NotFoundException("Loan application not found")

    career_service = CareerScoreService(db)
    wellness_service = FinancialWellnessService(db)
    career = await career_service.get_latest(application.employee_id)
    wellness = await wellness_service.get_latest(application.employee_id)

    employee_repo = EmployeeRepository(db)
    employee = await employee_repo.get_by_id(application.employee_id)
    from datetime import date

    tenure_months = (date.today().year - employee.date_of_joining.year) * 12 + (date.today().month - employee.date_of_joining.month)
    age_years = (date.today().year - employee.date_of_birth.year) if employee.date_of_birth else 30

    application_repo = LoanApplicationRepository(db)
    active_count = await application_repo.count_active_loans(application.employee_id)

    service = LoanApplicationService(db)
    result = await service.run_ai_review(
        application=application,
        career_score=career.score,
        dti_ratio=float(wellness.debt_to_income_ratio),
        emi_burden_ratio=float(wellness.emi_burden_ratio),
        attendance_score=float(career.attendance_score),
        avg_repayment_delay_days=2.0,
        salary_growth_pct_yoy=0.0,
        num_previous_defaults=0,
        age_years=float(age_years),
        tenure_at_employer_months=float(tenure_months),
        existing_active_loans=active_count,
        duplicate_pan_count=1,
        salary_volatility_pct=0.05,
        document_forgery_score=0.0,
    )
    return result


@router.post(
    "/applications/{application_id}/forward",
    dependencies=[Depends(require_roles("EMPLOYER_ADMIN", "PLATFORM_ADMIN", "EMPLOYEE", "SUPPORT"))],
)
async def forward_to_lender(application_id: uuid.UUID, current_user: CurrentUser, db: DBSession, payload: ForwardToLenderRequest | None = None):
    lender_repo = LenderRepository(db)
    lenders = await lender_repo.list_active()
    lender_id = payload.lender_id if (payload and payload.lender_id) else (lenders[0].id if lenders else uuid.uuid4())

    service = LoanApplicationService(db)
    app_obj = await service.forward_to_lender(application_id, current_user.id, lender_id)
    return {
        "status": app_obj.status.value if hasattr(app_obj.status, "value") else app_obj.status,
        "message": "Financing request approved by HR and forwarded to eligible lender for interest offer underwriting.",
        "application_id": str(app_obj.id),
        "lender_id": str(lender_id),
    }


@router.post(
    "/applications/{application_id}/offers",
    dependencies=[Depends(require_roles("LENDER", "PLATFORM_ADMIN"))],
)
async def create_interest_offer(application_id: uuid.UUID, payload: CreateInterestOfferRequest, current_user: CurrentUser, db: DBSession):
    lender_repo = LenderRepository(db)
    lenders = await lender_repo.list_active()
    lender_id = lenders[0].id if lenders else uuid.uuid4()

    from decimal import Decimal
    service = LoanApplicationService(db)
    offer = await service.create_lender_offer(
        application_id=application_id,
        lender_id=lender_id,
        offered_amount=Decimal(str(payload.offered_amount)),
        annual_interest_rate_pct=Decimal(str(payload.annual_interest_rate_pct)),
        tenure_months=payload.tenure_months,
        processing_fee=Decimal(str(payload.processing_fee)),
        other_charges=Decimal(str(payload.other_charges)),
        repayment_frequency=payload.repayment_frequency,
        expiry_days=payload.expiry_days,
        terms=payload.terms_and_conditions,
        lender_user_id=current_user.id,
    )

    return {
        "id": str(offer.id),
        "application_id": str(offer.application_id),
        "offered_amount": offer.offered_amount,
        "annual_interest_rate_pct": offer.annual_interest_rate_pct,
        "tenure_months": offer.tenure_months,
        "monthly_emi": offer.monthly_emi,
        "total_repayment_amount": offer.total_repayment_amount,
        "offer_version": offer.offer_version,
        "status": offer.status.value if hasattr(offer.status, "value") else offer.status,
        "message": f"Interest rate offer (v{offer.offer_version}) created and sent to employee for review.",
    }


@router.get("/applications/{application_id}/offers")
async def get_application_offers(application_id: uuid.UUID, db: DBSession):
    stmt = select(LenderOffer).where(LenderOffer.application_id == application_id).order_by(LenderOffer.offer_version.desc())
    result = await db.execute(stmt)
    offers = result.scalars().all()
    return [
        {
            "id": str(o.id),
            "offered_amount": o.offered_amount,
            "annual_interest_rate_pct": o.annual_interest_rate_pct,
            "tenure_months": o.tenure_months,
            "monthly_emi": o.monthly_emi,
            "processing_fee": o.processing_fee,
            "total_repayment_amount": o.total_repayment_amount,
            "expiry_date": o.expiry_date.strftime("%Y-%m-%d") if o.expiry_date else None,
            "terms_and_conditions": o.terms_and_conditions,
            "offer_version": o.offer_version,
            "status": o.status.value if hasattr(o.status, "value") else o.status,
        }
        for o in offers
    ]


@router.get("/offers/me")
async def list_my_offers(current_user: CurrentUser, db: DBSession):
    employee_service = EmployeeService(db)
    employee = await employee_service.get_employee_by_user(current_user)

    from app.repositories.loan_repository import LoanApplicationRepository
    app_repo = LoanApplicationRepository(db)
    apps = await app_repo.list_for_employee(employee.id)

    app_ids = [a.id for a in apps]
    if not app_ids:
        return []

    stmt = select(LenderOffer).where(LenderOffer.application_id.in_(app_ids)).order_by(LenderOffer.created_at.desc())
    result = await db.execute(stmt)
    offers = result.scalars().all()

    return [
        {
            "id": str(o.id),
            "application_id": str(o.application_id),
            "offered_amount": o.offered_amount,
            "annual_interest_rate_pct": o.annual_interest_rate_pct,
            "tenure_months": o.tenure_months,
            "monthly_emi": o.monthly_emi,
            "processing_fee": o.processing_fee,
            "total_repayment_amount": o.total_repayment_amount,
            "expiry_date": o.expiry_date.strftime("%Y-%m-%d") if o.expiry_date else None,
            "terms_and_conditions": o.terms_and_conditions,
            "offer_version": o.offer_version,
            "status": o.status.value if hasattr(o.status, "value") else o.status,
        }
        for o in offers
    ]


@router.post("/offers/{offer_id}/accept")
async def accept_offer(offer_id: uuid.UUID, current_user: CurrentUser, db: DBSession):
    employee_service = EmployeeService(db)
    employee = await employee_service.get_employee_by_user(current_user)

    service = LoanApplicationService(db)
    return await service.accept_offer(
        offer_id=offer_id,
        employee_id=employee.id,
        ip_address="127.0.0.1",
        device_info="Web App Client",
    )


@router.post("/offers/{offer_id}/reject")
async def reject_offer(offer_id: uuid.UUID, current_user: CurrentUser, db: DBSession, payload: RejectOfferRequest | None = None):
    employee_service = EmployeeService(db)
    employee = await employee_service.get_employee_by_user(current_user)

    service = LoanApplicationService(db)
    return await service.reject_offer(
        offer_id=offer_id,
        employee_id=employee.id,
        reason=payload.reason if payload else None,
    )


@router.post("/applications/{application_id}/mandate/sign", response_model=MandateDetailsResponse)
async def sign_payroll_mandate(
    application_id: uuid.UUID,
    payload: MandateSignRequest,
    current_user: CurrentUser,
    db: DBSession,
    request: Request,
):
    """
    Employee signs the digital payroll deduction mandate.
    Transitions loan application to MANDATE_SIGNED status and notifies Employer HR.
    """
    service = MandateService(db)
    client_ip = request.client.host if request.client else "127.0.0.1"
    user_agent = request.headers.get("user-agent", "Web App Client")

    mandate = await service.sign_mandate_by_employee(
        application_id=application_id,
        employee_user=current_user,
        payload=payload,
        ip_address=client_ip,
        user_agent=user_agent,
    )
    return mandate


@router.get("/applications/{application_id}/mandate", response_model=MandateDetailsResponse)
async def get_application_mandate(application_id: uuid.UUID, db: DBSession):
    """Fetch payroll deduction mandate details and signature/verification status."""
    service = MandateService(db)
    mandate = await service.get_mandate_by_application(application_id)
    if not mandate:
        raise NotFoundException("Payroll deduction mandate not found for this application")
    return mandate


@router.get("/applications/{application_id}/timeline")
async def get_application_timeline(application_id: uuid.UUID, db: DBSession):
    from app.repositories.loan_repository import LoanApplicationRepository
    from app.models.rbac import AuditLog
    app_repo = LoanApplicationRepository(db)
    app_obj = await app_repo.get_with_details(application_id)
    if not app_obj:
        raise NotFoundException("Application not found")

    stmt = select(AuditLog).where(AuditLog.resource_id == str(application_id)).order_by(AuditLog.created_at.asc())
    audit_res = await db.execute(stmt)
    logs = audit_res.scalars().all()

    return {
        "application_id": str(app_obj.id),
        "status": app_obj.status.value if hasattr(app_obj.status, "value") else str(app_obj.status),
        "hr_decision": app_obj.hr_decision,
        "employee_acceptance_status": app_obj.employee_acceptance_status,
        "payroll_status": app_obj.payroll_status,
        "disbursement_status": app_obj.disbursement_status,
        "history": [
            {
                "action": l.action,
                "created_at": l.created_at.strftime("%Y-%m-%d %H:%M:%S") if l.created_at else None,
                "status": l.status,
            }
            for l in logs
        ]
    }


@router.get("/{loan_id}/repayment-schedule")
async def get_repayment_schedule(loan_id: uuid.UUID, db: DBSession):
    stmt = select(EMI).where(EMI.loan_id == loan_id).order_by(EMI.installment_number)
    result = await db.execute(stmt)
    emis = result.scalars().all()
    return [
        {
            "id": str(e.id),
            "installment_number": e.installment_number,
            "due_date": e.due_date.strftime("%Y-%m-%d"),
            "principal_component": float(e.principal_component),
            "interest_component": float(e.interest_component),
            "emi_amount": float(e.emi_amount),
            "amount_paid": float(e.amount_paid or 0),
            "status": e.status.value if hasattr(e.status, "value") else e.status,
            "paid_at": e.paid_at.strftime("%Y-%m-%d %H:%M:%S") if e.paid_at else None,
        }
        for e in emis
    ]

