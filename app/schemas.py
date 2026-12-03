from datetime import datetime, timezone
from decimal import Decimal
from typing import Annotated, Literal

from pydantic import (
    AwareDatetime, BaseModel, ConfigDict, Field, StringConstraints, model_validator,
)

Currency = Literal["UZS", "USD", "EUR", "RUB"]
DebtType = Literal["owed_to", "owed_by"]
PersonName = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=150)]
Money = Annotated[Decimal, Field(gt=0, max_digits=18, decimal_places=2)]


class InputModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class UserCreate(InputModel):
    username: Annotated[str, StringConstraints(to_lower=True, strip_whitespace=True, pattern=r"^[a-zA-Z0-9_]{3,50}$")]
    full_name: PersonName
    password: str = Field(min_length=8, max_length=128)


class UserRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    username: str
    full_name: str


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


class ProfileSettings(InputModel):
    model_config = ConfigDict(from_attributes=True, extra="forbid")
    currency: Currency
    reminder_minutes: int = Field(ge=0, le=525600)


class SettingsUpdate(InputModel):
    currency: Currency | None = None
    reminder_minutes: int | None = Field(default=None, ge=0, le=525600)

    @model_validator(mode="after")
    def reject_null(self):
        if any(getattr(self, name) is None for name in self.model_fields_set):
            raise ValueError("Sozlamalar null bo'lishi mumkin emas")
        return self


class DebtCreate(InputModel):
    debt_type: DebtType
    person_name: PersonName
    amount: Money
    currency: Currency | None = None
    description: str = Field(default="", max_length=1000)
    borrowed_at: AwareDatetime
    due_at: AwareDatetime
    reminder_at: AwareDatetime | None = None
    is_paid: bool = False

    @model_validator(mode="after")
    def check_dates(self):
        if self.due_at < self.borrowed_at:
            raise ValueError("Qaytarish vaqti qarz olish vaqtidan oldin bo'lmasin")
        if self.reminder_at is not None and self.reminder_at > self.due_at:
            raise ValueError("Eslatma vaqti qaytarish vaqtidan keyin bo'lmasin")
        self.borrowed_at = self.borrowed_at.astimezone(timezone.utc)
        self.due_at = self.due_at.astimezone(timezone.utc)
        if self.reminder_at is not None:
            self.reminder_at = self.reminder_at.astimezone(timezone.utc)
        return self


class DebtUpdate(InputModel):
    debt_type: DebtType | None = None
    person_name: PersonName | None = None
    amount: Money | None = None
    currency: Currency | None = None
    description: str | None = Field(default=None, max_length=1000)
    borrowed_at: AwareDatetime | None = None
    due_at: AwareDatetime | None = None
    reminder_at: AwareDatetime | None = None
    is_paid: bool | None = None

    @model_validator(mode="after")
    def reject_null(self):
        for name in self.model_fields_set - {"reminder_at"}:
            if getattr(self, name) is None:
                raise ValueError(f"{name} null bo'lishi mumkin emas")
        return self


class DebtRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    debt_type: DebtType
    person_name: str
    amount: Decimal
    currency: Currency
    description: str
    borrowed_at: datetime
    due_at: datetime
    reminder_at: datetime | None
    is_paid: bool
    created_at: datetime


class CurrencySummary(BaseModel):
    currency: Currency
    total_owed_to: Decimal
    total_owed_by: Decimal
    balance: Decimal


class IndividualSummary(CurrencySummary):
    person_name: str
    debt_count: int


class Monitoring(BaseModel):
    preferred_currency: Currency
    totals: list[CurrencySummary]
