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
    OfferAcceptance,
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
from app.core.exceptions import ValidationException
from app.schemas.loans import LoanApplicationCreate, LoanApplicationDecision


@pytest_asyncio.fixture
async def setup_test_entities(db_session: AsyncSession):
    """Sets up an Employer, Employee, Lender, and LoanType in the test DB."""
    # 1. Employer Admin User & Employer
    emp_admin_user = User(
        id=uuid.uuid4(),
        email=f"hr_{uuid.uuid4().hex[:6]}@acme.test",
        phone_number=f"+91{uuid.uuid4().int % 10000000000:010d}",
        hashed_password="test_hash",
        user_type=UserType.EMPLOYER_ADMIN,
        is_active=True,
    )
    db_session.add(emp_admin_user)

    employer = Employer(
        id=uuid.uuid4(),
        admin_user_id=emp_admin_user.id,
        legal_name="Acme Tech Labs Pvt Ltd",
        registration_number=f"REG-{uuid.uuid4().hex[:8].upper()}",
        status=EmployerStatus.ACTIVE,
    )
    db_session.add(employer)

    # 2. Employee User & Employee
    emp_user = User(
        id=uuid.uuid4(),
        email=f"emp_{uuid.uuid4().hex[:6]}@acme.test",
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
        full_name="Rohan Sharma",
        monthly_gross_salary=Decimal("100000.00"),
        monthly_net_salary=Decimal("85000.00"),
        date_of_joining=date(2022, 1, 15),
        ifsc_code="HDFC0001234",
        is_kyc_verified=True,
    )
    db_session.add(employee)

    # 3. Lender User & Lender Partner
    lender_user = User(
        id=uuid.uuid4(),
        email=f"lender_{uuid.uuid4().hex[:6]}@capital.test",
        phone_number=f"+91{uuid.uuid4().int % 10000000000:010d}",
        hashed_password="test_hash",
        user_type=UserType.LENDER,
        is_active=True,
    )
    db_session.add(lender_user)

    lender = Lender(
        id=uuid.uuid4(),
        name=f"SalaryFund Capital NBFC {uuid.uuid4().hex[:4]}",
        license_number=f"NBFC-LIC-{uuid.uuid4().hex[:8].upper()}",
        contact_email=f"compliance_{uuid.uuid4().hex[:4]}@capital.test",
        is_active=True,
    )
    db_session.add(lender)

    # 4. Loan Type (get existing or create)
    stmt_lt = select(LoanType).where(LoanType.code == LoanTypeCode.SALARY_ADVANCE)
    res_lt = await db_session.execute(stmt_lt)
    loan_type = res_lt.scalars().first()
    if not loan_type:
        loan_type = LoanType(
            id=uuid.uuid4(),
            code=LoanTypeCode.SALARY_ADVANCE,
            name="Salary Advance Flexi",
            min_amount=Decimal("5000.00"),
            max_amount=Decimal("150000.00"),
            min_tenure_months=1,
            max_tenure_months=24,
        )
        db_session.add(loan_type)

    await db_session.commit()

    return {
        "employer_user": emp_admin_user,
        "employer": employer,
        "employee_user": emp_user,
        "employee": employee,
        "lender_user": lender_user,
        "lender": lender,
        "loan_type": loan_type,
    }


@pytest.mark.asyncio
async def test_full_loan_workflow_happy_path(db_session: AsyncSession, setup_test_entities):
    """
    Test 1: Full Happy Path End-to-End:
    Step 1: Employee applies -> PENDING_HR_REVIEW
    Step 2: HR approves -> HR_APPROVED
    Step 3-4: Lender creates offer v1 -> PENDING_EMPLOYEE_ACCEPTANCE
    Step 5-6: Employee accepts offer -> EMPLOYEE_ACCEPTED + terms snapshot
    Step 7: Automated payroll setup -> READY_FOR_DISBURSEMENT with payroll_status='ACTIVE'
    Step 8: Lender disburses loan -> DISBURSED with IMPS UTR, Loan record created, EMI schedule generated
    """
    data = setup_test_entities
    service = LoanApplicationService(db_session)

    # Step 1: Employee submits application
    create_payload = LoanApplicationCreate(
        loan_type_id=data["loan_type"].id,
        requested_amount=Decimal("30000.00"),
        requested_tenure_months=3,
        purpose="Medical emergency expenses",
    )
    app = await service.submit_application(data["employee"].id, create_payload)
    assert app.status == LoanApplicationStatus.PENDING_HR_REVIEW
    assert app.employee_acceptance_status == "PENDING"
    assert app.payroll_status == "NOT_STARTED"
    assert app.disbursement_status == "PENDING"

    # Step 2: HR approves application
    decision = LoanApplicationDecision(approve=True)
    app = await service.manual_decision(app.id, data["employer_user"].id, decision)
    assert app.status == LoanApplicationStatus.HR_APPROVED
    assert app.hr_decision == "APPROVED"
    assert app.hr_decision_by == data["employer_user"].id

    # Step 3 & 4: Lender creates financing offer (v1)
    offer = await service.create_lender_offer(
        application_id=app.id,
        lender_id=data["lender"].id,
        offered_amount=Decimal("30000.00"),
        annual_interest_rate_pct=Decimal("12.0"),
        tenure_months=3,
        processing_fee=Decimal("300.00"),
        lender_user_id=data["lender_user"].id,
    )
    assert offer.offer_version == 1
    assert offer.status == LenderOfferStatus.PENDING_EMPLOYEE_ACCEPTANCE
    assert offer.monthly_emi > 0

    # Refresh application
    app = await service.application_repo.get_by_id(app.id)
    assert app.status == LoanApplicationStatus.PENDING_EMPLOYEE_ACCEPTANCE

    # Step 5: Employee accepts offer -> initializes pending payroll deduction mandate
    accept_res = await service.accept_offer(
        offer_id=offer.id,
        employee_id=data["employee"].id,
        ip_address="192.168.1.100",
        device_info="Mozilla/5.0 Test Browser",
    )
    assert accept_res["status"] == "MANDATE_PENDING"
    assert "mandate_id" in accept_res

    # Step 6: Employee digitally signs the mandate
    from app.services.mandate_service import MandateService
    from app.schemas.mandate import MandateSignRequest, MandateVerifyRequest
    mandate_service = MandateService(db_session)

    signed_mandate = await mandate_service.sign_mandate_by_employee(
        application_id=app.id,
        employee_user=data["employee_user"],
        payload=MandateSignRequest(signature_name="Rohan Sharma", consent_acknowledged=True),
        ip_address="192.168.1.100",
    )
    assert signed_mandate.is_signed_by_employee is True

    # Step 7: Employer HR verifies mandate in company payroll software
    verified_mandate = await mandate_service.verify_mandate_by_employer(
        mandate_id=signed_mandate.id,
        employer_admin_user=data["employer_user"],
        payload=MandateVerifyRequest(
            payroll_system_name="Keka HR",
            payroll_deduction_code="DED-SF-3000",
            deduction_start_month="Oct 2026",
        ),
    )
    assert verified_mandate.is_verified_by_employer is True

    # Verify Application State after employer verification
    app = await service.application_repo.get_by_id(app.id)
    assert app.status == LoanApplicationStatus.READY_FOR_DISBURSEMENT
    assert app.employee_acceptance_status == "ACCEPTED"
    assert app.accepted_offer_version == 1
    assert app.accepted_terms_snapshot["offered_amount"] == 30000.0
    assert app.payroll_status == "ACTIVE"

    # Step 8: Lender Disburses Loan (Guards all pass)
    loan = await service.disburse_loan(
        application_id=app.id,
        lender_id=data["lender"].id,
        lender_user_id=data["lender_user"].id,
    )
    assert loan is not None
    assert loan.status == LoanStatus.ACTIVE
    assert loan.disbursed_amount == Decimal("29700.00")  # 30000 - 300 fee

    # Verify EMIs generated
    stmt_emi = select(EMI).where(EMI.loan_id == loan.id)
    res_emi = await db_session.execute(stmt_emi)
    emis = res_emi.scalars().all()
    assert len(emis) == 3

    # Verify Application Disbursed State
    app = await service.application_repo.get_by_id(app.id)
    assert app.status == LoanApplicationStatus.DISBURSED
    assert app.disbursement_status == "DISBURSED"
    assert app.disbursement_reference_id is not None


@pytest.mark.asyncio
async def test_hr_rejection_stops_workflow(db_session: AsyncSession, setup_test_entities):
    """
    Test 2: HR Rejection Gate:
    HR rejects application -> Lender cannot create offer or disburse.
    """
    data = setup_test_entities
    service = LoanApplicationService(db_session)

    # 1. Submit
    create_payload = LoanApplicationCreate(
        loan_type_id=data["loan_type"].id,
        requested_amount=Decimal("20000.00"),
        requested_tenure_months=2,
        purpose="Personal",
    )
    app = await service.submit_application(data["employee"].id, create_payload)

    # 2. HR Rejects
    decision = LoanApplicationDecision(approve=False, rejection_reason="Probation period active")
    app = await service.manual_decision(app.id, data["employer_user"].id, decision)
    assert app.status == LoanApplicationStatus.HR_REJECTED
    assert app.hr_decision == "REJECTED"
    assert app.hr_rejection_reason == "Probation period active"

    # 3. Lender attempts to create offer -> MUST fail
    with pytest.raises(ValidationException) as exc_info:
        await service.create_lender_offer(
            application_id=app.id,
            lender_id=data["lender"].id,
            offered_amount=Decimal("20000.00"),
            annual_interest_rate_pct=Decimal("12.0"),
            tenure_months=2,
        )
    assert "Cannot create an offer" in str(exc_info.value)

    # 4. Lender attempts to disburse -> MUST fail
    with pytest.raises(ValidationException) as exc_info2:
        await service.disburse_loan(
            application_id=app.id,
            lender_id=data["lender"].id,
        )
    assert "Cannot disburse" in str(exc_info2.value) or "HR approval" in str(exc_info2.value)


@pytest.mark.asyncio
async def test_employee_rejection_stops_workflow(db_session: AsyncSession, setup_test_entities):
    """
    Test 3: Employee Rejection Gate:
    Employee rejects lender offer -> Status becomes EMPLOYEE_REJECTED and disbursement is blocked.
    """
    data = setup_test_entities
    service = LoanApplicationService(db_session)

    # Submit & HR Approve
    app = await service.submit_application(
        data["employee"].id,
        LoanApplicationCreate(
            loan_type_id=data["loan_type"].id,
            requested_amount=Decimal("20000.00"),
            requested_tenure_months=2,
            purpose="Short advance",
        ),
    )
    await service.manual_decision(app.id, data["employer_user"].id, LoanApplicationDecision(approve=True))

    # Lender creates offer
    offer = await service.create_lender_offer(
        application_id=app.id,
        lender_id=data["lender"].id,
        offered_amount=Decimal("20000.00"),
        annual_interest_rate_pct=Decimal("18.0"),
        tenure_months=2,
    )

    # Employee rejects offer
    rej_res = await service.reject_offer(
        offer_id=offer.id,
        employee_id=data["employee"].id,
        reason="Interest rate is higher than expected",
    )
    assert rej_res["status"] == "EMPLOYEE_REJECTED"

    app = await service.application_repo.get_by_id(app.id)
    assert app.status == LoanApplicationStatus.EMPLOYEE_REJECTED
    assert app.employee_acceptance_status == "REJECTED"

    # Disbursement MUST fail
    with pytest.raises(ValidationException) as exc:
        await service.disburse_loan(application_id=app.id, lender_id=data["lender"].id)
    assert "Cannot disburse" in str(exc.value)


@pytest.mark.asyncio
async def test_unaccepted_disbursement_hard_guard(db_session: AsyncSession, setup_test_entities):
    """
    Test 4: Unaccepted Disbursement Block:
    Disbursement attempted while offer is pending employee acceptance MUST be rejected.
    """
    data = setup_test_entities
    service = LoanApplicationService(db_session)

    app = await service.submit_application(
        data["employee"].id,
        LoanApplicationCreate(
            loan_type_id=data["loan_type"].id,
            requested_amount=Decimal("25000.00"),
            requested_tenure_months=3,
            purpose="Home setup",
        ),
    )
    await service.manual_decision(app.id, data["employer_user"].id, LoanApplicationDecision(approve=True))

    # Offer created but NOT accepted
    await service.create_lender_offer(
        application_id=app.id,
        lender_id=data["lender"].id,
        offered_amount=Decimal("25000.00"),
        annual_interest_rate_pct=Decimal("11.5"),
        tenure_months=3,
    )

    # Attempt disburse -> MUST throw ValidationException
    with pytest.raises(ValidationException) as exc:
        await service.disburse_loan(application_id=app.id, lender_id=data["lender"].id)
    assert "Employee acceptance required" in str(exc.value) or "acceptance" in str(exc.value).lower()


@pytest.mark.asyncio
async def test_payroll_mandate_not_active_guard(db_session: AsyncSession, setup_test_entities):
    """
    Test 5: Payroll Mandate Not Active Block:
    If mandate is not verified by employer HR, disbursement MUST be blocked.
    """
    from app.services.mandate_service import MandateService
    from app.schemas.mandate import MandateSignRequest

    data = setup_test_entities
    service = LoanApplicationService(db_session)
    mandate_service = MandateService(db_session)

    app = await service.submit_application(
        data["employee"].id,
        LoanApplicationCreate(
            loan_type_id=data["loan_type"].id,
            requested_amount=Decimal("35000.00"),
            requested_tenure_months=3,
            purpose="Tuition fee",
        ),
    )
    await service.manual_decision(app.id, data["employer_user"].id, LoanApplicationDecision(approve=True))

    offer = await service.create_lender_offer(
        application_id=app.id,
        lender_id=data["lender"].id,
        offered_amount=Decimal("35000.00"),
        annual_interest_rate_pct=Decimal("12.0"),
        tenure_months=3,
    )
    await service.accept_offer(offer.id, data["employee"].id)

    # Employee signs, but employer HR has NOT verified in payroll
    await mandate_service.sign_mandate_by_employee(
        application_id=app.id,
        employee_user=data["employee_user"],
        payload=MandateSignRequest(signature_name="Rohan Sharma", consent_acknowledged=True),
    )

    with pytest.raises(ValidationException) as exc:
        await service.disburse_loan(application_id=app.id, lender_id=data["lender"].id)
    assert "employer hr has not verified" in str(exc.value).lower()


@pytest.mark.asyncio
async def test_idempotent_disbursement(db_session: AsyncSession, setup_test_entities):
    """
    Test 6: Idempotent Disbursement:
    Second disbursement attempt on an already-disbursed loan returns the existing loan cleanly.
    """
    from app.services.mandate_service import MandateService
    from app.schemas.mandate import MandateSignRequest, MandateVerifyRequest

    data = setup_test_entities
    service = LoanApplicationService(db_session)
    mandate_service = MandateService(db_session)

    # Complete workflow to DISBURSED
    app = await service.submit_application(
        data["employee"].id,
        LoanApplicationCreate(
            loan_type_id=data["loan_type"].id,
            requested_amount=Decimal("25000.00"),
            requested_tenure_months=3,
            purpose="Gadget purchase",
        ),
    )
    await service.manual_decision(app.id, data["employer_user"].id, LoanApplicationDecision(approve=True))
    offer = await service.create_lender_offer(
        application_id=app.id,
        lender_id=data["lender"].id,
        offered_amount=Decimal("25000.00"),
        annual_interest_rate_pct=Decimal("12.0"),
        tenure_months=3,
    )
    await service.accept_offer(offer.id, data["employee"].id)
    signed_mandate = await mandate_service.sign_mandate_by_employee(
        application_id=app.id,
        employee_user=data["employee_user"],
        payload=MandateSignRequest(signature_name="Rohan Sharma", consent_acknowledged=True),
    )
    await mandate_service.verify_mandate_by_employer(
        mandate_id=signed_mandate.id,
        employer_admin_user=data["employer_user"],
        payload=MandateVerifyRequest(
            payroll_system_name="Keka HR",
            payroll_deduction_code="DED-001",
            deduction_start_month="Oct 2026",
        ),
    )

    loan1 = await service.disburse_loan(application_id=app.id, lender_id=data["lender"].id)

    # Second call -> returns loan1 cleanly
    loan2 = await service.disburse_loan(application_id=app.id, lender_id=data["lender"].id)
    assert loan1.id == loan2.id


@pytest.mark.asyncio
async def test_offer_modification_requires_reacceptance(db_session: AsyncSession, setup_test_entities):
    """
    Test 7: Offer Modification Invalidation Gate:
    If lender modifies terms after employee acceptance, offer version increments,
    acceptance is invalidated, and disbursement is blocked until employee re-accepts the latest version.
    """
    from app.services.mandate_service import MandateService
    from app.schemas.mandate import MandateSignRequest, MandateVerifyRequest

    data = setup_test_entities
    service = LoanApplicationService(db_session)
    mandate_service = MandateService(db_session)

    # 1. Initial workflow to acceptance of v1
    app = await service.submit_application(
        data["employee"].id,
        LoanApplicationCreate(
            loan_type_id=data["loan_type"].id,
            requested_amount=Decimal("40000.00"),
            requested_tenure_months=3,
            purpose="Emergency repair",
        ),
    )
    await service.manual_decision(app.id, data["employer_user"].id, LoanApplicationDecision(approve=True))
    offer_v1 = await service.create_lender_offer(
        application_id=app.id,
        lender_id=data["lender"].id,
        offered_amount=Decimal("40000.00"),
        annual_interest_rate_pct=Decimal("12.0"),
        tenure_months=3,
    )
    assert offer_v1.offer_version == 1
    await service.accept_offer(offer_v1.id, data["employee"].id)

    # 2. Lender modifies terms -> creates offer v2
    offer_v2 = await service.create_lender_offer(
        application_id=app.id,
        lender_id=data["lender"].id,
        offered_amount=Decimal("35000.00"),  # modified amount
        annual_interest_rate_pct=Decimal("10.5"),  # better rate
        tenure_months=3,
    )
    assert offer_v2.offer_version == 2
    assert offer_v2.status == LenderOfferStatus.PENDING_EMPLOYEE_ACCEPTANCE

    # Check that application acceptance was reset
    app = await service.application_repo.get_by_id(app.id)
    assert app.employee_acceptance_status == "PENDING"
    assert app.accepted_offer_version is None

    # 3. Attempting to disburse v2 before re-acceptance MUST fail
    with pytest.raises(ValidationException) as exc:
        await service.disburse_loan(application_id=app.id, lender_id=data["lender"].id)
    assert "Employee acceptance required" in str(exc.value)

    # 4. Employee accepts offer v2
    accept_v2_res = await service.accept_offer(offer_v2.id, data["employee"].id)
    assert accept_v2_res["status"] == "MANDATE_PENDING"

    # Employee signs mandate & employer verifies
    signed_m = await mandate_service.sign_mandate_by_employee(
        application_id=app.id,
        employee_user=data["employee_user"],
        payload=MandateSignRequest(signature_name="Rohan Sharma", consent_acknowledged=True),
    )
    await mandate_service.verify_mandate_by_employer(
        mandate_id=signed_m.id,
        employer_admin_user=data["employer_user"],
        payload=MandateVerifyRequest(
            payroll_system_name="Keka HR",
            payroll_deduction_code="DED-002",
            deduction_start_month="Oct 2026",
        ),
    )

    app = await service.application_repo.get_by_id(app.id)
    assert app.accepted_offer_version == 2
    assert app.status == LoanApplicationStatus.READY_FOR_DISBURSEMENT

    # 5. Disbursement of v2 now succeeds
    loan = await service.disburse_loan(application_id=app.id, lender_id=data["lender"].id)
    assert loan.status == LoanStatus.ACTIVE
    assert loan.principal_amount == Decimal("35000.00")

