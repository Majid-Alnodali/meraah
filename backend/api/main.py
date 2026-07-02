"""FastAPI — نقاط النهاية. يربط المحرك (وطبقة السرد لاحقاً) بالواجهة.

قاعدة العزل: هذا الملف ينسّق فقط. المحرك في engine/ لا يعرف Claude،
وطبقة السرد في narration/ لا تحسب أرقاماً.
"""

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

load_dotenv()  # يحمّل ANTHROPIC_API_KEY من ملف .env إن وُجد

from engine.financial_state import FinancialState, Decision
from engine.monte_carlo import simulate
from engine.statistics import summarize
from data.mock_users import get_default_user
from api.chat_service import orchestrate_chat, decide

app = FastAPI(title="مرآة — Mer'aah API")

# نسمح للواجهة (تُفتح كملف/سيرفر محلي) بالاتصال أثناء التطوير.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


# ---------------------------------------------------------------------------
# نماذج الطلبات (Pydantic) — نفس شكل عقد الإدخال في CLAUDE.md
# ---------------------------------------------------------------------------

class DebtIn(BaseModel):
    monthly_payment: float
    months_remaining: int


class StateIn(BaseModel):
    monthly_income: float
    fixed_obligations: float
    avg_monthly_spending: float
    current_savings: float
    existing_debts: list[DebtIn] = []


class DecisionIn(BaseModel):
    type: str
    amount: float
    months: int
    monthly_payment: float


class SimulateRequest(BaseModel):
    decision: DecisionIn
    state: StateIn | None = None   # اختياري: يستخدم المستخدم الوهمي إن غاب


class DecideDecisionIn(BaseModel):
    decision_type: str | None = "loan"
    amount: float = Field(gt=0)       # مبلغ موجب (يمنع القسمة على صفر)
    months: int = Field(gt=0)         # مدة موجبة
    monthly_payment: float | None = None


class DecideRequest(BaseModel):
    state: StateIn                 # الحالة المالية من خانات المستخدم
    decision: DecideDecisionIn     # تفاصيل القرض من الخانات


class ChatMessage(BaseModel):
    role: str
    content: str


class ChatRequest(BaseModel):
    message: str
    history: list[ChatMessage] = []
    state: StateIn | None = None   # حالة الجلسة (قد تكون معدّلة من النموذج)


# عميل Claude يُبنى مرة واحدة كسولاً (يحتاج ANTHROPIC_API_KEY).
_claude_client = None


def get_claude():
    global _claude_client
    if _claude_client is None:
        from narration.claude_client import ClaudeClient
        _claude_client = ClaudeClient()
    return _claude_client


# ---------------------------------------------------------------------------
# نقاط النهاية
# ---------------------------------------------------------------------------

@app.get("/api/state")
def get_state() -> dict:
    """الحالة المالية للمستخدم الوهمي (للعرض في الواجهة)."""
    return get_default_user()


@app.post("/api/simulate")
def run_simulation(req: SimulateRequest) -> dict:
    """يشغّل المحرك على قرار معطى ويرجّع عقد البيانات (لاختبار المحرك مباشرة)."""
    raw_state = req.state.model_dump() if req.state else get_default_user()
    state = FinancialState.from_dict(raw_state)
    decision = Decision.from_dict(req.decision.model_dump())

    balances = simulate(state, decision)
    return summarize(balances, state, decision)


@app.post("/api/chat")
def chat(req: ChatRequest) -> dict:
    """قلب التجربة: Claude يقرر الوضع (حوار/قرار)، والمحرك يحسب عند اكتمال المعطيات."""
    history = [m.model_dump() for m in req.history]
    state = req.state.model_dump() if req.state else get_default_user()
    return orchestrate_chat(req.message, history, get_claude(), state)


@app.post("/api/decide")
def decide_endpoint(req: DecideRequest) -> dict:
    """مسار النموذج: خانات صريحة (حالة + قرض) → المحرك يحسب وClaude يسرد."""
    try:
        return decide(req.decision.model_dump(), get_claude(), req.state.model_dump())
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
