from tests.conftest import login_user


def test_settings_get_put_patch(client, headers):
    assert client.get("/api/settings/", headers=headers).json() == {"currency": "UZS", "reminder_minutes": 1440}
    result = client.put("/api/settings/", headers=headers, json={"currency": "USD", "reminder_minutes": 60})
    assert result.status_code == 200
    assert result.json() == {"currency": "USD", "reminder_minutes": 60}
    result = client.patch("/api/settings/", headers=headers, json={"reminder_minutes": 30})
    assert result.status_code == 200
    assert result.json() == {"currency": "USD", "reminder_minutes": 30}
    assert client.get("/api/settings/", headers=login_user(client, "other")).json()["currency"] == "UZS"


def test_invalid_settings(client, headers):
    for data in ({"currency": "BAD"}, {"currency": None}, {"reminder_minutes": -1}):
        assert client.patch("/api/settings/", headers=headers, json=data).status_code == 422
