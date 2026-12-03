from datetime import datetime, timedelta

import pytest

from tests.conftest import login_user


def create(client, headers, data):
    result = client.post("/api/debts/", headers=headers, json=data)
    assert result.status_code == 201, result.text
    return result.json()


def test_debt_crud(client, headers, debt_data):
    debt = create(client, headers, debt_data)
    url = f"/api/debts/{debt['id']}/"
    assert debt["amount"] == "100.50"
    assert client.get(url, headers=headers).status_code == 200
    patched = client.patch(url, headers=headers, json={"amount": "150.75", "is_paid": True})
    assert patched.status_code == 200
    assert patched.json()["amount"] == "150.75"
    assert patched.json()["is_paid"] is True
    replaced = client.put(url, headers=headers, json={**debt_data, "debt_type": "owed_by"})
    assert replaced.status_code == 200
    assert replaced.json()["debt_type"] == "owed_by"
    assert replaced.json()["is_paid"] is False
    assert client.delete(url, headers=headers).status_code == 204
    assert client.get(url, headers=headers).status_code == 404
    assert client.get("/api/debts/", headers=headers).json() == []


def test_filters_and_individuals(client, headers, debt_data):
    create(client, headers, debt_data)
    create(client, headers, {**debt_data, "debt_type": "owed_by", "amount": "30"})
    create(client, headers, {**debt_data, "currency": "USD", "amount": "20"})
    create(client, headers, {**debt_data, "person_name": "Boshqa odam", "is_paid": True})
    assert len(client.get("/api/debts/?debt_type=owed_to", headers=headers).json()) == 3
    assert len(client.get("/api/debts/?debt_type=owed_by", headers=headers).json()) == 1
    result = client.get("/api/debts/", headers=headers, params={"debt_type": "individual", "person_name": "Vali Aliyev"})
    assert result.status_code == 200
    groups = {row["currency"]: row for row in result.json()}
    assert groups["UZS"]["balance"] == "70.50"
    assert groups["UZS"]["debt_count"] == 2
    assert groups["USD"]["balance"] == "20.00"
    assert len(client.get("/api/debts/?currency=USD&is_paid=false", headers=headers).json()) == 1
    assert client.get("/api/debts/?debt_type=wrong", headers=headers).status_code == 422


def test_user_isolation(client, headers, debt_data):
    debt = create(client, headers, debt_data)
    other = login_user(client, "other")
    assert client.get("/api/debts/", headers=other).json() == []
    assert client.get("/api/debts/?debt_type=individual", headers=other).json() == []
    assert client.get("/api/debts/reminders/", headers=other).json() == []
    assert client.get("/api/monitoring/", headers=other).json()["totals"][0]["balance"] == "0.00"
    url = f"/api/debts/{debt['id']}/"
    assert client.get(url, headers=other).status_code == 404
    assert client.patch(url, headers=other, json={"amount": "1"}).status_code == 404
    assert client.put(url, headers=other, json=debt_data).status_code == 404
    assert client.delete(url, headers=other).status_code == 404


@pytest.mark.parametrize("change", [
    {"amount": "0"}, {"amount": "-1"}, {"amount": "1.001"}, {"amount": "NaN"},
    {"person_name": "  "}, {"debt_type": "individual"}, {"currency": "BAD"},
    {"due_at": "2025-01-01T00:00:00Z"}, {"borrowed_at": "2026-01-01T10:00:00"},
    {"reminder_at": "2027-01-01T00:00:00Z"}, {"user_id": 99},
])
def test_invalid_debt(client, headers, debt_data, change):
    assert client.post("/api/debts/", headers=headers, json={**debt_data, **change}).status_code == 422


def test_patch_validates_combined_dates(client, headers, debt_data):
    debt = create(client, headers, debt_data)
    url = f"/api/debts/{debt['id']}/"
    for data in ({"borrowed_at": "2027-01-01T00:00:00Z"}, {"amount": None}, {"due_at": None}):
        assert client.patch(url, headers=headers, json=data).status_code == 422
    assert client.get(url, headers=headers).json()["amount"] == "100.50"


def test_defaults_and_reminders(client, headers, debt_data):
    client.patch("/api/settings/", headers=headers, json={"currency": "USD", "reminder_minutes": 60})
    debt_data.pop("currency")
    debt = create(client, headers, debt_data)
    assert debt["currency"] == "USD"
    assert datetime.fromisoformat(debt["due_at"]) - datetime.fromisoformat(debt["reminder_at"]) == timedelta(hours=1)
    disabled = create(client, headers, {**debt_data, "reminder_at": None})
    create(client, headers, {**debt_data, "is_paid": True})
    create(client, headers, {**debt_data, "due_at": "2099-01-01T00:00:00Z", "reminder_at": "2098-12-31T00:00:00Z"})
    reminders = client.get("/api/debts/reminders/", headers=headers)
    assert reminders.status_code == 200
    assert [row["id"] for row in reminders.json()] == [debt["id"]]
    url = f"/api/debts/{debt['id']}/"
    moved = client.patch(url, headers=headers, json={"due_at": "2026-02-01T10:00:00+05:00"}).json()
    assert datetime.fromisoformat(moved["due_at"]) - datetime.fromisoformat(moved["reminder_at"]) == timedelta(hours=1)
    assert client.patch(url, headers=headers, json={"reminder_at": None}).json()["reminder_at"] is None
    assert client.get("/api/debts/reminders/", headers=headers).json() == []
    assert disabled["reminder_at"] is None
