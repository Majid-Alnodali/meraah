"""تنسيق المحادثة — يربط استخراج Claude بالمحرك ثم سرد Claude.

هذه الطبقة هي "المنسّق": تعرف المحرك وClaude معاً، لكنها لا تحسب أرقاماً
بنفسها (المحرك يحسب) ولا تصوغ نصاً (Claude يصوغ). قلبها: قرار الانتقال
من وضع الحوار إلى وضع القرار عند اكتمال المعطيات.
"""

from engine.financial_state import FinancialState, Decision
from engine.monte_carlo import simulate
from engine.statistics import summarize
from engine.loans import monthly_payment, DEFAULT_ANNUAL_RATE


def classify_verdict(safety: float) -> str:
    """يصنّف الحكم حتمياً من نسبة الأمان — لا نتركه لحكم Claude المتذبذب.

    الحكم تصنيف رقمي (يخص الطبقة الحتمية)، والسرد وحده شغل توليدي.
    """
    if safety >= 0.80:
        return "safe"
    if safety >= 0.55:
        return "borderline"
    return "risky"


def _is_ready(params: dict) -> bool:
    """المعطيات كافية للمحاكاة عندما يتوفّر مبلغ ومدة موجبان.

    نشترط القيم الموجبة لتجنّب أخطاء (قسمة على صفر في حساب القسط) لو
    استخرج Claude قيمة غير منطقية.
    """
    amount, months = params.get("amount"), params.get("months")
    return bool(amount) and bool(months) and amount > 0 and months > 0


def _conversation_response(params: dict, narration: str) -> dict:
    return {
        "mode": "conversation",
        "narration": narration,
        "extracted_params": params,
        "ready_to_simulate": False,
        "verdict": None,
        "chart_data": None,
        "proactive_alternative": None,
    }


def orchestrate_chat(message: str, history: list, claude, state_dict: dict) -> dict:
    """يدير دورة محادثة واحدة ويرجّع رد الواجهة.

    claude: كائن فيه extract(history, message) و narrate(history, message, contract).
    نحقنه من الخارج ليكون المنطق قابلاً للاختبار بدون إنترنت.
    """
    # 1) استخراج المعطيات + قرار الوضع (شغل Claude اللغوي).
    extraction = claude.extract(history, message)
    params = dict(extraction.get("extracted_params") or {})

    # 2) معطيات ناقصة → نبقى في الحوار ونسأل. لا نشغّل المحرك.
    if not _is_ready(params):
        return _conversation_response(params, extraction.get("narration", ""))

    # 3) معطيات كاملة → وضع القرار.
    return _run_decision(params, claude, state_dict, history, message)


def _run_decision(params: dict, claude, state_dict: dict,
                  history: list = None, message: str = "") -> dict:
    """يشغّل المحرك على معطيات كاملة ثم يطلب سرد Claude. قلب وضع القرار.

    يُستخدم من مسار الحوار (orchestrate_chat) ومن مسار النموذج (decide).
    """
    # القسط يُحسب في المحرك بنسبة الربح الواقعية لو لم يُعطَ.
    payment = params.get("monthly_payment")
    if payment is None:
        payment = monthly_payment(params["amount"], params["months"], DEFAULT_ANNUAL_RATE)
    params["monthly_payment"] = payment

    state = FinancialState.from_dict(state_dict)
    decision = Decision(
        type=params.get("decision_type") or "loan",
        amount=params["amount"],
        months=params["months"],
        monthly_payment=payment,
    )

    # نمدّد الأفق ليغطي مدة القرض كاملة (بحد أدنى ٥ سنين للرسم).
    horizon = max(60, decision.months)
    contract = summarize(simulate(state, decision, horizon_months=horizon),
                         state, decision)

    # الحكم يُصنّف حتمياً من نسبة الأمان (ثبات)، ويُمرَّر لـ Claude ليتّسق سرده معه.
    verdict = classify_verdict(contract["safety_probability"])
    narr = claude.narrate(history or [], message, contract, verdict)

    return {
        "mode": "decision",
        "narration": narr.get("narration", ""),
        "extracted_params": params,
        "ready_to_simulate": True,
        "verdict": verdict,
        "chart_data": contract,   # الواجهة ترسم البطاقة من هذا العقد
        "proactive_alternative": narr.get("proactive_alternative"),
    }


def decide(params: dict, claude, state_dict: dict) -> dict:
    """مسار النموذج: معطيات القرار والحالة تأتي صريحة من خانات المستخدم.

    نتخطّى استخراج Claude (لا حاجة له، الأرقام مُدخلة)، ونشغّل المحرك ثم السرد.
    """
    if not _is_ready(params):
        raise ValueError("مبلغ ومدة موجبان مطلوبان لحساب القرار.")
    msg = (f"قرار من نموذج: {params.get('decision_type') or 'قرض'} بمبلغ "
           f"{params.get('amount')} على {params.get('months')} شهر.")
    return _run_decision(dict(params), claude, state_dict, message=msg)
