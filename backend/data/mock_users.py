"""بيانات مستخدم وهمية واقعية للعرض. قابلة للاستبدال لاحقاً بـ Open Banking.

الأرقام مختارة لتكون واقعية لمستخدم سعودي، وهامش السيولة متوسط
حتى يكون قرار القرض "على الحدّ" فيُنتج رسماً بيانياً مثيراً للاهتمام.
"""

DEFAULT_USER = {
    "name": "ماجد",
    "monthly_income": 15000,        # الراتب الشهري
    "fixed_obligations": 5000,      # إيجار + فواتير ثابتة
    "avg_monthly_spending": 7400,   # متوسط المصروفات المتغيرة
    "current_savings": 53000,       # المدخرات الحالية
    "existing_debts": [
        {"monthly_payment": 3200, "months_remaining": 24},  # قرض حالي ينتهي بعد ٢٤ شهر
    ],
}


def get_default_user() -> dict:
    """يرجّع نسخة من الحالة المالية للمستخدم الوهمي."""
    import copy
    return copy.deepcopy(DEFAULT_USER)
