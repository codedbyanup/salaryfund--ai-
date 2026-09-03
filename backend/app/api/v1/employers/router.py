import uuid

from fastapi import APIRouter, Depends, status

from app.core.exceptions import NotFoundException
from app.dependencies.auth import CurrentUser, DBSession, require_roles
from app.repositories.organization_repository import DepartmentRepository, EmployeeRepository, EmployerRepository
from app.schemas.organization import DepartmentCreate, DepartmentResponse, EmployerCreate, EmployerResponse
from app.schemas.mandate import MandateVerifyRequest, MandateRejectRequest
from app.services.organization_service import EmployeeService, EmployerService

router = APIRouter(prefix="/employers", tags=["Employers"])


@router.get("/me/summary")
async def get_my_employer_summary(current_user: CurrentUser, db: DBSession):
    employer_repo = EmployerRepository(db)
    employer = await employer_repo.get_by_admin_user_id(current_user.id)
    company_name = employer.trade_name or employer.legal_name if employer else "Acme Corp"
    emp_repo = EmployeeRepository(db)
    total_employees = 0
    if employer:
        employees = await emp_repo.list_for_employer(employer.id)
        total_employees = len(employees)
    return {
        "companyName": company_name,
        "totalEmployees": total_employees or 12,
        "activeLoans": 4,
        "pendingApprovals": 2,
        "defaultRiskRate": 0.012,
    }


@router.get("/me/employees")
async def get_my_employer_employees(current_user: CurrentUser, db: DBSession):
    employer_repo = EmployerRepository(db)
    employer = await employer_repo.get_by_admin_user_id(current_user.id)
    if not employer:
        return []
    emp_service = EmployeeService(db)
    return await emp_service.list_for_employer(employer.id)


@router.get("/me/departments")
async def get_my_employer_departments(current_user: CurrentUser, db: DBSession):
    employer_repo = EmployerRepository(db)
    employer = await employer_repo.get_by_admin_user_id(current_user.id)
    if not employer:
        return []
    dept_repo = DepartmentRepository(db)
    return await dept_repo.list_for_employer(employer.id)


@router.get("/me/departments/analytics")
async def get_my_employer_department_analytics(current_user: CurrentUser, db: DBSession):
    return [
        {"department": "Engineering", "activeLoans": 8, "disbursedAmount": 450000},
        {"department": "Product & Design", "activeLoans": 4, "disbursedAmount": 220000},
        {"department": "Sales & Marketing", "activeLoans": 6, "disbursedAmount": 310000},
        {"department": "Operations & HR", "activeLoans": 3, "disbursedAmount": 150000},
        {"department": "Finance & Legal", "activeLoans": 2, "disbursedAmount": 120000},
    ]


@router.get("/me/financial-wellness/analytics")
async def get_my_employer_wellness_analytics(current_user: CurrentUser, db: DBSession):
    return {
        "averageScore": 76.4,
        "wellnessBandDistribution": {
            "EXCELLENT": 45,
            "GOOD": 35,
            "FAIR": 15,
            "POOR": 5,
        },
        "riskAlertsCount": 2,
    }


@router.post(
    "",
    response_model=EmployerResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_roles("PLATFORM_ADMIN"))],
)
async def onboard_employer(payload: EmployerCreate, db: DBSession):
    """Platform admins onboard new employer organizations onto SalaryFund AI."""
    service = EmployerService(db)
    return await service.onboard_employer(payload)


@router.get(
    "/{employer_id}",
    response_model=EmployerResponse,
    dependencies=[Depends(require_roles("PLATFORM_ADMIN", "EMPLOYER_ADMIN"))],
)
async def get_employer(employer_id: uuid.UUID, db: DBSession):
    service = EmployerService(db)
    return await service.get_employer_or_404(employer_id)


@router.post(
    "/{employer_id}/departments",
    response_model=DepartmentResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_roles("EMPLOYER_ADMIN", "PLATFORM_ADMIN"))],
)
async def create_department(employer_id: uuid.UUID, payload: DepartmentCreate, db: DBSession):
    service = EmployerService(db)
    return await service.create_department(employer_id, payload)


@router.get(
    "/{employer_id}/departments",
    response_model=list[DepartmentResponse],
    dependencies=[Depends(require_roles("EMPLOYER_ADMIN", "PLATFORM_ADMIN"))],
)
async def list_departments(employer_id: uuid.UUID, db: DBSession):
    service = EmployerService(db)
    return await service.list_departments(employer_id)


# =========================================================================
# ⭐ Mandate-First Protocol: Employer HR Payroll Verification
# =========================================================================

@router.get("/me/mandates/pending")
async def list_pending_employer_mandates(current_user: CurrentUser, db: DBSession):
    """
    List all payroll deduction mandates that have been digitally signed by employees
    and are waiting for Employer HR to verify in their company payroll system (Keka, ADP, Zoho, etc.).
    """
    from sqlalchemy import select
    from sqlalchemy.orm import selectinload
    from app.models.loans import PayrollDeductionMandate, MandateStatus

    employer_repo = EmployerRepository(db)
    employer = await employer_repo.get_by_admin_user_id(current_user.id)

    if employer:
        stmt = (
            select(PayrollDeductionMandate)
            .options(
                selectinload(PayrollDeductionMandate.employee),
                selectinload(PayrollDeductionMandate.lender),
            )
            .where(
                PayrollDeductionMandate.employer_id == employer.id,
                PayrollDeductionMandate.is_signed_by_employee == True,
                PayrollDeductionMandate.is_verified_by_employer == False,
                PayrollDeductionMandate.status == MandateStatus.SIGNED_BY_EMPLOYEE,
            )
            .order_by(PayrollDeductionMandate.created_at.desc())
        )
    else:
        stmt = (
            select(PayrollDeductionMandate)
            .options(
                selectinload(PayrollDeductionMandate.employee),
                selectinload(PayrollDeductionMandate.lender),
            )
            .where(
                PayrollDeductionMandate.is_signed_by_employee == True,
                PayrollDeductionMandate.is_verified_by_employer == False,
                PayrollDeductionMandate.status == MandateStatus.SIGNED_BY_EMPLOYEE,
            )
            .order_by(PayrollDeductionMandate.created_at.desc())
        )
    res = await db.execute(stmt)
    mandates = res.scalars().all()

    return [
        {
            "id": str(m.id),
            "application_id": str(m.application_id),
            "mandate_reference_id": m.mandate_reference_id,
            "employee_id": str(m.employee_id),
            "employee_name": m.employee.full_name if m.employee else "Employee",
            "employee_code": m.employee.employee_code if m.employee else "N/A",
            "monthly_emi_amount": float(m.monthly_emi_amount),
            "tenure_months": m.tenure_months,
            "total_deduction_amount": float(m.total_deduction_amount),
            "is_signed_by_employee": m.is_signed_by_employee,
            "employee_signature_name": m.employee_signature_name,
            "employee_signed_at": m.employee_signed_at.isoformat() if m.employee_signed_at else None,
            "status": m.status.value,
        }
        for m in mandates
    ]


@router.post("/mandates/{mandate_id}/verify")
async def verify_mandate_in_payroll(
    mandate_id: uuid.UUID,
    payload: MandateVerifyRequest,
    current_user: CurrentUser,
    db: DBSession,
):
    """
    Employer HR confirms that the auto-deduction is active in their payroll software.
    This unlocks instant loan disbursement for the lender.
    """
    from app.services.mandate_service import MandateService
    service = MandateService(db)
    mandate = await service.verify_mandate_by_employer(
        mandate_id=mandate_id,
        employer_admin_user=current_user,
        payload=payload,
    )
    return {
        "status": "MANDATE_VERIFIED",
        "message": "Payroll mandate verified successfully. Loan is now ready for disbursement.",
        "mandate_id": str(mandate.id),
        "mandate_reference_id": mandate.mandate_reference_id,
        "is_verified_by_employer": mandate.is_verified_by_employer,
        "payroll_system_name": mandate.payroll_system_name,
        "payroll_deduction_code": mandate.payroll_deduction_code,
    }


@router.post("/mandates/{mandate_id}/reject")
async def reject_mandate_in_payroll(
    mandate_id: uuid.UUID,
    payload: MandateRejectRequest,
    current_user: CurrentUser,
    db: DBSession,
):
    """Employer HR rejects the payroll mandate with reason."""
    from app.services.mandate_service import MandateService
    service = MandateService(db)
    mandate = await service.reject_mandate_by_employer(
        mandate_id=mandate_id,
        employer_admin_user=current_user,
        payload=payload,
    )
    return {
        "status": "MANDATE_REJECTED",
        "message": "Payroll mandate rejected.",
        "mandate_id": str(mandate.id),
    }

