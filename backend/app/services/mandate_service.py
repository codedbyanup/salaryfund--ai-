import uuid
from datetime import datetime, timezone
from decimal import Decimal
from typing import Any, Dict, List, Optional
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.exceptions import NotFoundException, ValidationException
from app.models.loans import (
    LoanApplication,
    LoanApplicationStatus,
    LenderOffer,
    LenderOfferStatus,
    PayrollDeductionMandate,
    MandateStatus,
)
from app.models.organization import Employee, Employer
from app.models.rbac import User
from app.services.audit_service import AuditService
from app.services.notification_service import NotificationChannel, NotificationService
from app.schemas.mandate import MandateRejectRequest, MandateSignRequest, MandateVerifyRequest


class MandateService:
    def __init__(self, db: AsyncSession):
        self.db = db
        self.audit = AuditService(db)
        self.notif = NotificationService(db)

    async def initialize_mandate_for_offer(
        self, application: LoanApplication, offer: LenderOffer
    ) -> PayrollDeductionMandate:
        """
        Step 1 of Mandate Protocol:
        Initializes an unverified, unsigned PayrollDeductionMandate right after offer acceptance.
        """
        stmt_existing = select(PayrollDeductionMandate).where(
            PayrollDeductionMandate.application_id == application.id
        )
        res_existing = await self.db.execute(stmt_existing)
        existing_mandate = res_existing.scalar_one_or_none()
        if existing_mandate:
            return existing_mandate

        ref_id = f"MND-SF-{uuid.uuid4().hex[:8].upper()}"

        # Resolve employer id
        employer_id = None
        if application.employee and application.employee.employer_id:
            employer_id = application.employee.employer_id
        else:
            stmt_emp = select(Employee).where(Employee.id == application.employee_id)
            res_emp = await self.db.execute(stmt_emp)
            emp = res_emp.scalar_one_or_none()
            if emp:
                employer_id = emp.employer_id

        if not employer_id:
            raise ValidationException("Cannot initialize mandate: Employee employer association missing.")

        mandate = PayrollDeductionMandate(
            application_id=application.id,
            employee_id=application.employee_id,
            employer_id=employer_id,
            lender_id=offer.lender_id,
            mandate_reference_id=ref_id,
            monthly_emi_amount=float(offer.monthly_emi),
            tenure_months=offer.tenure_months,
            total_deduction_amount=float(offer.total_repayment_amount),
            status=MandateStatus.PENDING_EMPLOYEE_SIGNATURE,
            is_signed_by_employee=False,
            is_verified_by_employer=False,
        )
        self.db.add(mandate)
        application.status = LoanApplicationStatus.MANDATE_PENDING
        application.payroll_status = "PENDING_MANDATE_SIGNATURE"
        await self.db.flush()
        return mandate

    async def sign_mandate_by_employee(
        self,
        application_id: uuid.UUID,
        employee_user: User,
        payload: MandateSignRequest,
        ip_address: str | None = None,
        user_agent: str | None = None,
    ) -> PayrollDeductionMandate:
        """
        Step 2 of Mandate Protocol:
        Employee signs the digital payroll deduction consent agreement.
        """
        if not payload.consent_acknowledged:
            raise ValidationException("You must acknowledge and consent to salary deductions to sign the mandate.")

        stmt = select(PayrollDeductionMandate).where(
            PayrollDeductionMandate.application_id == application_id
        )
        res = await self.db.execute(stmt)
        mandate = res.scalar_one_or_none()

        if not mandate:
            # Check if offer was accepted and try to initialize
            stmt_app = select(LoanApplication).options(
                selectinload(LoanApplication.offers), selectinload(LoanApplication.employee)
            ).where(LoanApplication.id == application_id)
            res_app = await self.db.execute(stmt_app)
            app = res_app.scalar_one_or_none()
            if not app:
                raise NotFoundException("Loan application not found")

            accepted_offer = next((o for o in app.offers if o.status == LenderOfferStatus.ACCEPTED), None)
            if not accepted_offer and app.offers:
                accepted_offer = app.offers[0]

            if not accepted_offer:
                raise ValidationException("No accepted lender offer found to bind mandate to.")

            mandate = await self.initialize_mandate_for_offer(app, accepted_offer)

        if mandate.is_signed_by_employee:
            return mandate

        # Record signature
        mandate.is_signed_by_employee = True
        mandate.employee_signature_name = payload.signature_name.strip()
        mandate.employee_signed_at = datetime.now(timezone.utc)
        mandate.employee_ip_address = ip_address
        mandate.employee_user_agent = user_agent
        mandate.employee_consent_text = (
            f"I, {payload.signature_name.strip()}, hereby authorize my employer to deduct "
            f"INR {mandate.monthly_emi_amount:,.2f} per month from my salary for {mandate.tenure_months} months "
            f"towards the repayment of loan application {application_id} (Ref: {mandate.mandate_reference_id})."
        )
        mandate.status = MandateStatus.SIGNED_BY_EMPLOYEE

        # Update Loan Application status
        stmt_app_upd = select(LoanApplication).where(LoanApplication.id == application_id)
        res_app_upd = await self.db.execute(stmt_app_upd)
        app_upd = res_app_upd.scalar_one()
        app_upd.status = LoanApplicationStatus.MANDATE_SIGNED
        app_upd.payroll_status = "PENDING_EMPLOYER_VERIFICATION"

        # Audit Trail
        await self.audit.log_action(
            action="MANDATE_SIGNED_BY_EMPLOYEE",
            entity_name="PayrollDeductionMandate",
            entity_id=str(mandate.id),
            user_id=employee_user.id,
            role="EMPLOYEE",
            meta={
                "mandate_ref": mandate.mandate_reference_id,
                "signature": payload.signature_name,
                "ip": ip_address,
                "monthly_emi": float(mandate.monthly_emi_amount),
            },
        )

        # Notify Employer HR Admin
        stmt_employer = select(Employer).where(Employer.id == mandate.employer_id)
        emp_res = await self.db.execute(stmt_employer)
        employer = emp_res.scalar_one_or_none()
        if employer and employer.admin_user_id:
            try:
                await self.notif.notify(
                    user_id=employer.admin_user_id,
                    channel=NotificationChannel.IN_APP,
                    template_code="MANDATE_AWAITING_VERIFICATION",
                    title="Payroll Mandate Verification Required",
                    body=f"Mandate {mandate.mandate_reference_id} signed by employee ({payload.signature_name}). Please verify deduction in your payroll system.",
                )
            except Exception:
                pass

        await self.db.commit()
        await self.db.refresh(mandate)
        return mandate

    async def verify_mandate_by_employer(
        self,
        mandate_id: uuid.UUID,
        employer_admin_user: User,
        payload: MandateVerifyRequest,
    ) -> PayrollDeductionMandate:
        """
        Step 3 of Mandate Protocol:
        Employer HR verifies that the deduction is active in their payroll software (Keka, ADP, Zoho, etc.).
        This unlocks disbursement!
        """
        stmt = select(PayrollDeductionMandate).where(PayrollDeductionMandate.id == mandate_id)
        res = await self.db.execute(stmt)
        mandate = res.scalar_one_or_none()

        if not mandate:
            raise NotFoundException("Mandate record not found.")

        if not mandate.is_signed_by_employee:
            raise ValidationException("Cannot verify a mandate that has not been signed by the employee.")

        mandate.is_verified_by_employer = True
        mandate.employer_verified_by_user_id = employer_admin_user.id
        mandate.employer_verified_at = datetime.now(timezone.utc)
        mandate.payroll_system_name = payload.payroll_system_name.strip()
        mandate.payroll_deduction_code = payload.payroll_deduction_code.strip()
        mandate.deduction_start_month = payload.deduction_start_month.strip()
        mandate.employer_verification_notes = payload.verification_notes
        mandate.status = MandateStatus.VERIFIED_BY_EMPLOYER

        # Application is now READY FOR DISBURSEMENT!
        stmt_app = select(LoanApplication).where(LoanApplication.id == mandate.application_id)
        res_app = await self.db.execute(stmt_app)
        app = res_app.scalar_one_or_none()
        if app:
            app.status = LoanApplicationStatus.READY_FOR_DISBURSEMENT
            app.payroll_status = "ACTIVE"
            app.payroll_reference_id = mandate.mandate_reference_id
            app.disbursement_status = "READY"

        # Audit
        await self.audit.log_action(
            action="MANDATE_VERIFIED_BY_EMPLOYER",
            entity_name="PayrollDeductionMandate",
            entity_id=str(mandate.id),
            user_id=employer_admin_user.id,
            role="EMPLOYER_ADMIN",
            meta={
                "mandate_ref": mandate.mandate_reference_id,
                "payroll_system": payload.payroll_system_name,
                "deduction_code": payload.payroll_deduction_code,
                "start_month": payload.deduction_start_month,
            },
        )

        # Notify Employee & Lender
        stmt_emp = select(Employee).where(Employee.id == mandate.employee_id)
        res_emp = await self.db.execute(stmt_emp)
        employee = res_emp.scalar_one_or_none()
        if employee and employee.user_id:
            try:
                await self.notif.notify(
                    user_id=employee.user_id,
                    channel=NotificationChannel.IN_APP,
                    template_code="MANDATE_VERIFIED",
                    title="Payroll Deduction Mandate Verified!",
                    body="Your employer verified your payroll mandate. Your loan is now approved and queued for instant disbursement.",
                )
            except Exception:
                pass

        await self.db.commit()
        await self.db.refresh(mandate)
        return mandate

    async def reject_mandate_by_employer(
        self,
        mandate_id: uuid.UUID,
        employer_admin_user: User,
        payload: MandateRejectRequest,
    ) -> PayrollDeductionMandate:
        """Employer HR rejects the mandate."""
        stmt = select(PayrollDeductionMandate).where(PayrollDeductionMandate.id == mandate_id)
        res = await self.db.execute(stmt)
        mandate = res.scalar_one_or_none()

        if not mandate:
            raise NotFoundException("Mandate record not found.")

        mandate.status = MandateStatus.REJECTED_BY_EMPLOYER
        mandate.is_verified_by_employer = False
        mandate.employer_verification_notes = payload.rejection_reason

        stmt_app = select(LoanApplication).where(LoanApplication.id == mandate.application_id)
        res_app = await self.db.execute(stmt_app)
        app = res_app.scalar_one_or_none()
        if app:
            app.status = LoanApplicationStatus.REJECTED
            app.payroll_status = "FAILED"
            app.payroll_error = f"Mandate rejected by HR: {payload.rejection_reason}"

        await self.audit.log_action(
            action="MANDATE_REJECTED_BY_EMPLOYER",
            entity_name="PayrollDeductionMandate",
            entity_id=str(mandate.id),
            user_id=employer_admin_user.id,
            role="EMPLOYER_ADMIN",
            meta={"rejection_reason": payload.rejection_reason},
        )

        await self.db.commit()
        await self.db.refresh(mandate)
        return mandate

    async def get_mandate_by_application(self, application_id: uuid.UUID) -> Optional[PayrollDeductionMandate]:
        stmt = (
            select(PayrollDeductionMandate)
            .options(
                selectinload(PayrollDeductionMandate.employee),
                selectinload(PayrollDeductionMandate.employer),
                selectinload(PayrollDeductionMandate.lender),
            )
            .where(PayrollDeductionMandate.application_id == application_id)
        )
        res = await self.db.execute(stmt)
        return res.scalar_one_or_none()
