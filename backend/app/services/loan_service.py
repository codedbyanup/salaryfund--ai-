"""
Loan application lifecycle service: submission, AI eligibility scoring,
fraud screening, manual decisioning, disbursement, EMI schedule generation,
and repayment processing.
"""
import uuid
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from typing import Any, Dict

from sqlalchemy.ext.asyncio import AsyncSession

from sqlalchemy import select

from app.ai.eligibility.engine import EligibilityEngine
from app.ai.eligibility.features import EligibilityFeatures
from app.ai.fraud_detection.engine import FraudSignals, evaluate_fraud_signals
from app.core.exceptions import InsufficientEligibilityException, NotFoundException, ValidationException
from app.models.ai_and_wellness import AIPrediction, FraudAlert, FraudAlertSeverity, NotificationChannel, PredictionType
from app.models.loans import (
    EMIStatus,
    LenderOffer,
    LenderOfferStatus,
    Loan,
    LoanApplication,
    LoanApplicationStatus,
    LoanStatus,
    OfferAcceptance,
    PayrollDeductionMandate,
    MandateStatus,
    TransactionStatus,
    TransactionType,
)
from app.repositories.loan_repository import (
    EMIRepository,
    LenderRepository,
    LoanApplicationRepository,
    LoanRepository,
    LoanTypeRepository,
    TransactionRepository,
)
from app.repositories.organization_repository import EmployeeRepository, EmployerRepository
from app.schemas.loans import LoanApplicationCreate, LoanApplicationDecision
from app.services.audit_service import AuditService
from app.services.notification_service import NotificationService
from app.services.mandate_service import MandateService
from app.services.payment_service import PaymentService
from app.services.payout_service import InstantPayoutService
from app.utils.finance import calculate_emi_amount, generate_amortization_schedule



class LoanApplicationService:
    def __init__(self, db: AsyncSession):
        self.db = db
        self.application_repo = LoanApplicationRepository(db)
        self.loan_type_repo = LoanTypeRepository(db)
        self.employee_repo = EmployeeRepository(db)
        self.loan_repo = LoanRepository(db)
        self.lender_repo = LenderRepository(db)
        self.emi_repo = EMIRepository(db)
        self.txn_repo = TransactionRepository(db)

    async def submit_application(self, employee_id: uuid.UUID, payload: LoanApplicationCreate) -> LoanApplication:
        employee = await self.employee_repo.get_by_id(employee_id)
        if not employee:
            raise NotFoundException("Employee not found")

        loan_type = await self.loan_type_repo.get_by_id(payload.loan_type_id)
        if not loan_type:
            raise NotFoundException("Loan type not found")

        if not (loan_type.min_amount <= payload.requested_amount <= loan_type.max_amount):
            raise ValidationException(
                f"Requested amount must be between {loan_type.min_amount} and {loan_type.max_amount} for this loan type"
            )
        if not (loan_type.min_tenure_months <= payload.requested_tenure_months <= loan_type.max_tenure_months):
            raise ValidationException(
                f"Tenure must be between {loan_type.min_tenure_months} and {loan_type.max_tenure_months} months"
            )

        policy = await self.loan_type_repo.get_active_policy(loan_type.id)
        active_count = await self.application_repo.count_active_loans(employee_id)
        if policy and active_count >= policy.max_active_loans:
            raise ValidationException(f"You already have {active_count} active applications - maximum allowed is {policy.max_active_loans}")

        application = await self.application_repo.create(
            employee_id=employee_id,
            loan_type_id=payload.loan_type_id,
            requested_amount=payload.requested_amount,
            requested_tenure_months=payload.requested_tenure_months,
            purpose=payload.purpose,
            status=LoanApplicationStatus.PENDING_HR_REVIEW,
            submitted_at=datetime.now(timezone.utc),
            hr_decision=None,
            employee_acceptance_status="PENDING",
            payroll_status="NOT_STARTED",
            disbursement_status="PENDING",
        )

        # Audit Log: APPLICATION_SUBMITTED
        audit = AuditService(self.db)
        await audit.log_action(
            action="APPLICATION_SUBMITTED",
            entity_name="LoanApplication",
            entity_id=str(application.id),
            user_id=employee.user_id if employee else None,
            role="EMPLOYEE",
            meta={
                "requested_amount": float(payload.requested_amount),
                "tenure_months": payload.requested_tenure_months,
                "purpose": payload.purpose,
                "status": application.status.value,
            },
        )

        # In-App Notification to Employee
        if employee and getattr(employee, "user_id", None):
            try:
                notif = NotificationService(self.db)
                await notif.notify(
                    user_id=employee.user_id,
                    channel=NotificationChannel.IN_APP,
                    template_code="APPLICATION_SUBMITTED",
                    title="Loan Application Submitted",
                    body=f"Your financing application for ₹{payload.requested_amount:,.2f} has been submitted for HR review.",
                )
            except Exception:
                pass

        await self.db.commit()
        await self.db.refresh(application)
        return application

    async def run_ai_review(
        self,
        application: LoanApplication,
        career_score: int,
        dti_ratio: float,
        emi_burden_ratio: float,
        attendance_score: float,
        avg_repayment_delay_days: float,
        salary_growth_pct_yoy: float,
        num_previous_defaults: int,
        age_years: float,
        tenure_at_employer_months: float,
        existing_active_loans: int,
        duplicate_pan_count: int,
        salary_volatility_pct: float,
        document_forgery_score: float,
    ) -> dict:
        """Runs both the eligibility engine and fraud engine, persists an AIPrediction record,
        and transitions the application status accordingly."""
        employee = await self.employee_repo.get_by_id(application.employee_id)

        features = EligibilityFeatures(
            monthly_net_salary=float(employee.monthly_net_salary),
            requested_amount=float(application.requested_amount),
            requested_tenure_months=float(application.requested_tenure_months),
            salary_to_request_ratio=float(employee.monthly_net_salary) / max(float(application.requested_amount), 1.0),
            tenure_at_employer_months=tenure_at_employer_months,
            career_credit_score=float(career_score),
            existing_active_loans=float(existing_active_loans),
            debt_to_income_ratio=dti_ratio,
            emi_burden_ratio=emi_burden_ratio,
            attendance_score=attendance_score,
            avg_repayment_delay_days=avg_repayment_delay_days,
            salary_growth_pct_yoy=salary_growth_pct_yoy,
            num_previous_defaults=float(num_previous_defaults),
            age_years=age_years,
        )

        eligibility_result = EligibilityEngine.instance().predict(features)

        fraud_result = evaluate_fraud_signals(
            FraudSignals(
                duplicate_pan_count=duplicate_pan_count,
                salary_volatility_pct=salary_volatility_pct,
                active_applications_last_30_days=existing_active_loans,
                document_forgery_score=document_forgery_score,
                monthly_net_salary=float(employee.monthly_net_salary),
                requested_amount=float(application.requested_amount),
            )
        )

        prediction = AIPrediction(
            loan_application_id=application.id,
            employee_id=application.employee_id,
            prediction_type=PredictionType.ELIGIBILITY,
            model_name=eligibility_result["best_model"],
            model_version="v1",
            approval_probability=eligibility_result["approval_probability"],
            risk_score=eligibility_result["risk_score"],
            eligible_amount=eligibility_result["eligible_amount"],
            confidence=eligibility_result["confidence"],
            shap_values=eligibility_result["shap_explanation"],
            model_comparison=eligibility_result["model_comparison"],
            raw_features=features.to_dict(),
            inference_latency_ms=eligibility_result["inference_latency_ms"],
        )
        self.db.add(prediction)

        if fraud_result["is_high_risk"]:
            application.status = LoanApplicationStatus.FLAGGED_FRAUD
            for alert in fraud_result["alerts"]:
                self.db.add(
                    FraudAlert(
                        employee_id=application.employee_id,
                        loan_application_id=application.id,
                        alert_type=alert["alert_type"],
                        severity=FraudAlertSeverity(alert["severity"]),
                        risk_score=fraud_result["risk_score"],
                        details=alert,
                    )
                )
        elif eligibility_result["decision_hint"] == "AUTO_REJECT":
            application.status = LoanApplicationStatus.REJECTED
            application.rejection_reason = "AI eligibility engine assessed high credit risk"
            application.decisioned_at = datetime.now(timezone.utc)
        elif eligibility_result["decision_hint"] == "AUTO_APPROVE":
            application.status = LoanApplicationStatus.HR_APPROVED
            application.hr_decision = "APPROVED"
            application.decisioned_at = datetime.now(timezone.utc)
        else:
            application.status = LoanApplicationStatus.PENDING_HR_REVIEW

        await self.db.commit()
        return {"eligibility": eligibility_result, "fraud": fraud_result, "application_status": application.status}

    async def manual_decision(self, application_id: uuid.UUID, reviewer_id: uuid.UUID, decision: LoanApplicationDecision) -> LoanApplication:
        application = await self.application_repo.get_by_id(application_id)
        if not application:
            raise NotFoundException("Loan application not found")
        if application.status in (LoanApplicationStatus.HR_REJECTED, LoanApplicationStatus.EMPLOYEE_REJECTED, LoanApplicationStatus.DISBURSED):
            raise ValidationException(f"Application in status '{application.status}' cannot be decisioned")

        application.reviewed_by_user_id = reviewer_id
        application.hr_decision_by = reviewer_id
        application.hr_decision_at = datetime.now(timezone.utc)
        application.decisioned_at = datetime.now(timezone.utc)

        audit = AuditService(self.db)
        notif = NotificationService(self.db)
        employee = await self.employee_repo.get_by_id(application.employee_id)

        if decision.approve:
            application.status = LoanApplicationStatus.HR_APPROVED
            application.hr_decision = "APPROVED"
            application.rejection_reason = None
            application.hr_rejection_reason = None

            await audit.log_action(
                action="HR_APPROVED",
                entity_name="LoanApplication",
                entity_id=str(application.id),
                user_id=reviewer_id,
                role="HR",
                meta={"application_id": str(application.id), "status": "HR_APPROVED"},
            )

            if employee and getattr(employee, "user_id", None):
                try:
                    await notif.notify(
                        user_id=employee.user_id,
                        channel=NotificationChannel.IN_APP,
                        template_code="HR_APPROVED",
                        title="Application Approved by HR",
                        body=f"Your loan application for ₹{application.requested_amount:,.2f} was approved by HR and sent to lenders for underwriting.",
                    )
                except Exception:
                    pass
        else:
            application.status = LoanApplicationStatus.HR_REJECTED
            application.hr_decision = "REJECTED"
            reason_text = decision.rejection_reason or "Rejected during HR review"
            application.rejection_reason = reason_text
            application.hr_rejection_reason = reason_text

            await audit.log_action(
                action="HR_REJECTED",
                entity_name="LoanApplication",
                entity_id=str(application.id),
                user_id=reviewer_id,
                role="HR",
                meta={"application_id": str(application.id), "reason": reason_text, "status": "HR_REJECTED"},
            )

            if employee and getattr(employee, "user_id", None):
                try:
                    await notif.notify(
                        user_id=employee.user_id,
                        channel=NotificationChannel.IN_APP,
                        template_code="HR_REJECTED",
                        title="Loan Application Rejected by HR",
                        body=f"Your loan application was rejected by HR: {reason_text}",
                    )
                except Exception:
                    pass

        await self.db.commit()
        await self.db.refresh(application)
        return application

    async def forward_to_lender(self, application_id: uuid.UUID, employer_user_id: uuid.UUID, lender_id: uuid.UUID) -> LoanApplication:
        application = await self.application_repo.get_with_details(application_id)
        if not application:
            raise NotFoundException("Loan application not found")
        if application.status in (LoanApplicationStatus.HR_REJECTED, LoanApplicationStatus.EMPLOYEE_REJECTED, LoanApplicationStatus.DISBURSED):
            raise ValidationException(f"Application in status '{application.status}' cannot be forwarded to a lender")

        application.status = LoanApplicationStatus.HR_APPROVED
        application.hr_decision = "APPROVED"
        application.hr_decision_by = employer_user_id
        application.hr_decision_at = datetime.now(timezone.utc)
        application.forwarded_to_lender_id = lender_id

        audit = AuditService(self.db)
        await audit.log_action(
            action="HR_APPROVED",
            entity_name="LoanApplication",
            entity_id=str(application.id),
            user_id=employer_user_id,
            role="HR",
            meta={"lender_id": str(lender_id), "requested_amount": float(application.requested_amount)},
        )

        await self.db.commit()
        await self.db.refresh(application)
        return application

    async def create_lender_offer(
        self,
        application_id: uuid.UUID,
        lender_id: uuid.UUID,
        offered_amount: Decimal,
        annual_interest_rate_pct: Decimal,
        tenure_months: int,
        processing_fee: Decimal = Decimal("0"),
        other_charges: Decimal = Decimal("0"),
        repayment_frequency: str = "MONTHLY",
        expiry_days: int = 14,
        terms: str | None = None,
        lender_user_id: uuid.UUID | None = None,
    ) -> LenderOffer:
        application = await self.application_repo.get_with_details(application_id)
        if not application:
            raise NotFoundException("Loan application not found")

        # Hard guard: lender cannot create an offer if HR has not approved or if rejected
        if application.status in (LoanApplicationStatus.HR_REJECTED, LoanApplicationStatus.EMPLOYEE_REJECTED, LoanApplicationStatus.DISBURSED):
            raise ValidationException(f"Cannot create an offer for an application in status '{application.status}'")
        if application.status == LoanApplicationStatus.PENDING_HR_REVIEW:
            raise ValidationException("Application must be approved by HR before lender underwriting.")

        offered_amount = Decimal(str(offered_amount))
        annual_interest_rate_pct = Decimal(str(annual_interest_rate_pct))
        processing_fee = Decimal(str(processing_fee))
        other_charges = Decimal(str(other_charges))

        emi = calculate_emi_amount(offered_amount, annual_interest_rate_pct, tenure_months)
        total_repayment = (emi * Decimal(tenure_months)) + processing_fee + other_charges

        # Check if offer already exists to handle versioning
        stmt = select(LenderOffer).where(LenderOffer.application_id == application_id).order_by(LenderOffer.offer_version.desc())
        res = await self.db.execute(stmt)
        existing_offer = res.scalars().first()

        new_version = (existing_offer.offer_version + 1) if existing_offer else 1
        action_name = "LENDER_OFFER_UPDATED" if existing_offer else "LENDER_OFFER_CREATED"

        # If offer was previously accepted, modifying terms invalidates acceptance and forces re-acceptance
        application.employee_acceptance_status = "PENDING"
        application.accepted_offer_version = None
        application.accepted_terms_snapshot = None

        offer = LenderOffer(
            application_id=application.id,
            lender_id=lender_id,
            offered_amount=float(offered_amount),
            annual_interest_rate_pct=float(annual_interest_rate_pct),
            tenure_months=tenure_months,
            processing_fee=float(processing_fee),
            other_charges=float(other_charges),
            repayment_frequency=repayment_frequency,
            monthly_emi=float(emi),
            total_repayment_amount=float(total_repayment),
            expiry_date=date.today() + timedelta(days=expiry_days),
            terms_and_conditions=terms or "Standard financing terms & conditions apply.",
            offer_version=new_version,
            status=LenderOfferStatus.PENDING_EMPLOYEE_ACCEPTANCE,
        )
        self.db.add(offer)

        application.status = LoanApplicationStatus.PENDING_EMPLOYEE_ACCEPTANCE

        # Send notification to Employee
        if application.employee and getattr(application.employee, "user_id", None):
            notif = NotificationService(self.db)
            try:
                await notif.notify(
                    user_id=application.employee.user_id,
                    channel=NotificationChannel.IN_APP,
                    template_code="LENDER_OFFER_RECEIVED",
                    title="New Financing Offer Received!",
                    body=f"Your lender has offered ₹{offered_amount:,.2f} at {annual_interest_rate_pct}% interest p.a. (v{new_version}). Please review and accept.",
                )
            except Exception:
                pass

        audit = AuditService(self.db)
        await audit.log_action(
            action=action_name,
            entity_name="LenderOffer",
            entity_id=str(offer.id),
            user_id=lender_user_id,
            role="LENDER",
            meta={
                "application_id": str(application.id),
                "offer_version": new_version,
                "offered_amount": float(offered_amount),
                "annual_rate": float(annual_interest_rate_pct),
                "monthly_emi": float(emi),
            },
        )

        await self.db.commit()
        await self.db.refresh(offer)
        return offer

    async def accept_offer(
        self,
        offer_id: uuid.UUID,
        employee_id: uuid.UUID,
        ip_address: str | None = None,
        device_info: str | None = None,
    ) -> Dict[str, Any]:
        stmt = select(LenderOffer).where(LenderOffer.id == offer_id)
        result = await self.db.execute(stmt)
        offer = result.scalar_one_or_none()

        if not offer:
            raise NotFoundException("Lender offer not found")

        # Idempotency check: if already accepted, return cleanly
        if offer.status == LenderOfferStatus.ACCEPTED:
            stmt_acc = select(OfferAcceptance).where(OfferAcceptance.offer_id == offer.id)
            res_acc = await self.db.execute(stmt_acc)
            acceptance = res_acc.scalar_one_or_none()
            return {
                "status": "OFFER_ACCEPTED",
                "message": "Offer already accepted.",
                "offer_id": str(offer.id),
                "acceptance_id": str(acceptance.id) if acceptance else None,
                "application_status": "READY_FOR_DISBURSEMENT",
            }

        if offer.status != LenderOfferStatus.PENDING_EMPLOYEE_ACCEPTANCE:
            raise ValidationException(f"Offer is not pending acceptance (Current status: '{offer.status}')")

        if offer.expiry_date and offer.expiry_date < date.today():
            offer.status = LenderOfferStatus.EXPIRED
            await self.db.commit()
            raise ValidationException("This offer has expired.")

        application = await self.application_repo.get_with_details(offer.application_id)
        if not application:
            raise NotFoundException("Associated loan application not found")
        if application.employee_id != employee_id:
            raise ValidationException("You are not authorized to accept an offer for another employee's application.")

        # 1. Snapshot immutable accepted terms
        terms_snapshot = {
            "offer_id": str(offer.id),
            "offer_version": offer.offer_version,
            "offered_amount": float(offer.offered_amount),
            "annual_interest_rate_pct": float(offer.annual_interest_rate_pct),
            "tenure_months": offer.tenure_months,
            "monthly_emi": float(offer.monthly_emi),
            "processing_fee": float(offer.processing_fee),
            "total_repayment_amount": float(offer.total_repayment_amount),
            "repayment_frequency": offer.repayment_frequency,
            "accepted_at": datetime.now(timezone.utc).isoformat(),
        }

        # 2. Persist Offer Acceptance Record
        acceptance = OfferAcceptance(
            offer_id=offer.id,
            application_id=application.id,
            employee_id=employee_id,
            lender_id=offer.lender_id,
            accepted_amount=offer.offered_amount,
            accepted_interest_rate_pct=offer.annual_interest_rate_pct,
            accepted_tenure_months=offer.tenure_months,
            offer_version=offer.offer_version,
            terms_snapshot=terms_snapshot,
            accepted_at=datetime.now(timezone.utc),
            ip_address=ip_address,
            device_info=device_info,
        )
        self.db.add(acceptance)

        offer.status = LenderOfferStatus.ACCEPTED
        application.employee_acceptance_status = "ACCEPTED"
        application.employee_accepted_at = datetime.now(timezone.utc)
        application.accepted_offer_version = offer.offer_version
        application.accepted_terms_snapshot = terms_snapshot
        application.status = LoanApplicationStatus.EMPLOYEE_ACCEPTED

        # Audit Log: EMPLOYEE_ACCEPTED
        audit = AuditService(self.db)
        await audit.log_action(
            action="EMPLOYEE_ACCEPTED",
            entity_name="LenderOffer",
            entity_id=str(offer.id),
            user_id=application.employee.user_id if application.employee else None,
            role="EMPLOYEE",
            meta={
                "application_id": str(application.id),
                "offer_version": offer.offer_version,
                "accepted_amount": float(offer.offered_amount),
                "monthly_emi": float(offer.monthly_emi),
            },
        )

        # 3. Trigger Mandate-First Protocol: Initialize Pending Payroll Deduction Mandate
        mandate_service = MandateService(self.db)
        mandate = await mandate_service.initialize_mandate_for_offer(application, offer)

        await self.db.commit()
        await self.db.refresh(application)

        return {
            "status": "MANDATE_PENDING",
            "message": "Offer accepted successfully. Please sign the payroll deduction mandate to proceed to disbursement.",
            "offer_id": str(offer.id),
            "application_id": str(application.id),
            "application_status": application.status.value,
            "mandate_id": str(mandate.id),
            "mandate_reference_id": mandate.mandate_reference_id,
            "payroll_status": application.payroll_status,
        }

    async def setup_payroll_mandate(self, application: LoanApplication, offer: LenderOffer) -> Dict[str, Any]:
        """Step 7: Configures payroll deduction / payment mandate after employee acceptance."""
        audit = AuditService(self.db)
        application.status = LoanApplicationStatus.PAYROLL_SETUP_PENDING
        application.payroll_status = "PENDING"
        application.payroll_setup_at = datetime.now(timezone.utc)

        await audit.log_action(
            action="PAYROLL_SETUP_STARTED",
            entity_name="LoanApplication",
            entity_id=str(application.id),
            user_id=application.employee.user_id if application.employee else None,
            role="SYSTEM",
            meta={"application_id": str(application.id), "monthly_emi": float(offer.monthly_emi)},
        )

        try:
            payment_service = PaymentService(self.db)
            mandate = await payment_service.initiate_mandate(
                application_id=application.id,
                employee_id=application.employee_id,
                amount=Decimal(str(offer.monthly_emi)),
            )

            application.payroll_status = "ACTIVE"
            application.payroll_reference_id = mandate.mandate_reference_id
            application.status = LoanApplicationStatus.READY_FOR_DISBURSEMENT
            application.disbursement_status = "READY"

            await audit.log_action(
                action="PAYROLL_SETUP_SUCCESS",
                entity_name="LoanApplication",
                entity_id=str(application.id),
                user_id=application.employee.user_id if application.employee else None,
                role="SYSTEM",
                meta={
                    "application_id": str(application.id),
                    "mandate_id": str(mandate.id),
                    "mandate_reference_id": mandate.mandate_reference_id,
                },
            )

            # Notify Employee and Lender
            notif = NotificationService(self.db)
            if application.employee and getattr(application.employee, "user_id", None):
                try:
                    await notif.notify(
                        user_id=application.employee.user_id,
                        channel=NotificationChannel.IN_APP,
                        template_code="PAYROLL_MANDATE_ACTIVE",
                        title="Payroll Deduction Mandate Active",
                        body=f"Monthly repayment mandate of ₹{offer.monthly_emi:,.2f} is registered. Your loan is now ready for disbursement.",
                    )
                except Exception:
                    pass

            return {"status": "SUCCESS", "mandate_ref": mandate.mandate_reference_id}
        except Exception as e:
            application.payroll_status = "FAILED"
            application.payroll_error = str(e)
            application.status = LoanApplicationStatus.PAYROLL_SETUP_FAILED

            await audit.log_action(
                action="PAYROLL_SETUP_FAILED",
                entity_name="LoanApplication",
                entity_id=str(application.id),
                user_id=application.employee.user_id if application.employee else None,
                role="SYSTEM",
                meta={"application_id": str(application.id), "error": str(e)},
            )
            return {"status": "FAILED", "error": str(e)}

    async def reject_offer(self, offer_id: uuid.UUID, employee_id: uuid.UUID, reason: str | None = None) -> Dict[str, Any]:
        stmt = select(LenderOffer).where(LenderOffer.id == offer_id)
        result = await self.db.execute(stmt)
        offer = result.scalar_one_or_none()

        if not offer:
            raise NotFoundException("Lender offer not found")

        application = await self.application_repo.get_by_id(offer.application_id)
        if not application or application.employee_id != employee_id:
            raise ValidationException("You are not authorized to reject this offer.")

        offer.status = LenderOfferStatus.REJECTED
        application.employee_acceptance_status = "REJECTED"
        application.status = LoanApplicationStatus.EMPLOYEE_REJECTED

        audit = AuditService(self.db)
        await audit.log_action(
            action="EMPLOYEE_REJECTED",
            entity_name="LenderOffer",
            entity_id=str(offer.id),
            user_id=application.employee.user_id if application.employee else None,
            role="EMPLOYEE",
            meta={"application_id": str(application.id), "reason": reason or "Rejected by employee"},
        )

        await self.db.commit()
        return {"status": "EMPLOYEE_REJECTED", "message": "Financing offer rejected successfully."}

    async def disburse_loan(
        self,
        application_id: uuid.UUID,
        lender_id: uuid.UUID,
        approved_amount: Decimal | None = None,
        risk_band: str = "B",
        lender_user_id: uuid.UUID | None = None,
    ) -> Loan:
        """
        Step 8: Gated Disbursement Endpoint.
        Enforces HARD BACKEND GUARDS:
        1. Non-rejection check
        2. HR approval check
        3. Lender offer existence check
        4. Employee acceptance check (CRITICAL GATE)
        5. Accepted terms version match check
        6. Payroll mandate status == 'ACTIVE' check
        7. Idempotency check (prevent duplicate disbursement)
        """
        application = await self.application_repo.get_with_details(application_id)
        if not application:
            raise NotFoundException("Loan application not found")

        # 1. Non-rejection check
        if application.status in (
            LoanApplicationStatus.HR_REJECTED,
            LoanApplicationStatus.EMPLOYEE_REJECTED,
            LoanApplicationStatus.FLAGGED_FRAUD,
            LoanApplicationStatus.WITHDRAWN,
        ):
            raise ValidationException(f"Cannot disburse an application in status '{application.status}'")

        # 2. Idempotency check (prevent duplicate disbursement)
        if application.status == LoanApplicationStatus.DISBURSED or application.disbursement_status == "DISBURSED":
            existing_loan = await self.loan_repo.get_by_application_id(application_id)
            if existing_loan:
                return existing_loan
            raise ValidationException("This loan has already been disbursed.")

        # 3. HR approval check
        if application.hr_decision != "APPROVED" and application.status not in (
            LoanApplicationStatus.HR_APPROVED,
            LoanApplicationStatus.READY_FOR_DISBURSEMENT,
            LoanApplicationStatus.APPROVED,
        ):
            raise ValidationException("HR approval is required before loan disbursement.")

        # 4. Lender offer existence check
        stmt_offer = select(LenderOffer).where(LenderOffer.application_id == application_id).order_by(LenderOffer.offer_version.desc())
        res_offer = await self.db.execute(stmt_offer)
        offer = res_offer.scalars().first()
        if not offer:
            raise ValidationException("No lender financing offer found for this application.")

        # 5. HARD GATE: Employee acceptance check
        if application.employee_acceptance_status != "ACCEPTED" or offer.status != LenderOfferStatus.ACCEPTED:
            raise ValidationException(
                "Employee acceptance required. Money cannot be disbursed before the borrower explicitly accepts the offer."
            )

        # 6. HARD GATE: Terms version match check
        if application.accepted_offer_version != offer.offer_version:
            raise ValidationException(
                "Accepted terms version does not match latest lender offer. Employee must accept current offer version."
            )

        # 7. MANDATE-FIRST HARD GUARDS (CRITICAL INVARIANT)
        stmt_mandate = select(PayrollDeductionMandate).where(
            PayrollDeductionMandate.application_id == application_id
        )
        res_mandate = await self.db.execute(stmt_mandate)
        mandate = res_mandate.scalar_one_or_none()

        if not mandate:
            raise ValidationException(
                "DISBURSEMENT BLOCKED: No payroll deduction mandate exists for this application."
            )

        if not mandate.is_signed_by_employee:
            raise ValidationException(
                "DISBURSEMENT BLOCKED: Employee has NOT signed the payroll deduction mandate. Borrower consent signature is required."
            )

        if not mandate.is_verified_by_employer or mandate.status != MandateStatus.VERIFIED_BY_EMPLOYER:
            raise ValidationException(
                "DISBURSEMENT BLOCKED: Employer HR has NOT verified this mandate in their payroll system. "
                "Disbursement can only occur after employer payroll confirmation."
            )

        # Money calculation
        principal = Decimal(str(approved_amount if approved_amount is not None else offer.offered_amount))
        annual_rate_pct = Decimal(str(offer.annual_interest_rate_pct))
        proc_fee = Decimal(str(offer.processing_fee))
        disbursed_amount = (principal - proc_fee).quantize(Decimal("0.01"))

        audit = AuditService(self.db)
        await audit.log_action(
            action="DISBURSEMENT_STARTED",
            entity_name="LoanApplication",
            entity_id=str(application.id),
            user_id=lender_user_id,
            role="LENDER",
            meta={"application_id": str(application.id), "amount": float(disbursed_amount)},
        )

        employee = await self.employee_repo.get_by_id(application.employee_id)
        emp_name = employee.full_name if employee else "Employee"
        emp_acct = getattr(employee, "bank_account_number", None) if employee else None
        emp_ifsc = getattr(employee, "ifsc_code", None) if employee else "HDFC0001234"

        try:
            # Trigger Instant Bank Payout (IMPS / Escrow Direct Transfer)
            payout_res = await InstantPayoutService.trigger_instant_payout(
                employee_name=emp_name,
                account_number=emp_acct,
                ifsc_code=emp_ifsc,
                amount=disbursed_amount,
                loan_ref=str(application.id),
            )

            utr_ref = payout_res.get("utr_number", f"DISB-{uuid.uuid4().hex[:12].upper()}")

            # Create or update active Loan
            existing_loan = await self.loan_repo.get_by_application_id(application.id)
            if not existing_loan:
                loan = await self.loan_repo.create(
                    application_id=application.id,
                    employee_id=application.employee_id,
                    lender_id=lender_id,
                    principal_amount=principal,
                    interest_rate_pct=annual_rate_pct,
                    tenure_months=offer.tenure_months,
                    processing_fee=proc_fee,
                    disbursed_amount=disbursed_amount,
                    disbursed_at=datetime.now(timezone.utc),
                    outstanding_principal=principal,
                    status=LoanStatus.ACTIVE,
                )
                # Generate EMI Schedule
                schedule = generate_amortization_schedule(
                    principal=principal,
                    annual_rate_pct=annual_rate_pct,
                    tenure_months=offer.tenure_months,
                    first_due_date=date.today() + timedelta(days=30),
                )
                for installment in schedule:
                    await self.emi_repo.create(loan_id=loan.id, status=EMIStatus.UPCOMING, **installment)
            else:
                loan = existing_loan
                loan.status = LoanStatus.ACTIVE
                loan.disbursed_at = datetime.now(timezone.utc)
                loan.disbursed_amount = disbursed_amount

            # Record Transaction
            await self.txn_repo.create(
                employee_id=application.employee_id,
                loan_id=loan.id,
                transaction_type=TransactionType.DISBURSEMENT,
                amount=disbursed_amount,
                status=TransactionStatus.SUCCESS,
                reference_id=utr_ref,
                meta=payout_res,
            )

            # Update Application State
            application.status = LoanApplicationStatus.DISBURSED
            application.disbursement_status = "DISBURSED"
            application.disbursed_at = datetime.now(timezone.utc)
            application.disbursement_amount = float(disbursed_amount)
            application.disbursement_reference_id = utr_ref
            application.disbursement_error = None

            # Audit Log: DISBURSEMENT_SUCCESS
            await audit.log_action(
                action="DISBURSEMENT_SUCCESS",
                entity_name="LoanApplication",
                entity_id=str(application.id),
                user_id=lender_user_id,
                role="LENDER",
                meta={"application_id": str(application.id), "loan_id": str(loan.id), "utr_number": utr_ref, "amount": float(disbursed_amount)},
            )

            # Send Notification to Employee
            if employee and getattr(employee, "user_id", None):
                try:
                    notif_service = NotificationService(self.db)
                    await notif_service.notify(
                        user_id=employee.user_id,
                        channel=NotificationChannel.IN_APP,
                        template_code="LOAN_DISBURSED",
                        title="Loan Disbursed Instantly!",
                        body=f"₹{disbursed_amount:,.2f} has been transferred to your account via IMPS (Ref UTR: {utr_ref}).",
                    )
                except Exception:
                    pass

            await self.db.commit()
            await self.db.refresh(loan)
            return loan

        except Exception as e:
            application.disbursement_status = "FAILED"
            application.disbursement_error = str(e)
            application.status = LoanApplicationStatus.DISBURSEMENT_FAILED

            await audit.log_action(
                action="DISBURSEMENT_FAILED",
                entity_name="LoanApplication",
                entity_id=str(application.id),
                user_id=lender_user_id,
                role="LENDER",
                meta={"application_id": str(application.id), "error": str(e)},
            )
            await self.db.commit()
            raise ValidationException(f"Disbursement failed: {e}")

    async def pay_emi(self, emi_id: uuid.UUID, amount: Decimal, payment_gateway_ref: str | None = None):
        emi = await self.emi_repo.get_by_id(emi_id)
        if not emi:
            raise NotFoundException("EMI installment not found")
        if emi.status == EMIStatus.PAID:
            raise ValidationException("This EMI installment is already fully paid")

        emi.amount_paid = (emi.amount_paid or Decimal(0)) + amount
        if emi.amount_paid >= emi.emi_amount:
            emi.status = EMIStatus.PAID
            emi.paid_at = datetime.now(timezone.utc)
        else:
            emi.status = EMIStatus.PARTIALLY_PAID

        loan = await self.loan_repo.get_by_id(emi.loan_id)
        loan.outstanding_principal = max(Decimal(0), loan.outstanding_principal - emi.principal_component)
        if loan.outstanding_principal <= 0:
            loan.status = LoanStatus.CLOSED
            loan.closed_at = datetime.now(timezone.utc)

        await self.txn_repo.create(
            employee_id=loan.employee_id,
            loan_id=loan.id,
            emi_id=emi.id,
            transaction_type=TransactionType.EMI_PAYMENT,
            amount=amount,
            status=TransactionStatus.SUCCESS,
            reference_id=f"EMI-{uuid.uuid4().hex[:12].upper()}",
            payment_gateway_ref=payment_gateway_ref,
        )

        await self.db.commit()
        await self.db.refresh(emi)
        return emi

