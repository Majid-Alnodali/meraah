# مرآة (Mer'aah) — التوأم المالي الرقمي

خدمة داخل تطبيق بنكي تعمل كنسخة مالية ذكية من المستخدم: يحاورها بالعامية حول قراراته
المالية الكبيرة (قرض، سيارة، التزام)، وعند لحظة القرار تولّد له **احتمالات مستقبلية على
مدى السنوات** برسم بياني مقنع.

**المبدأ:** محرك رياضي (Monte Carlo) يتولّى الدقة المالية، وClaude يتولّى الفهم والسرد
والتفاوض والمبادرة — بعزل معماري صارم.

> سكربت العرض الكامل للجنة في **[DEMO.md](DEMO.md)**.

---

## المتطلّبات

- **Python 3.11 أو أحدث** ([python.org](https://www.python.org/downloads/)).
- **إنترنت** أثناء التشغيل (الواجهة تحمّل Tailwind وChart.js وخطوطاً من CDN، وطبقة السرد تتصل بـ Claude).
- **مفتاح Anthropic API فيه رصيد** ([console.anthropic.com](https://console.anthropic.com) → API Keys، ثم Plans & Billing لإضافة رصيد).
  > المحرك والاختبارات تعمل **بدون** مفتاح؛ لكن الشات وحساب القرار (سرد Claude) يحتاجان مفتاحاً برصيد.

لا تحتاج Node.js — الواجهة صفحات ثابتة تُقدَّم بخادم بايثون بسيط.

---

## التشغيل (٥ دقائق)

استنسخ المستودع، ثم شغّل **طرفيتين**: واحدة للخلفية وواحدة للواجهة.

### 1) الخلفية (Backend) — المنفذ 8000

```bash
cd backend

# أنشئ بيئة وفعّلها
python -m venv .venv
# ويندوز (PowerShell/Git Bash):
.venv/Scripts/activate
# ماك/لينكس:
# source .venv/bin/activate

# ثبّت الحزم
pip install -r requirements.txt

# ضع مفتاح Claude
cp .env.example .env            # ويندوز CMD: copy .env.example .env
# افتح .env وضع مفتاحك: ANTHROPIC_API_KEY=sk-ant-...

# شغّل الخادم (لازم المنفذ 8000)
python -m uvicorn api.main:app --port 8000 --reload
```

اتركها شغّالة. للتأكد: افتح `http://localhost:8000/api/state` — لازم يرجّع بيانات المستخدم.

### 2) الواجهة (Frontend) — المنفذ 5500

في طرفية ثانية:

```bash
cd frontend
python -m http.server 5500
```

ثم افتح **`http://localhost:5500`** في المتصفح، واعمل **تحديثاً قوياً (Ctrl+Shift+R)**.
ستظهر داخل إطار iPhone. افتح خدمة **مرآة** من "خدماتنا المميزة" وابدأ.

---

## الاختبارات (المحرك والمنطق — بدون إنترنت أو مفتاح)

```bash
cd backend
.venv/Scripts/python -m pytest tests/ -q      # ماك/لينكس: .venv/bin/python
```

٢٣ اختباراً تغطّي: نماذج البيانات، التدفق النقدي الحتمي، عقد البيانات الإحصائي،
حساب القسط بنسبة الربح، تبديل وضعي الحوار/القرار، وتصنيف الحكم.

---

## حل المشاكل

| المشكلة | الحل |
|---------|------|
| المنفذ 8000 مشغول | أغلق العملية القديمة، أو غيّر المنفذ وحدّث `API` في `frontend/app.js` |
| الشات يرد بخطأ اتصال | تأكد أن الخلفية شغّالة على 8000، وأن `.env` فيه مفتاح صحيح |
| `credit balance is too low` | أضف رصيداً في Anthropic Console → Plans & Billing |
| ظهر تصميم قديم | تحديث قوي **Ctrl+Shift+R** (المتصفح يخزّن بقوة) |
| الأرقام تختلف قليلاً كل مرة | طبيعي — المحاكاة عشوائية (Monte Carlo) |

---

## الهيكل

```
backend/
  engine/       # المحرك — NumPy فقط، لا يعرف Claude (عزل صارم)
  narration/    # Claude — يفهم ويسرد، لا يحسب
  api/          # FastAPI: /api/state /api/simulate /api/chat /api/decide
  data/         # مستخدم وهمي واقعي
  tests/        # ٢٣ اختباراً (offline)
frontend/       # تطبيق بنكي + إطار iPhone + شات مرآة + نموذج قرض (Tailwind/Chart.js عبر CDN)
DEMO.md         # سكربت العرض
CLAUDE (2).md   # وثيقة الرؤية والمعمارية
```

> **تنبيه أمني:** لا ترفع ملف `backend/.env` (فيه مفتاحك) — مستبعَد أصلاً في `.gitignore`.
> كل زميل يضع مفتاحه الخاص في نسخته من `.env`.
