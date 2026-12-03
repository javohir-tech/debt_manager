from decimal import Decimal

from fastapi import APIRouter, Depends
from sqlalchemy import case, func, select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Debt, User
from app.schemas import Currency, CurrencySummary, Monitoring
from app.security import get_current_user

router = APIRouter(prefix="/api/monitoring", tags=["Monitoring"])


@router.get("/", response_model=Monitoring)
def monitoring(currency: Currency | None = None, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    query = select(
        Debt.currency,
        func.sum(case((Debt.debt_type == "owed_to", Debt.amount), else_=0)),
        func.sum(case((Debt.debt_type == "owed_by", Debt.amount), else_=0)),
    ).where(Debt.user_id == user.id, Debt.is_paid.is_(False))
    if currency is not None:
        query = query.where(Debt.currency == currency)
    rows = db.execute(query.group_by(Debt.currency).order_by(Debt.currency)).all()
    totals = [CurrencySummary(currency=code, total_owed_to=given, total_owed_by=taken, balance=given-taken)
              for code, given, taken in rows]
    if not totals:
        totals = [CurrencySummary(currency=currency or user.currency, total_owed_to=Decimal("0.00"),
                                  total_owed_by=Decimal("0.00"), balance=Decimal("0.00"))]
    return Monitoring(preferred_currency=user.currency, totals=totals)
