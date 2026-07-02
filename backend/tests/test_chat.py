"""اختبار منطق تنسيق المحادثة (تبديل الوضعين) — بدون إنترنت.

نحقن Claude وهمياً (FakeClaude) لنختبر المنطق الحسّاس نفسه:
متى نبقى في الحوار، ومتى ننتقل للقرار ونشغّل المحرك.
"""

import pytest

from api.chat_service import orchestrate_chat, decide, classify_verdict
from engine.loans import monthly_payment, DEFAULT_ANNUAL_RATE


def test_decide_rejects_nonpositive_values():
    """مسار النموذج يرفض مبلغاً/مدة غير موجبين (يتجنّب انهيار 500)."""
    claude = FakeClaude(extraction={}, narration={"narration": "..."})
    with pytest.raises(ValueError):
        decide({"decision_type": "loan", "amount": 80000, "months": 0}, claude, STATE)
    with pytest.raises(ValueError):
        decide({"decision_type": "loan", "amount": 0, "months": 60}, claude, STATE)


def test_verdict_is_classified_deterministically_from_safety():
    """الحكم تصنيف رقمي ثابت من نسبة الأمان (لا حكم Claude المتذبذب)."""
    assert classify_verdict(0.95) == "safe"
    assert classify_verdict(0.67) == "borderline"
    assert classify_verdict(0.0) == "risky"


class FakeClaude:
    """بديل Claude في الاختبار: يرجّع ما نحدّده، ويسجّل هل نودي narrate."""
    def __init__(self, extraction, narration=None):
        self._extraction = extraction
        self._narration = narration or {}
        self.narrate_called = False

    def extract(self, history, message):
        return self._extraction

    def narrate(self, history, message, contract, verdict):
        self.narrate_called = True
        self.seen_contract = contract
        self.seen_verdict = verdict
        return self._narration


STATE = {
    "monthly_income": 13000, "fixed_obligations": 3800,
    "avg_monthly_spending": 5200, "current_savings": 12000,
    "existing_debts": [{"monthly_payment": 1600, "months_remaining": 18}],
}


def test_conversation_mode_when_params_incomplete():
    """معطيات ناقصة (لا مبلغ) → نبقى في الحوار ولا نشغّل المحرك."""
    claude = FakeClaude(extraction={
        "extracted_params": {"decision_type": "car_loan",
                             "amount": None, "months": None},
        "ready_to_simulate": False,
        "narration": "كم تفكر يكون مبلغ السيارة؟",
    })
    resp = orchestrate_chat("أبي سيارة بالتقسيط", [], claude, STATE)
    assert resp["mode"] == "conversation"
    assert resp["ready_to_simulate"] is False
    assert resp["chart_data"] is None
    assert claude.narrate_called is False   # المحرك/السرد لم يُستدعَ


def test_decision_mode_runs_engine_when_complete():
    """معطيات كاملة (مبلغ + مدة) → ننتقل للقرار ونشغّل المحرك ونسرد."""
    claude = FakeClaude(
        extraction={
            "extracted_params": {"decision_type": "car_loan",
                                 "amount": 80000, "months": 60},
            "ready_to_simulate": True,
            "narration": "",
        },
        narration={
            "narration": "شوف، القسط يقارب ١٣٣٣ ريال...",
            "verdict": "borderline",
            "proactive_alternative": "لو صبرت ٦ أشهر...",
        },
    )
    resp = orchestrate_chat("خلها ٨٠ ألف على ٥ سنين", [], claude, STATE)
    assert resp["mode"] == "decision"
    assert resp["ready_to_simulate"] is True
    assert claude.narrate_called is True
    # بيانات الرسم = عقد المحرك، فيها نسبة الأمان
    assert "safety_probability" in resp["chart_data"]
    assert 0.0 <= resp["chart_data"]["safety_probability"] <= 1.0
    # الحكم يُصنّف حتمياً من نسبة الأمان (لا من Claude)
    assert resp["verdict"] == classify_verdict(resp["chart_data"]["safety_probability"])
    assert resp["proactive_alternative"].startswith("لو صبرت")


def test_zero_or_negative_values_stay_in_conversation():
    """مبلغ أو مدة غير صالحة (صفر/سالب) → لا نشغّل المحرك (نتجنّب القسمة على صفر)."""
    claude = FakeClaude(extraction={
        "extracted_params": {"decision_type": "car_loan", "amount": 80000, "months": 0},
        "narration": "على كم شهر تبي تقسّطها؟",
    })
    resp = orchestrate_chat("قسّطها", [], claude, STATE)
    assert resp["mode"] == "conversation"
    assert resp["chart_data"] is None
    assert claude.narrate_called is False


def test_decide_from_form_runs_engine_and_narrates():
    """مسار النموذج: حالة + قرار صريحان → المحرك يحسب وClaude يسرد، بلا استخراج."""
    claude = FakeClaude(
        extraction={},  # لا يُستخدم في مسار النموذج
        narration={"narration": "شوف القرار...", "verdict": "risky",
                   "proactive_alternative": "لو صبرت..."},
    )
    resp = decide(
        {"decision_type": "car_loan", "amount": 60000, "months": 60},
        claude, STATE,
    )
    assert resp["mode"] == "decision"
    assert claude.narrate_called is True
    # القسط يُحسب بنسبة ربح واقعية (لا صفر) → أكبر من المبلغ ÷ المدة
    expected = monthly_payment(60000, 60, DEFAULT_ANNUAL_RATE)
    assert resp["extracted_params"]["monthly_payment"] == expected
    assert expected > 1000
    assert "safety_probability" in resp["chart_data"]
    assert resp["verdict"] == classify_verdict(resp["chart_data"]["safety_probability"])


def test_monthly_payment_computed_when_missing():
    """لو Claude ما أعطى القسط، المحرك يحسبه (لا Claude)."""
    claude = FakeClaude(
        extraction={
            "extracted_params": {"decision_type": "car_loan",
                                 "amount": 60000, "months": 60},
            "ready_to_simulate": True,
        },
        narration={"narration": "...", "verdict": "safe",
                   "proactive_alternative": None},
    )
    resp = orchestrate_chat("...", [], claude, STATE)
    # يُحسب بنسبة الربح الواقعية (لا صفر)
    assert resp["extracted_params"]["monthly_payment"] == monthly_payment(60000, 60, DEFAULT_ANNUAL_RATE)
