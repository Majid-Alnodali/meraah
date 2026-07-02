"""محرك المحاكاة — Monte Carlo. NumPy فقط. لا يعرف Claude إطلاقاً.

الفكرة: بدل رقم واحد قاطع، نشغّل آلاف السيناريوهات المحتملة للمستقبل،
كل سيناريو يختلف بتقلّب عشوائي بسيط في الدخل والمصروف، ونرجّع مصفوفة
الأرصدة الشهرية لكل سيناريو. طبقة الإحصاء (statistics.py) تحوّلها لأرقام مفهومة.
"""

import numpy as np

from engine.financial_state import FinancialState, Decision


def simulate(
    state: FinancialState,
    decision: Decision,
    n_scenarios: int = 10000,
    horizon_months: int = 60,
    income_volatility: float = 0.05,   # تقلّب الدخل كنسبة من الراتب (مكافآت/خصومات)
    spending_volatility: float = 0.10, # تقلّب المصروف كنسبة منه (طوارئ/شهر عادي)
    seed: int | None = None,
) -> np.ndarray:
    """يرجّع مصفوفة الأرصدة الشهرية بأبعاد (n_scenarios, horizon_months).

    balances[i, m] = رصيد المستخدم آخر الشهر m في السيناريو i.
    """
    rng = np.random.default_rng(seed)  # مولّد عشوائي قابل للتكرار عبر seed

    shape = (n_scenarios, horizon_months)

    # 1) الدخل: الراتب الأساسي + تقلّب عشوائي (طبيعي حول الراتب).
    income = rng.normal(
        loc=state.monthly_income,
        scale=state.monthly_income * income_volatility,
        size=shape,
    )

    # 2) المصروف: المتوسط + تقلّب عشوائي، ولا يقل عن صفر.
    spending = rng.normal(
        loc=state.avg_monthly_spending,
        scale=state.avg_monthly_spending * spending_volatility,
        size=shape,
    )
    spending = np.clip(spending, 0, None)

    # 3) الالتزامات الثابتة لكل شهر (متجه طول الأفق الزمني).
    months = np.arange(horizon_months)                 # [0, 1, ..., horizon-1]
    obligations = np.full(horizon_months, state.fixed_obligations, dtype=float)

    # أقساط القروض القديمة: كل قرض يُدفع فقط ضمن أشهره المتبقية.
    for debt in state.existing_debts:
        obligations += np.where(months < debt.months_remaining, debt.monthly_payment, 0.0)

    # قسط القرار الجديد المقترح: يُدفع فقط خلال مدة القرض.
    obligations += np.where(months < decision.months, decision.monthly_payment, 0.0)

    # 4) صافي التدفق الشهري لكل سيناريو = دخل - مصروف - التزامات.
    #    obligations شكلها (horizon,) وتُبثّ تلقائياً على كل السيناريوهات.
    net = income - spending - obligations

    # 5) الرصيد التراكمي: المدخرات الحالية + مجموع التدفقات حتى كل شهر.
    balances = state.current_savings + np.cumsum(net, axis=1)

    return balances
