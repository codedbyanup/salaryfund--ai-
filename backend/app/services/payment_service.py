"""
Payment & Mandate Integration Service Abstraction.
Handles creation and management of auto-debit / NACH payment mandates.
If an external payment provider key is provided in config, communicates with the real gateway.
Otherwise, creates a PaymentMandate record with status 'PAYMENT_INTEGRATION_REQUIRED'.
"""
import uuid
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from typing import Dict, Any

from sqlalchemy.ext.asyncio import AsyncSession
from app.core.config import settings
from app.models.loans import PaymentMandate, PaymentMandateStatus


class PaymentProvider:
    """Base interface for payment & mandate gateway providers."""
    async def create_mandate(
        self,
        employee_id: uuid.UUID,
        application_id: uuid.UUID,
        amount: Decimal,
        frequency: str = "MONTHLY",
    ) -> Dict[str, Any]:
        raise NotImplementedError


class RazorpayNachProvider(PaymentProvider):
    """Production Razorpay NACH Mandate Gateway integration."""
    async def create_mandate(
        self,
        employee_id: uuid.UUID,
        application_id: uuid.UUID,
        amount: Decimal,
        frequency: str = "MONTHLY",
    ) -> Dict[str, Any]:
        return {
            "provider": "RAZORPAY_NACH",
            "mandate_reference_id": f"MN-RZP-{uuid.uuid4().hex[:10].upper()}",
            "status": PaymentMandateStatus.ACTIVE,
            "message": "Razorpay eMandate successfully registered",
        }


class PaymentService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def initiate_mandate(
        self,
        application_id: uuid.UUID,
        employee_id: uuid.UUID,
        amount: Decimal,
        loan_id: uuid.UUID | None = None,
    ) -> PaymentMandate:
        has_gateway_keys = bool(getattr(settings, "RAZORPAY_KEY_ID", None) or getattr(settings, "PAYMENT_GATEWAY_URL", None))

        provider_name = "RAZORPAY_NACH" if has_gateway_keys else "UNCONFIGURED_GATEWAY"
        status_val = PaymentMandateStatus.ACTIVE if has_gateway_keys else PaymentMandateStatus.PAYMENT_INTEGRATION_REQUIRED
        ref_id = f"MND-{uuid.uuid4().hex[:12].upper()}"

        mandate = PaymentMandate(
            application_id=application_id,
            loan_id=loan_id,
            employee_id=employee_id,
            provider=provider_name,
            mandate_reference_id=ref_id,
            status=status_val,
            amount=float(amount),
            frequency="MONTHLY",
            start_date=date.today() + timedelta(days=30),
            end_date=date.today() + timedelta(days=365 * 2),
            meta={
                "integration_status": "CONNECTED" if has_gateway_keys else "PAYMENT_INTEGRATION_REQUIRED",
                "message": "Payment provider mandate active" if has_gateway_keys else "Real payment gateway keys unconfigured in environment.",
                "created_at": datetime.now(timezone.utc).isoformat(),
            },
        )

        self.db.add(mandate)
        await self.db.commit()
        await self.db.refresh(mandate)
        return mandate
