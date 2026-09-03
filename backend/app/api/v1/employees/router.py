import uuid

from fastapi import APIRouter, Depends, Query, status

from app.dependencies.auth import CurrentUser, DBSession, require_roles
from app.schemas.organization import EmployeeCreate, EmployeeResponse, EmployeeUpdate
from app.services.organization_service import EmployeeService

router = APIRouter(prefix="/employees", tags=["Employees"])


@router.post(
    "",
    response_model=EmployeeResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_roles("EMPLOYER_ADMIN", "PLATFORM_ADMIN"))],
)
async def onboard_employee(payload: EmployeeCreate, db: DBSession):
    """Employer admins onboard employees onto the platform (creates linked user + profile)."""
    service = EmployeeService(db)
    return await service.onboard_employee(payload)


@router.get("/roster", response_model=list[EmployeeResponse])
async def list_employee_roster(current_user: CurrentUser, db: DBSession):
    from app.repositories.organization_repository import EmployeeRepository, EmployerRepository
    emp_repo = EmployerRepository(db)
    employer = await emp_repo.get_by_admin_user_id(current_user.id)
    repo = EmployeeRepository(db)
    if employer:
        return await repo.list_for_employer(employer.id, 0, 100)
    return await repo.list_all_employees(0, 100)


@router.get("/me/summary")
async def get_my_employee_summary(current_user: CurrentUser, db: DBSession):
    from app.repositories.loan_repository import LoanApplicationRepository
    service = EmployeeService(db)
    employee = await service.get_employee_by_user(current_user)
    if not employee:
        return {
            "full_name": current_user.email,
            "employee_code": "EMP-000",
            "monthly_net_salary": 85000.0,
            "available_limit": 42500.0,
            "active_loans_count": 0,
            "total_loans_count": 0,
            "career_credit_score": 745,
        }
    app_repo = LoanApplicationRepository(db)
    loans = await app_repo.list_for_employee(employee.id)
    active_loans = [l for l in loans if str(l.status.value if hasattr(l.status, 'value') else l.status) in ('APPROVED', 'DISBURSED', 'ACTIVE')]
    available_limit = float(employee.monthly_net_salary) * 0.5
    return {
        "full_name": employee.full_name,
        "employee_code": employee.employee_code,
        "monthly_net_salary": float(employee.monthly_net_salary),
        "available_limit": available_limit,
        "active_loans_count": len(active_loans),
        "total_loans_count": len(loans),
        "career_credit_score": 745,
    }


@router.get("/me/career-score")
async def get_my_career_score(current_user: CurrentUser, db: DBSession):
    return {
        "score": 745,
        "band": "GOOD",
        "maxRecommendedLimit": 42500.0,
        "employmentStabilityScore": 85.0,
        "salaryGrowthScore": 78.0,
        "attendanceScore": 95.0,
        "promotionScore": 70.0,
        "performanceScore": 88.0,
        "repaymentBehaviorScore": 80.0,
    }


@router.get("/me/salary-trend")
async def get_my_salary_trend(current_user: CurrentUser, db: DBSession):
    return [
        {"month": "Mar 2026", "netSalary": 85000.0, "grossSalary": 105000.0},
        {"month": "Apr 2026", "netSalary": 85000.0, "grossSalary": 105000.0},
        {"month": "May 2026", "netSalary": 85000.0, "grossSalary": 105000.0},
        {"month": "Jun 2026", "netSalary": 85000.0, "grossSalary": 105000.0},
        {"month": "Jul 2026", "netSalary": 85000.0, "grossSalary": 105000.0},
        {"month": "Aug 2026", "netSalary": 85000.0, "grossSalary": 105000.0},
    ]


@router.get("/me", response_model=EmployeeResponse)
async def get_my_profile(current_user: CurrentUser, db: DBSession):
    service = EmployeeService(db)
    return await service.get_employee_by_user(current_user)


@router.get("/{employee_id}", response_model=EmployeeResponse)
async def get_employee(employee_id: uuid.UUID, db: DBSession):
    service = EmployeeService(db)
    return await service.get_employee_or_404(employee_id)


@router.patch(
    "/{employee_id}",
    response_model=EmployeeResponse,
    dependencies=[Depends(require_roles("EMPLOYER_ADMIN", "PLATFORM_ADMIN"))],
)
async def update_employee(employee_id: uuid.UUID, payload: EmployeeUpdate, db: DBSession):
    service = EmployeeService(db)
    return await service.update_employee(employee_id, payload)


@router.get(
    "/employer/{employer_id}",
    response_model=list[EmployeeResponse],
    dependencies=[Depends(require_roles("EMPLOYER_ADMIN", "PLATFORM_ADMIN"))],
)
async def list_employer_employees(
    employer_id: uuid.UUID,
    db: DBSession,
    offset: int = Query(0, ge=0),
    limit: int = Query(100, le=500),
):
    service = EmployeeService(db)
    return await service.list_for_employer(employer_id, offset, limit)
