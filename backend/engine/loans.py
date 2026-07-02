"""حساب قسط القرض الشهري — صيغة الإطفاء القياسية. منطق مالي داخل المحرك."""

# نسبة الربح السنوية الافتراضية للتمويل الاستهلاكي (واقعية لبنك سعودي).
DEFAULT_ANNUAL_RATE = 0.05


def monthly_payment(amount: float, months: int, annual_rate: float = 0.0) -> float:
    """القسط الشهري لقرض بمبلغ amount على months شهراً بفائدة سنوية annual_rate.

    بدون فائدة: القسط = المبلغ / عدد الأشهر.
    مع فائدة: صيغة الإطفاء M = P·r / (1 − (1+r)^−n) حيث r معدل الشهر.
    """
    if annual_rate == 0:
        return round(amount / months, 2)
    r = annual_rate / 12
    payment = amount * r / (1 - (1 + r) ** -months)
    return round(payment, 2)
