"""اختبارات المحرك المالي — تعمل بالكامل بدون إنترنت ولا Claude."""

import numpy as np

from engine.financial_state import FinancialState, Debt, Decision
from engine.monte_carlo import simulate
from engine.statistics import summarize


# حالة نموذجية نعيد استخدامها في اختبارات المحاكاة
def sample_state():
    return FinancialState(
        monthly_income=12000,
        fixed_obligations=3000,
        avg_monthly_spending=5000,
        current_savings=20000,
        existing_debts=[Debt(monthly_payment=1500, months_remaining=24)],
    )


def sample_decision():
    return Decision(type="car_loan", amount=80000, months=60, monthly_payment=1450)


# ---------------------------------------------------------------------------
# 1) نماذج البيانات
# ---------------------------------------------------------------------------

def test_financial_state_holds_values():
    state = FinancialState(
        monthly_income=12000,
        fixed_obligations=3000,
        avg_monthly_spending=5000,
        current_savings=20000,
        existing_debts=[Debt(monthly_payment=1500, months_remaining=24)],
    )
    assert state.monthly_income == 12000
    assert state.existing_debts[0].monthly_payment == 1500
    assert state.existing_debts[0].months_remaining == 24


def test_financial_state_from_dict():
    state = FinancialState.from_dict({
        "monthly_income": 12000,
        "fixed_obligations": 3000,
        "avg_monthly_spending": 5000,
        "current_savings": 20000,
        "existing_debts": [{"monthly_payment": 1500, "months_remaining": 24}],
    })
    assert isinstance(state.existing_debts[0], Debt)
    assert state.existing_debts[0].months_remaining == 24


def test_decision_holds_values():
    d = Decision(type="car_loan", amount=80000, months=60, monthly_payment=1450)
    assert d.type == "car_loan"
    assert d.monthly_payment == 1450


# ---------------------------------------------------------------------------
# 2) منطق المحاكاة — التدفق النقدي (حتمي عند تقلّب = صفر)
# ---------------------------------------------------------------------------

def test_deterministic_cashflow_with_zero_volatility():
    """بدون تقلّب، كل السيناريوهات متطابقة ونعرف الأرقام يدوياً.

    net للأشهر 0..23 (القرض القديم فعّال) = 12000-5000-3000-1500-1450 = 1050
    net للأشهر 24..59 (القرض القديم انتهى)  = 12000-5000-3000-0-1450   = 2550
    الرصيد يبدأ من 20000 ويتراكم شهرياً.
    """
    balances = simulate(
        sample_state(), sample_decision(),
        n_scenarios=100, horizon_months=60,
        income_volatility=0.0, spending_volatility=0.0, seed=1,
    )
    assert balances.shape == (100, 60)
    # كل السيناريوهات متطابقة
    assert np.allclose(balances[0], balances[1])
    assert balances[0, 0] == 21050          # 20000 + 1050
    assert balances[0, 23] == 45200         # 20000 + 1050*24
    assert balances[0, 24] == 47750         # 45200 + 2550
    assert balances[0, 59] == 137000        # 45200 + 2550*36


def test_new_loan_stops_after_its_term():
    """بعد انتهاء القرض الجديد يتوقّف قسطه من التدفق."""
    state = FinancialState(
        monthly_income=10000, fixed_obligations=0,
        avg_monthly_spending=0, current_savings=0, existing_debts=[],
    )
    decision = Decision(type="loan", amount=1200, months=12, monthly_payment=1000)
    balances = simulate(
        state, decision, n_scenarios=10, horizon_months=24,
        income_volatility=0.0, spending_volatility=0.0, seed=1,
    )
    # خلال القرض: 10000-1000 = 9000 شهرياً
    assert balances[0, 0] == 9000
    assert balances[0, 11] == 9000 * 12
    # بعد القرض: 10000 كاملة
    assert balances[0, 12] == 9000 * 12 + 10000


# ---------------------------------------------------------------------------
# 3) الإحصاء وعقد البيانات (المخرج الوحيد لطبقة السرد)
# ---------------------------------------------------------------------------

def test_contract_has_all_required_keys():
    balances = simulate(sample_state(), sample_decision(), n_scenarios=500,
                        horizon_months=60, seed=1)
    contract = summarize(balances, sample_state(), sample_decision())
    for key in ("safety_probability", "median_balance_by_year",
                "worst_case_p10_by_year", "first_deficit_month",
                "monthly_free_cash_after", "decision_summary"):
        assert key in contract


def test_safe_case_probability_is_one_and_no_deficit():
    """فائض كبير + تقلّب صفر → أمان 100% ولا عجز."""
    balances = simulate(sample_state(), sample_decision(), n_scenarios=200,
                        horizon_months=60, income_volatility=0.0,
                        spending_volatility=0.0, seed=1)
    contract = summarize(balances, sample_state(), sample_decision())
    assert contract["safety_probability"] == 1.0
    assert contract["first_deficit_month"] is None
    # سنة لكل 12 شهراً
    assert len(contract["median_balance_by_year"]) == 5
    assert contract["median_balance_by_year"][0] == 32600     # رصيد آخر السنة 1
    assert contract["median_balance_by_year"][-1] == 137000   # رصيد آخر السنة 5


def test_monthly_free_cash_after_is_correct():
    contract = summarize(
        simulate(sample_state(), sample_decision(), n_scenarios=50, seed=1),
        sample_state(), sample_decision(),
    )
    # 12000 - 3000(ثابت) - 5000(مصروف) - 1500(قرض قديم) - 1450(قرض جديد)
    assert contract["monthly_free_cash_after"] == 1050


def test_unsafe_case_flags_deficit():
    """المصروف يأكل الدخل → أمان 0% ويوجد شهر عجز."""
    state = FinancialState(monthly_income=5000, fixed_obligations=3000,
                           avg_monthly_spending=3000, current_savings=1000,
                           existing_debts=[])
    decision = Decision(type="loan", amount=0, months=12, monthly_payment=0)
    balances = simulate(state, decision, n_scenarios=100, horizon_months=60,
                        income_volatility=0.0, spending_volatility=0.0, seed=1)
    contract = summarize(balances, state, decision)
    assert contract["safety_probability"] == 0.0
    assert contract["first_deficit_month"] is not None


def test_contract_includes_starting_balance():
    """يُرفق الرصيد الحالي كنقطة بداية للرسم (نقطة "الآن")."""
    contract = summarize(
        simulate(sample_state(), sample_decision(), n_scenarios=50, seed=1),
        sample_state(), sample_decision(),
    )
    assert contract["starting_balance"] == 20000   # = current_savings


def test_worst_case_never_above_median():
    contract = summarize(
        simulate(sample_state(), sample_decision(), n_scenarios=1000, seed=1),
        sample_state(), sample_decision(),
    )
    for worst, med in zip(contract["worst_case_p10_by_year"],
                          contract["median_balance_by_year"]):
        assert worst <= med
