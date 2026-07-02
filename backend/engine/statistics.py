"""تحويل مصفوفة الأرصدة إلى عقد بيانات مفهوم — المخرج الوحيد لطبقة السرد.

المحرك يرجّع أرقاماً فقط. Claude يستهلك هذا العقد ولا يحسب شيئاً بنفسه.
"""

import numpy as np

from engine.financial_state import FinancialState, Decision


def _free_cash_after(state: FinancialState, decision: Decision) -> float:
    """المتبقي شهرياً فور اتخاذ القرار (بالمتوسط، دون تقلّب).

    دخل - التزامات ثابتة - متوسط مصروف - أقساط القروض القديمة الحالية - القسط الجديد.
    """
    existing_now = sum(d.monthly_payment for d in state.existing_debts)
    return (state.monthly_income
            - state.fixed_obligations
            - state.avg_monthly_spending
            - existing_now
            - decision.monthly_payment)


def summarize(
    balances: np.ndarray,
    state: FinancialState,
    decision: Decision,
    safety_floor: float = 0.0,
) -> dict:
    """يبني عقد البيانات من مصفوفة الأرصدة (n_scenarios, horizon_months)."""
    n_scenarios, horizon_months = balances.shape

    # نسبة الأمان: نسبة السيناريوهات التي لم يهبط رصيدها تحت حد الأمان أبداً.
    min_per_scenario = balances.min(axis=1)
    safety_probability = float(np.mean(min_per_scenario >= safety_floor))

    # مؤشرات آخر كل سنة (الشهر 11، 23، 35...) ضمن الأفق الزمني.
    year_end_idx = np.arange(11, horizon_months, 12)

    # الوسيط والشريحة العاشرة (أسوأ 10%) لكل نهاية سنة.
    median_by_year = np.median(balances[:, year_end_idx], axis=0)
    p10_by_year = np.percentile(balances[:, year_end_idx], 10, axis=0)

    # أول شهر عجز: أول شهر يهبط فيه مسار أسوأ 10% تحت حد الأمان (1-based).
    p10_per_month = np.percentile(balances, 10, axis=0)
    deficit_months = np.where(p10_per_month < safety_floor)[0]
    first_deficit_month = int(deficit_months[0] + 1) if deficit_months.size else None

    return {
        "safety_probability": round(safety_probability, 2),
        "starting_balance": int(round(state.current_savings)),   # نقطة "الآن" للرسم
        "median_balance_by_year": [int(round(x)) for x in median_by_year],
        "worst_case_p10_by_year": [int(round(x)) for x in p10_by_year],
        "first_deficit_month": first_deficit_month,
        "monthly_free_cash_after": round(_free_cash_after(state, decision), 2),
        "decision_summary": {
            "type": decision.type,
            "amount": decision.amount,
            "monthly_payment": decision.monthly_payment,
        },
    }
