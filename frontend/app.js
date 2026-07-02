// مرآة — منطق الواجهة داخل التطبيق البنكي.
// يتصل بـ FastAPI، يفتح شات مرآة كطبقة فوق التطبيق، ويرسم داخل المحادثة.

const API = "http://localhost:8000";
const history = [];   // تاريخ المحادثة الكامل — يُمرَّر لـ Claude كل دورة
let userState = null; // الحالة المالية للمستخدم (تعبّئ النموذج)

const $ = (id) => document.getElementById(id);
const fmt = (n) => Math.round(n).toLocaleString("en-US"); // أرقام غربية بفواصل

// ===== الحالة المالية في الهيدر (نفس الرقم الذي تحلّله مرآة) =====
async function loadState() {
  try {
    const s = await (await fetch(`${API}/api/state`)).json();
    userState = s;
    $("bank-name").textContent = s.name || "مستخدم";
    $("bank-balance").textContent = Number(s.current_savings).toLocaleString("en-US", {
      minimumFractionDigits: 2, maximumFractionDigits: 2,
    });
  } catch (e) {
    $("bank-name").textContent = "غير متصل";
  }
}

// ===== فتح/إغلاق شاشة مرآة =====
function openMeraah() {
  $("meraah-overlay").classList.remove("translate-y-full");
  if ($("mrah-body").children.length === 0) startConversation();
  setTimeout(() => $("mrah-input").focus(), 300);
}
function closeMeraah() {
  $("meraah-overlay").classList.add("translate-y-full");
}

// ===== فقاعات المحادثة =====
function bubble(text, cls) {
  const el = document.createElement("div");
  el.className = cls;
  el.textContent = text;
  $("mrah-body").appendChild(el);
  scrollDown();
  return el;
}
const addUser = (t) =>
  bubble(t, "mrah-msg-in shrink-0 self-start max-w-[80%] bg-gradient-to-br from-[#6366f1] to-[#8b5cf6] text-white rounded-2xl rounded-tr-md px-4 py-3 text-[14px] leading-[1.75] shadow-lg shadow-indigo-900/30");
const addBot = (t) =>
  bubble(t, "mrah-msg-in shrink-0 self-end max-w-[82%] bg-[#161732]/90 border border-white/[0.08] text-indigo-50/90 rounded-2xl rounded-tl-md px-4 py-3 text-[14px] leading-[1.75]");

function addAlternative(text) {
  const el = document.createElement("div");
  el.className = "mrah-msg-in shrink-0 self-end max-w-[88%] bg-[#191634]/90 border border-amber-400/25 rounded-2xl px-4 py-3 text-[14px] leading-[1.75] text-indigo-50/90";
  el.innerHTML = `<div class="flex items-center gap-1.5 text-[11px] font-bold text-amber-300 mb-1.5">
      <i class="ph-fill ph-lightbulb"></i><span>سيناريو بديل يقترحه لك</span></div>`;
  el.appendChild(document.createTextNode(text));
  $("mrah-body").appendChild(el);
  scrollDown();
}

function showTyping() {
  hideTyping();   // منع تكرار المؤشّر لو تداخل طلبان
  const el = document.createElement("div");
  el.id = "mrah-typing";
  el.className = "mrah-msg-in shrink-0 self-end bg-[#161732]/90 border border-white/[0.08] rounded-2xl px-4 py-4 flex gap-1.5";
  el.innerHTML = '<span class="mrah-dot"></span><span class="mrah-dot"></span><span class="mrah-dot"></span>';
  $("mrah-body").appendChild(el);
  scrollDown();
}
const hideTyping = () => $("mrah-typing")?.remove();

function scrollDown() {
  const b = $("mrah-body");
  b.scrollTop = b.scrollHeight;
}

// ===== بطاقة الرسم البياني داخل المحادثة =====
const VERDICT = {
  safe:       { label: "آمن",      bg: "bg-emerald-600" },
  borderline: { label: "على الحد", bg: "bg-amber-500" },
  risky:      { label: "خطر",      bg: "bg-red-600" },
};

function addChartCard(data, verdict) {
  const v = VERDICT[verdict] || VERDICT.borderline;
  // نبدأ من "الآن" (الرصيد الحالي) لتظهر حركة الهبوط ثم التعافي
  const labels = ["الآن", ...data.median_balance_by_year.map((_, i) => `سنة ${i + 1}`)];
  const median = [data.starting_balance, ...data.median_balance_by_year];
  const worst = [data.starting_balance, ...data.worst_case_p10_by_year];

  const card = document.createElement("div");
  card.className = "mrah-msg-in shrink-0 self-stretch bg-[#131430]/92 border border-white/[0.08] rounded-3xl overflow-hidden";
  card.innerHTML = `
    <div class="flex items-stretch border-b border-white/10">
      <div class="${v.bg} px-4 py-3 flex items-center font-bold text-sm text-white">${v.label}</div>
      <div class="flex-1 px-4 py-3 flex flex-col justify-center">
        <span class="text-2xl font-bold text-white leading-none">${Math.round(data.safety_probability * 100)}%</span>
        <span class="text-[11px] text-gray-400 mt-1">احتمال بقائك في الأمان المالي</span>
      </div>
    </div>
    <div class="p-3"><canvas></canvas></div>
    <div class="grid grid-cols-2 border-t border-white/10 text-[11px]">
      <div class="px-4 py-3 border-l border-white/10 text-gray-400">المتبقي شهرياً بعد القرار
        <b class="block text-base ${data.monthly_free_cash_after < 0 ? "text-red-400" : "text-white"} mt-1">${fmt(data.monthly_free_cash_after)} ﷼</b></div>
      <div class="px-4 py-3 text-gray-400">${data.first_deficit_month
          ? `أول شهر عجز محتمل<b class="block text-base text-amber-400 mt-1">الشهر ${data.first_deficit_month}</b>`
          : `العجز المتوقع<b class="block text-base text-emerald-400 mt-1">لا يوجد</b>`}</div>
    </div>`;
  $("mrah-body").appendChild(card);

  new Chart(card.querySelector("canvas"), {
    type: "line",
    data: {
      labels,
      datasets: [
        { label: "المتوقع (الوسيط)", data: median, borderColor: "#a365ff", backgroundColor: "#a365ff", tension: 0, borderWidth: 2, pointRadius: 3 },
        { label: "أسوأ الحالات (10%)", data: worst, borderColor: "#f87171", backgroundColor: "#f87171", tension: 0, borderWidth: 2, borderDash: [5, 4], pointRadius: 3 },
      ],
    },
    options: {
      responsive: true,
      plugins: { legend: { labels: { color: "#9ca3af", font: { family: "Cairo", size: 11 }, boxWidth: 12 } } },
      scales: {
        x: { ticks: { color: "#9ca3af", font: { family: "Cairo" } }, grid: { display: false } },
        y: { ticks: { color: "#9ca3af", font: { family: "Cairo" }, callback: (val) => fmt(val) }, grid: { color: "rgba(255,255,255,0.06)" } },
      },
    },
  });
  scrollDown();
}

// ===== أمثلة سريعة =====
const STARTERS = ["أبي آخذ قرض", "أفكر آخذ سيارة بالتقسيط", "سيارة بـ ٨٠ ألف على ٥ سنين"];
function renderChips() {
  const box = $("mrah-chips");
  box.innerHTML = "";
  STARTERS.forEach((t) => {
    const b = document.createElement("button");
    b.className = "bg-white/[0.06] border border-white/[0.12] text-indigo-100 rounded-full px-3.5 py-2 text-xs font-medium active:bg-violet-600/40 hover:bg-white/[0.1] transition";
    b.textContent = t;
    b.addEventListener("click", () => sendMessage(t));
    box.appendChild(b);
  });
  box.classList.remove("hidden");
}
const hideChips = () => $("mrah-chips").classList.add("hidden");

// ===== بدء / إعادة المحادثة =====
function startConversation() {
  history.length = 0;
  $("mrah-body").innerHTML = "";
  addBot("هلا! أنا مرآة، نسختك المالية. قل لي أي قرار تفكر فيه — قرض، سيارة، التزام جديد — ونشوفه سوا.");
  renderChips();
}

// ===== نموذج القرض (مُدخل منظّم يكمّل الحوار) =====
function formField(label, key, value, suffix, accent) {
  const ring = accent ? "border-violet-400/40 bg-violet-500/[0.08]" : "border-white/[0.1] bg-white/[0.06]";
  const lbl = accent ? "text-violet-200" : "text-indigo-200/70";
  return `<label class="flex flex-col gap-1">
      <span class="text-[10px] font-medium ${lbl}">${label}</span>
      <div class="relative">
        <input data-field="${key}" type="number" inputmode="numeric" value="${value ?? ""}" placeholder="0"
               class="w-full ${ring} border rounded-xl ps-3 pe-9 py-2.5 text-white text-[14px] focus:outline-none focus:border-violet-400/70 transition">
        <span class="absolute left-3 top-1/2 -translate-y-1/2 text-[11px] text-indigo-300/60 pointer-events-none">${suffix}</span>
      </div>
    </label>`;
}

function renderLoanForm(decisionType, prefill = {}) {
  const s = userState || {};
  const card = document.createElement("div");
  card.className = "mrah-msg-in shrink-0 self-stretch bg-[#131430]/92 border border-white/[0.08] rounded-3xl overflow-hidden";
  card.innerHTML = `
    <div class="px-4 pt-4 pb-3 border-b border-white/[0.08]">
      <div class="flex items-center gap-2 text-indigo-50">
        <i class="ph-fill ph-sliders-horizontal text-violet-300"></i>
        <span class="font-semibold text-[14px]">عبّي تفاصيل قرضك</span>
      </div>
      <p class="text-[11px] text-indigo-200/60 mt-1">راجِع وضعك المالي وحدّد القرض، وأحسب لك القرار على مدى السنوات.</p>
    </div>
    <div class="p-4 grid grid-cols-2 gap-3">
      ${formField("الراتب الشهري", "income", s.monthly_income, "﷼")}
      ${formField("الالتزامات الثابتة", "obligations", s.fixed_obligations, "﷼")}
      ${formField("متوسط المصروف", "spending", s.avg_monthly_spending, "﷼")}
      ${formField("الرصيد الحالي", "savings", s.current_savings, "﷼")}
      ${formField("مبلغ القرض", "amount", prefill.amount, "﷼", true)}
      ${formField("مدة القرض", "months", prefill.months, "شهر", true)}
    </div>
    <div class="px-4 pb-4">
      <button data-calc class="w-full rounded-2xl bg-gradient-to-br from-[#6366f1] to-[#8b5cf6] text-white font-bold text-[14px] py-3 active:scale-[.98] transition shadow-lg shadow-indigo-900/40 flex items-center justify-center gap-2">
        <i class="ph-bold ph-calculator"></i> احسب القرار
      </button>
    </div>`;
  $("mrah-body").appendChild(card);
  card.querySelector("[data-calc]").addEventListener("click", () => submitLoanForm(card, decisionType));
  scrollDown();
}

async function submitLoanForm(card, decisionType) {
  const get = (f) => Number(card.querySelector(`[data-field="${f}"]`).value) || 0;
  const amount = get("amount"), months = get("months");

  let bad = false;
  [["amount", amount], ["months", months]].forEach(([f, v]) => {
    card.querySelector(`[data-field="${f}"]`).classList.toggle("border-red-400/70", v <= 0);
    if (v <= 0) bad = true;
  });
  if (bad) return;

  const state = {
    monthly_income: get("income"),
    fixed_obligations: get("obligations"),
    avg_monthly_spending: get("spending"),
    current_savings: get("savings"),
    existing_debts: (userState && userState.existing_debts) || [],
  };
  // حدّث حالة الجلسة لتستخدمها متابعات الشات (توحيد مصدر الحالة)
  userState = { ...(userState || {}), ...state };

  const btn = card.querySelector("[data-calc]");
  btn.disabled = true;
  btn.classList.add("opacity-60");
  showTyping();
  try {
    const r = await fetch(`${API}/api/decide`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ state, decision: { decision_type: decisionType, amount, months } }),
    });
    if (!r.ok) throw new Error("api");
    const data = await r.json();
    hideTyping();
    addBot(data.narration);
    history.push({ role: "user", content: `قرض ${amount} على ${months} شهر` });
    history.push({ role: "assistant", content: data.narration });
    if (data.chart_data) addChartCard(data.chart_data, data.verdict);
    if (data.proactive_alternative) addAlternative(data.proactive_alternative);
  } catch (e) {
    hideTyping();
    addBot("صار خطأ في الحساب. تأكد أن الخادم شغّال ومفتاح Claude موجود.");
  } finally {
    btn.disabled = false;
    btn.classList.remove("opacity-60");
  }
}

// ===== إرسال رسالة =====
async function sendMessage(text) {
  hideChips();
  addUser(text);
  history.push({ role: "user", content: text });
  showTyping();
  try {
    const r = await fetch(`${API}/api/chat`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ message: text, history: history.slice(0, -1), state: userState }),
    });
    if (!r.ok) throw new Error("api");
    const data = await r.json();
    hideTyping();

    addBot(data.narration);
    history.push({ role: "assistant", content: data.narration });

    if (data.mode === "decision" && data.chart_data) addChartCard(data.chart_data, data.verdict);
    if (data.proactive_alternative) addAlternative(data.proactive_alternative);

    // نيّة قرض بدون مبلغ/مدة → انبثاق نموذج الخانات المعبّأ مسبقاً
    const p = data.extracted_params || {};
    if (data.mode === "conversation" && p.decision_type && (!p.amount || !p.months)) {
      renderLoanForm(p.decision_type, p);
    }
  } catch (e) {
    hideTyping();
    addBot("صار خطأ في الاتصال. تأكد أن الخادم شغّال ومفتاح Claude موجود.");
  }
}

// ===== ربط الأحداث =====
$("open-meraah").addEventListener("click", openMeraah);
$("mrah-close").addEventListener("click", closeMeraah);
$("mrah-reset").addEventListener("click", () => { startConversation(); $("mrah-input").focus(); });
$("mrah-form").addEventListener("submit", (e) => {
  e.preventDefault();
  const input = $("mrah-input");
  const text = input.value.trim();
  if (!text) return;
  input.value = "";
  sendMessage(text);
});

// ===== تصغير إطار الجهاز تلقائياً ليناسب ارتفاع الشاشة =====
function fitDevice() {
  const bezel = document.querySelector(".bezel");
  if (!bezel) return;
  const NAT_H = 952, NAT_W = 468, margin = 56; // مقاس الإطار + هامش يشمل padding الصفحة
  const scale = Math.min(1, (window.innerHeight - margin) / NAT_H, (window.innerWidth - margin) / NAT_W);
  // zoom يصغّر الحجم الفعلي (لا البصري فقط) فتضبط المركزة بدون طفحان
  bezel.style.zoom = scale;
}
window.addEventListener("resize", fitDevice);
fitDevice();

loadState();
