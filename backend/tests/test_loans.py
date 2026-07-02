"""اختبار حساب قسط القرض — منطق مالي، يعيش في المحرك لا عند Claude."""

from engine.loans import monthly_payment


def test_zero_rate_is_amount_over_months():
    # بدون فائدة: القسط = المبلغ / عدد الأشهر
    assert monthly_payment(80000, 60, annual_rate=0.0) == 1333.33


def test_positive_rate_costs_more_than_principal():
    # مع فائدة، مجموع الأقساط أكبر من المبلغ الأصلي
    m = monthly_payment(80000, 60, annual_rate=0.05)
    assert m * 60 > 80000
    assert m > 1333.33
