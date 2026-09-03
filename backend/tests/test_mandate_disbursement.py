import uuid
from decimal import Decimal
from datetime import date, timedelta
import pytest
import pytest_asyncio
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.models.loans import (
    LoanApplication,
    LoanApplicationStatus,
    LenderOffer,
    LenderOfferStatus,
    PayrollDeductionMandate,
    MandateStatus,
    Loan,
    LoanStatus,
    LoanType,
    LoanTypeCode,
    Lender,
    EMI,
)
from app.models.organization import Employee, Employer, EmployerStatus
from app.models.rbac import User, UserType
from app.services.loan_service import LoanApplicationService
from app.services.mandate_service import MandateService
from app.core.exceptions import ValidationException
from app.schemas.mandate import MandateSignRequest, MandateVerifyRequest


@pytest_asyncio.fixture
async def setup_mandate_test_env(db_session: AsyncSession):
    # 1. Employer Admin & Employer
    emp_admin = User(
        id=uuid.uuid4(),
        email=f"hr_{uuid.uuid4().hex[:6]}@techcorp.test",
        phone_number=f"+91{uuid.uuid4().int % 10000000000:010d}",
        hashed_password="test_hash",
        user_type=UserType.EMPLOYER_ADMIN,
        is_active=True,
    )
    db_session.add(emp_admin)

    employer = Employer(
        id=uuid.uuid4(),
        admin_user_id=emp_admin.id,
        legal_name="TechCorp Solutions Pvt Ltd",
        registration_number=f"REG-{uuid.uuid4().hex[:8].upper()}",
        status=EmployerStatus.ACTIVE,
    )
    db_session.add(employer)

    # 2. Employee User & Employee
    emp_user = User(
        id=uuid.uuid4(),
        email=f"emp_{uuid.uuid4().hex[:6]}@techcorp.test",
        phone_number=f"+91{uuid.uuid4().int % 10000000000:010d}",
        hashed_password="test_hash",
        user_type=UserType.EMPLOYEE,
        is_active=True,
    )
    db_session.add(emp_user)

    employee = Employee(
        id=uuid.uuid4(),
        employer_id=employer.id,
        user_id=emp_user.id,
        employee_code=f"EMP-{uuid.uuid4().hex[:4].upper()}",
        full_name="Vikram Sethi",
        monthly_gross_salary=Decimal("120000.00"),
        monthly_net_salary=Decimal("95000.00"),
        date_of_joining=date(2022, 5, 1),
        ifsc_code="HDFC0001234",
        is_kyc_verified=True,
    )
    db_session.add(employee)

    # 3. Lender
    lender = Lender(
        id=uuid.uuid4(),
        name=f"Axis Credit NBFC {uuid.uuid4().hex[:4]}",
        license_number=f"NBFC-AX-{uuid.uuid4().hex[:8].upper()}",
        contact_email=f"contact_{uuid.uuid4().hex[:4]}@axiscredit.test",
        is_active=True,
    )
    db_session.add(lender)

    # 4. Loan Type
    stmt_lt = select(LoanType).where(LoanType.code == LoanTypeCode.SALARY_ADVANCE)
    res_lt = await db_session.execute(stmt_lt)
    loan_type = res_lt.scalars().first()
    if not loan_type:
        loan_type = LoanType(
            id=uuid.uuid4(),
            code=LoanTypeCode.SALARY_ADVANCE,
            name="Salary Advance Loan",
            min_amount=5000,
            max_amount=100000,
            min_tenure_months=1,
            max_tenure_months=6,
        )
        db_session.add(loan_type)

    await db_session.commit()

    return {
        "employer": employer,
        "emp_admin": emp_admin,
        "employee": employee,
        "emp_user": emp_user,
        "lender": lender,
        "loan_type": loan_type,
    }


@pytest.mark.asyncio
async def test_mandate_first_disbursement_lifecycle(db_session: AsyncSession, setup_mandate_test_env):
    env = setup_mandate_test_env
    loan_service = LoanApplicationService(db_session)
    mandate_service = MandateService(db_session)

    # 1. Create Application
    application = LoanApplication(
        id=uuid.uuid4(),
        employee_id=env["employee"].id,
        loan_type_id=env["loan_type"].id,
        requested_amount=Decimal("50000.00"),
        requested_tenure_months=3,
        purpose="Medical emergency",
        status=LoanApplicationStatus.HR_APPROVED,
        hr_decision="APPROVED",
    )
    db_session.add(application)

    # 2. Lender creates offer
    offer = LenderOffer(
        id=uuid.uuid4(),
        application_id=application.id,
        lender_id=env["lender"].id,
        offered_amount=Decimal("50000.00"),
        annual_interest_rate_pct=Decimal("12.000"),
        tenure_months=3,
        processing_fee=Decimal("500.00"),
        monthly_emi=Decimal("17000.00"),
        total_repayment_amount=Decimal("51000.00"),
        status=LenderOfferStatus.PENDING_EMPLOYEE_ACCEPTANCE,
        offer_version=1,
    )
    db_session.add(offer)
    await db_session.commit()

    # 3. Employee accepts offer -> Triggers Mandate Initialization
    accept_res = await loan_service.accept_offer(
        offer_id=offer.id,
        employee_id=env["employee"].id,
        ip_address="192.168.1.10",
        device_info="Chrome Mac OS",
    )

    assert accept_res["status"] == "MANDATE_PENDING"
    assert "mandate_id" in accept_res

    # 4. TEST HARD GUARD: Attempt to disburse BEFORE employee signs mandate
    with pytest.raises(ValidationException) as exc_info:
        await loan_service.disburse_loan(
            application_id=application.id,
            lender_id=env["lender"].id,
        )
    assert "has not signed the payroll deduction mandate" in str(exc_info.value).lower()

    # 5. Employee signs mandate
    signed_mandate = await mandate_service.sign_mandate_by_employee(
        application_id=application.id,
        employee_user=env["emp_user"],
        payload=MandateSignRequest(
            signature_name="Vikram Sethi",
            consent_acknowledged=True,
        ),
        ip_address="192.168.1.10",
        user_agent="Mozilla/5.0",
    )

    assert signed_mandate.is_signed_by_employee is True
    assert signed_mandate.status == MandateStatus.SIGNED_BY_EMPLOYEE

    # 6. TEST HARD GUARD: Attempt to disburse BEFORE employer HR verifies in payroll
    with pytest.raises(ValidationException) as exc_info2:
        await loan_service.disburse_loan(
            application_id=application.id,
            lender_id=env["lender"].id,
        )
    assert "employer hr has not verified" in str(exc_info2.value).lower()

    # 7. Employer HR verifies mandate in company payroll software
    verified_mandate = await mandate_service.verify_mandate_by_employer(
        mandate_id=signed_mandate.id,
        employer_admin_user=env["emp_admin"],
        payload=MandateVerifyRequest(
            payroll_system_name="Keka HR",
            payroll_deduction_code="DED-SF-9012",
            deduction_start_month="Oct 2026",
            verification_notes="Added to October salary cycle",
        ),
    )

    assert verified_mandate.is_verified_by_employer is True
    assert verified_mandate.status == MandateStatus.VERIFIED_BY_EMPLOYER

    # 8. TEST DISBURSEMENT SUCCESS: Now disbursement is unlocked!
    loan = await loan_service.disburse_loan(
        application_id=application.id,
        lender_id=env["lender"].id,
    )

    assert loan is not None
    assert loan.status == LoanStatus.ACTIVE
    assert loan.disbursed_amount == Decimal("49500.00")  # 50000 - 500 processing fee

    # Verify EMI schedule was generated
    stmt_emis = select(EMI).where(EMI.loan_id == loan.id)
    res_emis = await db_session.execute(stmt_emis)
    emis = res_emis.scalars().all()
    assert len(emis) == 3
