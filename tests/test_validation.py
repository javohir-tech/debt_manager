from datetime import timedelta

import pytest
from pydantic import ValidationError

from app.schemas import DebtCreate
from app.security import password_hash


def test_password_is_hashed():
    encoded = password_hash.hash("my-password-123")
    assert encoded != "my-password-123"
    assert password_hash.verify("my-password-123", encoded)
    assert not password_hash.verify("wrong-password", encoded)


def test_debt_dates_are_normalized_to_utc(debt_data):
    data = DebtCreate.model_validate(debt_data)
    assert data.borrowed_at.utcoffset() == timedelta(0)
    assert data.borrowed_at.hour == 5


def test_date_comparison_uses_timezone(debt_data):
    with pytest.raises(ValidationError):
        DebtCreate.model_validate({**debt_data, "borrowed_at": "2026-01-01T10:00:00Z", "due_at": "2026-01-01T12:00:00+05:00"})
