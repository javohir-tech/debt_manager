from datetime import datetime, timedelta, timezone
from decimal import Decimal
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query, Response
from pydantic import ValidationError
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Debt, User
from app.schemas import Currency, DebtCreate, DebtRead, DebtUpdate, IndividualSummary
from app.security import get_current_user

router = APIRouter(prefix="/api/debts", tags=["Qarzlar"])


def find_debt(debt_id: int, db: Session, user: User) -> Debt:
    debt = db.scalar(select(Debt).where(Debt.id == debt_id, Debt.user_id == user.id))
    if debt is None:
        raise HTTPException(status_code=404, detail="Qarz topilmadi")
    return debt


def prepare_debt(data: DebtCreate, user: User) -> dict:
    values = data.model_dump()
    values["currency"] = data.currency or user.currency
    if "reminder_at" not in data.model_fields_set:
        values["reminder_at"] = data.due_at - timedelta(minutes=user.reminder_minutes)
    return values


@router.post("/", response_model=DebtRead, status_code=201)
def create_debt(data: DebtCreate, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    debt = Debt(user_id=user.id, **prepare_debt(data, user))
    db.add(debt)
    db.commit()
    db.refresh(debt)
    return debt


@router.get("/", response_model=list[DebtRead] | list[IndividualSummary])
def list_debts(
    debt_type: Literal["owed_to", "owed_by", "individual"] | None = None,
    person_name: str | None = Query(default=None, min_length=1, max_length=150),
    currency: Currency | None = None,
    is_paid: bool | None = None,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    query = select(Debt).where(Debt.user_id == user.id)
    if debt_type in ("owed_to", "owed_by"):
        query = query.where(Debt.debt_type == debt_type)
    if person_name is not None:
        query = query.where(Debt.person_name == person_name.strip())
    if currency is not None:
        query = query.where(Debt.currency == currency)
    if is_paid is not None:
        query = query.where(Debt.is_paid == is_paid)
    debts = db.scalars(query.order_by(Debt.borrowed_at.desc(), Debt.id.desc())).all()
    if debt_type != "individual":
        return debts

    # Bir odamning turli valyutadagi qarzlari alohida hisoblanadi.
    groups = {}
    for debt in debts:
        key = (debt.person_name, debt.currency)
        if key not in groups:
            groups[key] = IndividualSummary(
                person_name=debt.person_name, currency=debt.currency, debt_count=0,
                total_owed_to=Decimal("0.00"), total_owed_by=Decimal("0.00"), balance=Decimal("0.00"),
            )
        group = groups[key]
        group.debt_count += 1
        if not debt.is_paid:
            if debt.debt_type == "owed_to":
                group.total_owed_to += debt.amount
            else:
                group.total_owed_by += debt.amount
        group.balance = group.total_owed_to - group.total_owed_by
    return [groups[key] for key in sorted(groups)]


@router.get("/reminders/", response_model=list[DebtRead])
def due_reminders(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return db.scalars(
        select(Debt).where(
            Debt.user_id == user.id, Debt.is_paid.is_(False),
            Debt.reminder_at <= datetime.now(timezone.utc),
        ).order_by(Debt.reminder_at, Debt.id)
    ).all()


@router.get("/{debt_id}/", response_model=DebtRead)
def get_debt(debt_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return find_debt(debt_id, db, user)


@router.put("/{debt_id}/", response_model=DebtRead)
def replace_debt(debt_id: int, data: DebtCreate, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    debt = find_debt(debt_id, db, user)
    for name, value in prepare_debt(data, user).items():
        setattr(debt, name, value)
    db.commit()
    db.refresh(debt)
    return debt


@router.patch("/{debt_id}/", response_model=DebtRead)
def update_debt(debt_id: int, data: DebtUpdate, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    debt = find_debt(debt_id, db, user)
    values = {name: getattr(debt, name) for name in DebtCreate.model_fields}
    # SQLite test bazasi timezone ma'lumotini saqlamaydi; PostgreSQL saqlaydi.
    for name in ("borrowed_at", "due_at", "reminder_at"):
        if values[name] is not None and values[name].tzinfo is None:
            values[name] = values[name].replace(tzinfo=timezone.utc)
    values.update(data.model_dump(exclude_unset=True))
    if "due_at" in data.model_fields_set and "reminder_at" not in data.model_fields_set and debt.reminder_at is not None:
        values["reminder_at"] = data.due_at - timedelta(minutes=user.reminder_minutes)
    try:
        validated = DebtCreate.model_validate(values)
    except ValidationError:
        raise HTTPException(status_code=422, detail="Qarz sanalari yoki qiymatlari noto'g'ri")
    for name, value in validated.model_dump().items():
        setattr(debt, name, value)
    db.commit()
    db.refresh(debt)
    return debt


@router.delete("/{debt_id}/", status_code=204)
def delete_debt(debt_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    debt = find_debt(debt_id, db, user)
    db.delete(debt)
    db.commit()
    return Response(status_code=204)
