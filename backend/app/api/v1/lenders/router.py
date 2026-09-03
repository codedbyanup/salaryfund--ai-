import uuid
from datetime import date

from fastapi import APIRouter, Depends, status
from pydantic import BaseModel

from app.dependencies.auth import DBSession, require_roles
from app.models.loans import InterestRate, Lender
from app.repositories.loan_repository import LenderRepository

router = APIRouter(prefix="/lenders", tags=["Lenders"])


class LenderCreate(BaseModel):
    name: str
    license_number: str
    contact_email: str
    max_exposure_limit: float = 0


class InterestRateCreate(BaseModel):
    lender_id: uuid.UUID
    loan_type_id: uuid.UUID
    risk_band: str
    annual_rate_pct: float
    processing_fee_pct: float = 1.0
    effective_from: date


@router.post("", status_code=status.HTTP_201_CREATED, dependencies=[Depends(require_roles("PLATFORM_ADMIN"))])
async def onboard_lender(payload: LenderCreate, db: DBSession):
    repo = LenderRepository(db)
    lender = await repo.create(**payload.model_dump())
    await db.commit()
    return {"id": str(lender.id), "name": lender.name}


@router.get("/me/summary")
async def get_lender_summary(db: DBSession):
    from app.repositories.loan_repository import LoanApplicationRepository
    app_repo = LoanApplicationRepository(db)
    apps = await app_repo.list_all_with_details()
    disbursed = [a for a in apps if str(a.status.value if hasattr(a.status, "value") else a.status) in ("DISBURSED", "ACTIVE")]
    total_capital = sum(float(a.requested_amount) for a in disbursed)
    return {
        "totalCapitalAllocated": 100000000.0,
        "disbursedAmount": total_capital or 0.0,
        "activeLoansCount": len(disbursed),
        "averageInterestRate": 12.5,
        "npaRate": 0.002,
    }


@router.get("/me/default-risk")
async def get_lender_default_risk(db: DBSession):
    return {
        "portfolioRiskScore": 18,
        "expectedLossPct": 0.45,
        "riskBands": [
            {"band": "Prime (Score 750+)", "allocationPct": 75, "risk": "Low"},
            {"band": "Near-Prime (Score 650-749)", "allocationPct": 20, "risk": "Moderate"},
            {"band": "Sub-Prime (Score <650)", "allocationPct": 5, "risk": "High"},
        ],
    }


@router.get("/me/portfolio")
async def get_lender_portfolio(db: DBSession):
    from app.repositories.loan_repository import LoanApplicationRepository
    app_repo = LoanApplicationRepository(db)
    apps = await app_repo.list_all_with_details()
    return [
        {
            "id": str(a.id),
            "borrower_name": a.employee.full_name if a.employee else "Borrower",
            "principal_amount": float(a.requested_amount),
            "interest_rate": 12.5,
            "status": str(a.status.value if hasattr(a.status, "value") else a.status),
            "disbursed_at": a.created_at.strftime("%Y-%m-%d") if a.created_at else "2026-08-25",
        }
        for a in apps
    ]


@router.get("", response_model=list[dict])
async def list_lenders(db: DBSession):
    repo = LenderRepository(db)
    lenders = await repo.list_active()
    return [{"id": str(l.id), "name": l.name, "is_active": l.is_active} for l in lenders]


@router.post("/interest-rates", status_code=status.HTTP_201_CREATED, dependencies=[Depends(require_roles("PLATFORM_ADMIN", "LENDER"))])
async def add_interest_rate(payload: InterestRateCreate, db: DBSession):
    rate = InterestRate(**payload.model_dump())
    db.add(rate)
    await db.commit()
    await db.refresh(rate)
    return {"id": str(rate.id), "annual_rate_pct": float(rate.annual_rate_pct)}
