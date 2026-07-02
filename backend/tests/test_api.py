"""اختبارات الـ API — طبقة المحرك فقط (بدون Claude، بدون إنترنت)."""

from fastapi.testclient import TestClient

from api.main import app

client = TestClient(app)


def test_get_state_returns_user_financials():
    r = client.get("/api/state")
    assert r.status_code == 200
    data = r.json()
    for key in ("monthly_income", "fixed_obligations", "avg_monthly_spending",
                "current_savings", "existing_debts"):
        assert key in data


def test_simulate_returns_data_contract():
    payload = {
        "decision": {"type": "car_loan", "amount": 80000,
                     "months": 60, "monthly_payment": 1450}
    }
    r = client.post("/api/simulate", json=payload)
    assert r.status_code == 200
    contract = r.json()
    assert 0.0 <= contract["safety_probability"] <= 1.0
    assert len(contract["median_balance_by_year"]) == 5
    assert "monthly_free_cash_after" in contract


def test_simulate_accepts_custom_state():
    """يمكن تمرير حالة مالية مخصّصة بدل الافتراضية."""
    payload = {
        "state": {"monthly_income": 20000, "fixed_obligations": 2000,
                  "avg_monthly_spending": 4000, "current_savings": 50000,
                  "existing_debts": []},
        "decision": {"type": "loan", "amount": 10000,
                     "months": 12, "monthly_payment": 900},
    }
    r = client.post("/api/simulate", json=payload)
    assert r.status_code == 200
    # فائض كبير → أمان مرتفع
    assert r.json()["safety_probability"] > 0.9
