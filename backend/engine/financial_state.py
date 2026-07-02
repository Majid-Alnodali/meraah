"""نماذج بيانات المحرك — dataclasses بسيطة، بدون أي منطق حسابي هنا."""

from dataclasses import dataclass, field


@dataclass
class Debt:
    """قرض حالي: قسط شهري + عدد الأشهر المتبقية."""
    monthly_payment: float
    months_remaining: int


@dataclass
class FinancialState:
    """الحالة المالية للمستخدم (المدخلات الأساسية للمحرك)."""
    monthly_income: float        # الراتب الشهري
    fixed_obligations: float     # التزامات ثابتة (إيجار، فواتير)
    avg_monthly_spending: float  # متوسط المصروفات المتغيرة
    current_savings: float       # المدخرات الحالية
    existing_debts: list[Debt] = field(default_factory=list)

    @classmethod
    def from_dict(cls, data: dict) -> "FinancialState":
        """يبني الحالة من قاموس (مثل JSON القادم من الواجهة)."""
        debts = [Debt(**d) for d in data.get("existing_debts", [])]
        return cls(
            monthly_income=data["monthly_income"],
            fixed_obligations=data["fixed_obligations"],
            avg_monthly_spending=data["avg_monthly_spending"],
            current_savings=data["current_savings"],
            existing_debts=debts,
        )


@dataclass
class Decision:
    """القرار المالي المقترح الذي نحاكي أثره."""
    type: str              # نوع القرار (مثل car_loan)
    amount: float          # المبلغ الإجمالي
    months: int            # مدة القرار بالأشهر
    monthly_payment: float # القسط الشهري

    @classmethod
    def from_dict(cls, data: dict) -> "Decision":
        return cls(
            type=data["type"],
            amount=data["amount"],
            months=data["months"],
            monthly_payment=data["monthly_payment"],
        )
