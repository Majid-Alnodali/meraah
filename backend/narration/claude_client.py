"""عميل Claude — عزل تام. يستقبل نصاً وأرقاماً، يرجّع نصاً ومعطيات منظّمة.

هذه الطبقة لا تعرف المحرك ولا تحسب. تفهم (NLU) وتسرد فقط.
تُحقن في chat_service ليكون المنطق قابلاً للاختبار بدونها.
"""

import json

import anthropic
from pydantic import BaseModel

from narration.prompts import EXTRACT_SYSTEM, NARRATE_SYSTEM

MODEL = "claude-opus-4-8"


# --- مخرجات منظّمة (structured output) عبر messages.parse ---

class Extraction(BaseModel):
    decision_type: str | None
    amount: float | None
    months: int | None
    reply: str            # رسالة عامية لوضع الحوار (سؤال عن الناقص)


class Narration(BaseModel):
    narration: str
    proactive_alternative: str | None


# الحكم يُصنّف حتمياً في المحرك/المنسّق، ويُمرَّر لـ Claude ليتّسق سرده معه.
VERDICT_AR = {"safe": "آمن", "borderline": "على الحد", "risky": "خطر"}


def _to_messages(history: list, current: str) -> list:
    """يحوّل تاريخ المحادثة + الرسالة الحالية لصيغة Anthropic."""
    messages = [{"role": m["role"], "content": m["content"]} for m in history]
    messages.append({"role": "user", "content": current})
    return messages


class ClaudeClient:
    """الواجهة التي يستدعيها chat_service: extract ثم narrate."""

    def __init__(self, api_key: str | None = None):
        # يقرأ المفتاح من ANTHROPIC_API_KEY تلقائياً إن لم يُمرّر.
        self.client = anthropic.Anthropic(api_key=api_key) if api_key else anthropic.Anthropic()

    def extract(self, history: list, message: str) -> dict:
        """وضع الحوار: يستخرج المعطيات ويكتب رداً عامياً للناقص منها."""
        resp = self.client.messages.parse(
            model=MODEL,
            max_tokens=1024,
            system=EXTRACT_SYSTEM,
            messages=_to_messages(history, message),
            output_format=Extraction,
        )
        out = resp.parsed_output
        return {
            "extracted_params": {
                "decision_type": out.decision_type,
                "amount": out.amount,
                "months": out.months,
            },
            "narration": out.reply,
        }

    def narrate(self, history: list, message: str, contract: dict, verdict: str) -> dict:
        """وضع القرار: يسرد باستخدام أرقام المحرك (contract) والحكم المعتمد فقط."""
        # نمرّر عقد البيانات + الحكم النهائي كسياق — Claude يستهلكهما ولا يحسب/يحكم.
        numbers = ("نتائج المحاكاة الجاهزة (استخدمها كما هي، لا تحسب):\n"
                   + json.dumps(contract, ensure_ascii=False, indent=2)
                   + f"\n\nالحكم النهائي المعتمد: {VERDICT_AR.get(verdict, verdict)}."
                   + " اسرد بما يتّسق تماماً مع هذا الحكم ولا تناقضه.")
        messages = _to_messages(history, message)
        messages.append({"role": "user", "content": numbers})

        resp = self.client.messages.parse(
            model=MODEL,
            max_tokens=1500,
            system=NARRATE_SYSTEM,
            messages=messages,
            output_format=Narration,
        )
        out = resp.parsed_output
        return {
            "narration": out.narration,
            "proactive_alternative": out.proactive_alternative,
        }
