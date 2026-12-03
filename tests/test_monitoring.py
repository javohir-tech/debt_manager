from tests.test_debts import create


def test_monitoring_currency_totals_and_paid_debts(client, headers, debt_data):
    for data in [debt_data, {**debt_data, "amount": "40.25", "debt_type": "owed_by"},
                 {**debt_data, "amount": "20.10", "currency": "USD"},
                 {**debt_data, "amount": "999", "is_paid": True}]:
        create(client, headers, data)
    result = client.get("/api/monitoring/", headers=headers)
    assert result.status_code == 200
    totals = {row["currency"]: row for row in result.json()["totals"]}
    assert totals["UZS"] == {"currency": "UZS", "total_owed_to": "100.50", "total_owed_by": "40.25", "balance": "60.25"}
    assert totals["USD"]["balance"] == "20.10"
    assert len(client.get("/api/monitoring/?currency=USD", headers=headers).json()["totals"]) == 1
    assert client.get("/api/monitoring/?currency=EUR", headers=headers).json()["totals"][0]["balance"] == "0.00"


def test_empty_and_negative_balance(client, headers, debt_data):
    assert client.get("/api/monitoring/", headers=headers).json()["totals"][0]["balance"] == "0.00"
    create(client, headers, {**debt_data, "debt_type": "owed_by"})
    assert client.get("/api/monitoring/", headers=headers).json()["totals"][0]["balance"] == "-100.50"
