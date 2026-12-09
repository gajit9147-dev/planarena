/* PlanArena front end: form, debate replay, plan rendering, export. */
"use strict";

/* ---------- i18n ---------- */
const I18N = {
  en: {
    skipToMain: "Skip to main content",
    tagline: "Event Manager AI",
    headline: "Three AI agents argue until your event plan survives.",
    subhead: "Mastermind assigns, Workhorse builds, Devil's Advocate attacks the plan and sends it back. You get the schedule, budget split and checklist that made it out alive.",
    eventType: "Event type",
    eventTypePh: "e.g. College cultural fest",
    presetShaadi: "Shaadi",
    presetFest: "College Fest",
    presetBirthday: "Birthday",
    presetCorporate: "Corporate",
    date: "Date",
    budget: "Budget (₹)",
    guests: "Guests",
    submit: "Let the agents debate",
    thinking: "Agents are debating...",
    arenaTitle: "The Arena",
    agentM: "Breaks the event down and assigns every task.",
    agentW: "Builds the schedule, budget split and checklist.",
    agentD: "Attacks the plan and sends weak work back.",
    offlineBanner: "Live AI is unreachable right now; showing the built-in reference planner.",
    resultsTitle: "The plan that survived",
    tabSchedule: "Schedule",
    tabBudget: "Budget",
    tabChecklist: "Checklist",
    budgetCaption: "Budget split by category",
    thCategory: "Category",
    thAmount: "Amount",
    thWhy: "Why",
    thTotal: "Total",
    copyPlan: "Copy plan as text",
    downloadPlan: "Download .md",
    newPlan: "Plan another event",
    copied: "Plan copied to clipboard.",
    copyFailed: "Copy failed; use Download instead.",
    round: "Round",
    footer: "Built for PromptWars x Syntax Squad. Mastermind, Workhorse and Devil's Advocate are AI agents; always sanity-check the final plan yourself.",
    errNetwork: "Could not reach the planner. Check your connection and try again.",
    errGeneric: "Something went wrong. Please try again.",
  },
  hi: {
    skipToMain: "मुख्य सामग्री पर जाएँ",
    tagline: "इवेंट मैनेजर AI",
    headline: "तीन AI एजेंट तब तक बहस करते हैं जब तक आपका इवेंट प्लान पक्का न हो जाए।",
    subhead: "Mastermind काम बाँटता है, Workhorse प्लान बनाता है, Devil's Advocate गलतियाँ ढूँढकर प्लान वापस भेजता है। आपको मिलता है शेड्यूल, बजट और चेकलिस्ट।",
    eventType: "इवेंट का प्रकार",
    eventTypePh: "जैसे कॉलेज कल्चरल फेस्ट",
    presetShaadi: "शादी",
    presetFest: "कॉलेज फेस्ट",
    presetBirthday: "जन्मदिन",
    presetCorporate: "कॉर्पोरेट",
    date: "तारीख",
    budget: "बजट (₹)",
    guests: "मेहमान",
    submit: "एजेंटों की बहस शुरू करो",
    thinking: "एजेंट बहस कर रहे हैं...",
    arenaTitle: "अखाड़ा",
    agentM: "इवेंट को तोड़कर हर काम सौंपता है।",
    agentW: "शेड्यूल, बजट और चेकलिस्ट बनाता है।",
    agentD: "प्लान पर हमला करके कमजोर काम वापस भेजता है।",
    offlineBanner: "अभी लाइव AI उपलब्ध नहीं है; बिल्ट-इन रेफरेंस प्लानर दिखाया जा रहा है।",
    resultsTitle: "जो प्लान बच निकला",
    tabSchedule: "शेड्यूल",
    tabBudget: "बजट",
    tabChecklist: "चेकलिस्ट",
    budgetCaption: "श्रेणी के हिसाब से बजट",
    thCategory: "श्रेणी",
    thAmount: "रकम",
    thWhy: "क्यों",
    thTotal: "कुल",
    copyPlan: "प्लान टेक्स्ट में कॉपी करो",
    downloadPlan: ".md डाउनलोड करो",
    newPlan: "नया इवेंट प्लान करो",
    copied: "प्लान कॉपी हो गया।",
    copyFailed: "कॉपी नहीं हुआ; डाउनलोड इस्तेमाल करो।",
    round: "राउंड",
    footer: "PromptWars x Syntax Squad के लिए बनाया गया। Mastermind, Workhorse और Devil's Advocate AI एजेंट हैं; अंतिम प्लान खुद भी जाँच लें।",
    errNetwork: "प्लानर से संपर्क नहीं हो पाया। कनेक्शन जाँचकर फिर कोशिश करो।",
    errGeneric: "कुछ गड़बड़ हो गई। फिर कोशिश करो।",
  },
};

let lang = "en";
let lastResult = null;

const $ = (id) => document.getElementById(id);

function t(key) {
  return (I18N[lang] && I18N[lang][key]) || I18N.en[key] || key;
}

function applyLanguage(nextLang) {
  lang = nextLang;
  document.documentElement.lang = nextLang === "hi" ? "hi" : "en";
  document.querySelectorAll("[data-i18n]").forEach((el) => {
    el.textContent = t(el.dataset.i18n);
  });
  document.querySelectorAll("[data-i18n-ph]").forEach((el) => {
    el.placeholder = t(el.dataset.i18nPh);
  });
  ["en", "hi"].forEach((code) => {
    const btn = $("lang-" + code);
    const active = lang === code;
    btn.classList.toggle("active", active);
    btn.setAttribute("aria-pressed", String(active));
  });
  if (lastResult) {
    renderPlan(lastResult);
  }
}

/* ---------- helpers ---------- */
const DONUT_COLORS = ["#8b5cf6", "#14b8a6", "#f59e0b", "#38bdf8", "#f472b6", "#a3e635", "#fb923c", "#94a3b8"];

function formatINR(amount) {
  return "₹" + Number(amount || 0).toLocaleString("en-IN");
}

function reducedMotion() {
  return window.matchMedia("(prefers-reduced-motion: reduce)").matches;
}

function showFieldError(field, message) {
  const err = document.getElementById("err-" + field);
  const input = document.querySelector(`[name="${field}"]`);
  if (err) {
    err.textContent = message;
    err.hidden = false;
  }
  if (input) {
    input.setAttribute("aria-invalid", "true");
    if (err) input.setAttribute("aria-describedby", err.id);
    input.focus();
  }
}

function clearFieldErrors() {
  document.querySelectorAll(".field-error").forEach((el) => {
    el.hidden = true;
    el.textContent = "";
  });
  document.querySelectorAll("[aria-invalid]").forEach((el) => {
    el.removeAttribute("aria-invalid");
    el.removeAttribute("aria-describedby");
  });
}

/* ---------- debate replay ---------- */
function addMessage(feed, agent, roundNo, buildBody) {
  const msg = document.createElement("div");
  msg.className = "msg " + agent;

  const head = document.createElement("div");
  head.className = "msg-head";

  const speaker = document.createElement("span");
  speaker.className = "speaker";
  speaker.textContent =
    agent === "mastermind" ? "Mastermind" : agent === "workhorse" ? "Workhorse" : "Devil's Advocate";

  const badge = document.createElement("span");
  badge.className = "round-badge";
  badge.textContent = t("round") + " " + roundNo;

  head.appendChild(speaker);
  head.appendChild(badge);

  const body = document.createElement("div");
  body.className = "msg-body";
  buildBody(body);

  msg.appendChild(head);
  msg.appendChild(body);
  feed.appendChild(msg);
  msg.scrollIntoView({ behavior: reducedMotion() ? "auto" : "smooth", block: "nearest" });
  return msg;
}

function mastermindBody(body, data) {
  const streams = (data && data.workstreams) || [];
  const watch = (data && data.watchpoints) || [];
  const frag = document.createDocumentFragment();
  if (streams.length) {
    const ul = document.createElement("ul");
    streams.slice(0, 6).forEach((ws) => {
      const li = document.createElement("li");
      const strong = document.createElement("strong");
      strong.textContent = (ws.role || "") + ":";
      li.appendChild(strong);
      li.appendChild(document.createTextNode(" " + (ws.task || "")));
      ul.appendChild(li);
    });
    frag.appendChild(ul);
  }
  if (watch.length) {
    const p = document.createElement("p");
    p.textContent = "⚠ " + watch.slice(0, 3).join(" · ");
    frag.appendChild(p);
  }
  if (!streams.length && !watch.length) {
    const p = document.createElement("p");
    const tasks = (data && data.tasks) || [];
    p.textContent = tasks.length ? tasks.slice(0, 5).join(" · ") : JSON.stringify(data).slice(0, 220);
    frag.appendChild(p);
  }
  body.appendChild(frag);
}

function workhorseBody(body, summary) {
  const p = document.createElement("p");
  p.textContent = summary || "";
  body.appendChild(p);
}

function advocateBody(body, review, verdict) {
  const frag = document.createDocumentFragment();
  const comment = document.createElement("p");
  comment.textContent = (review && review.comment) || "";
  const badge = document.createElement("span");
  badge.className = "verdict " + (verdict === "REVISE" ? "revise" : "approve");
  badge.textContent = verdict === "REVISE" ? "REVISE" : "APPROVE";
  comment.appendChild(badge);
  frag.appendChild(comment);
  const issues = (review && review.issues) || [];
  if (issues.length) {
    const ul = document.createElement("ul");
    issues.slice(0, 5).forEach((issue) => {
      const li = document.createElement("li");
      li.textContent = issue;
      ul.appendChild(li);
    });
    frag.appendChild(ul);
  }
  body.appendChild(frag);
}

async function replayDebate(result) {
  const feed = document.getElementById("debate-feed");
  feed.replaceChildren();
  const pause = reducedMotion() ? 0 : 850;
  const wait = (ms) => new Promise((resolve) => setTimeout(resolve, ms));

  for (const round of result.rounds || []) {
    addMessage(feed, "mastermind", round.round, (body) => mastermindBody(body, round.mastermind));
    if (pause > 0) await wait(pause);
    addMessage(feed, "workhorse", round.round, (body) => workhorseBody(body, round.workhorse_summary));
    if (pause > 0) await wait(pause);
    addMessage(feed, "advocate", round.round, (body) => advocateBody(body, round.advocate, round.verdict));
    if (round.verdict === "REVISE" && pause > 0) {
      await wait(pause);
      const note = document.createElement("p");
      note.className = "typing";
      note.textContent = "…";
      feed.appendChild(note);
      await wait(pause);
      note.remove();
    }
  }
}

/* ---------- plan rendering ---------- */
function renderSchedule(plan) {
  const list = document.getElementById("schedule-list");
  const frag = document.createDocumentFragment();
  (plan.schedule || []).forEach((row) => {
    const li = document.createElement("li");
    const time = document.createElement("time");
    time.textContent = row.time || "";
    const div = document.createElement("div");
    const activity = document.createElement("div");
    activity.className = "activity";
    activity.textContent = row.activity || "";
    const meta = document.createElement("div");
    meta.className = "meta";
    meta.textContent = [row.owner, row.notes].filter(Boolean).join(" · ");
    div.appendChild(activity);
    if (meta.textContent) div.appendChild(meta);
    li.appendChild(time);
    li.appendChild(div);
    frag.appendChild(li);
  });
  list.replaceChildren(frag);
}

function renderBudget(plan, eventInfo) {
  const body = document.getElementById("budget-body");
  const donut = document.getElementById("budget-donut");
  const frag = document.createDocumentFragment();
  const rows = plan.budget || [];
  let total = 0;
  let angle = 0;
  const stops = [];
  const summaryParts = [];

  rows.forEach((row, index) => {
    const color = DONUT_COLORS[index % DONUT_COLORS.length];
    total += Number(row.amount_inr || 0);
    const tr = document.createElement("tr");
    const tdCat = document.createElement("td");
    const swatch = document.createElement("span");
    swatch.className = "swatch";
    swatch.style.background = color;
    swatch.setAttribute("aria-hidden", "true");
    tdCat.appendChild(swatch);
    tdCat.appendChild(document.createTextNode(row.category || ""));

    const tdAmt = document.createElement("td");
    tdAmt.textContent = formatINR(row.amount_inr) + " (" + (row.percent != null ? row.percent + "%" : "") + ")";
    const tdWhy = document.createElement("td");
    tdWhy.textContent = row.rationale || "";
    tr.appendChild(tdCat);
    tr.appendChild(tdAmt);
    tr.appendChild(tdWhy);
    frag.appendChild(tr);

    const pct = Number(row.percent || 0);
    stops.push(color + " " + angle + "% " + (angle + pct) + "%");
    angle += pct;
    if (row.category) summaryParts.push(row.category + " " + pct + "%");
  });

  body.replaceChildren(frag);
  donut.style.background = stops.length
    ? "conic-gradient(" + stops.join(", ") + ")"
    : "var(--bg-raised)";
  donut.setAttribute(
    "aria-label",
    summaryParts.length ? "Budget split: " + summaryParts.join(", ") : "Budget split chart"
  );
  document.getElementById("budget-total").textContent = formatINR(total || (eventInfo && eventInfo.budget_inr));
}

function checklistStorageKey(eventInfo) {
  return "planarena-checklist-" + (eventInfo ? [eventInfo.event_type, eventInfo.event_date].join("|") : "default");
}

function renderChecklist(plan, eventInfo) {
  const ul = document.getElementById("checklist");
  const frag = document.createDocumentFragment();
  let saved = {};
  try {
    saved = JSON.parse(localStorage.getItem(checklistStorageKey(eventInfo)) || "{}");
  } catch (e) {
    saved = {};
  }
  (plan.checklist || []).forEach((row, index) => {
    const li = document.createElement("li");
    const box = document.createElement("input");
    box.type = "checkbox";
    box.id = "check-" + index;
    box.checked = Boolean(saved[index]);
    const label = document.createElement("label");
    label.htmlFor = box.id;
    label.textContent = row.item || "";
    const due = document.createElement("span");
    due.className = "due";
    due.textContent = row.due_date ? "Due " + row.due_date : "";
    label.appendChild(due);
    const prio = document.createElement("span");
    prio.className = "priority " + (row.priority || "low");
    prio.textContent = row.priority || "low";

    box.addEventListener("change", () => {
      li.classList.toggle("done", box.checked);
      saved[index] = box.checked;
      try {
        localStorage.setItem(checklistStorageKey(eventInfo), JSON.stringify(saved));
      } catch (e) {
        /* storage full or blocked; checkbox still works for the session */
      }
    });
    li.classList.toggle("done", box.checked);
    li.appendChild(box);
    li.appendChild(label);
    li.appendChild(prio);
    frag.appendChild(li);
  });
  ul.replaceChildren(frag);
}

function renderPlan(result) {
  const plan = result.plan || {};
  document.getElementById("plan-summary").textContent = plan.summary || "";
  renderSchedule(plan);
  renderBudget(plan, result.event);
  renderChecklist(plan, result.event);
}

/* ---------- export ---------- */
function planAsMarkdown(result) {
  const plan = result.plan || {};
  const ev = result.event || {};
  const lines = [];
  lines.push("# PlanArena - " + (ev.event_type || "Event"));
  lines.push("");
  lines.push("- Date: " + (ev.event_date || ""));
  lines.push("- Budget: " + formatINR(ev.budget_inr));
  lines.push("- Guests: " + (ev.guests || ""));
  lines.push("");
  lines.push(plan.summary || "");
  lines.push("");
  lines.push("## Schedule");
  (plan.schedule || []).forEach((row) => {
    lines.push("- " + (row.time || "") + " - " + (row.activity || "") + (row.owner ? " (" + row.owner + ")" : ""));
  });
  lines.push("");
  lines.push("## Budget");
  (plan.budget || []).forEach((row) => {
    lines.push("- " + (row.category || "") + ": " + formatINR(row.amount_inr) + " - " + (row.rationale || ""));
  });
  lines.push("");
  lines.push("## Checklist");
  (plan.checklist || []).forEach((row) => {
    lines.push("- [ ] " + (row.item || "") + (row.due_date ? " (due " + row.due_date + ")" : ""));
  });
  lines.push("");
  return lines.join("\n");
}

/* ---------- form flow ---------- */
async function submitEvent(event) {
  event.preventDefault();
  clearFieldErrors();

  const form = document.getElementById("event-form");
  const submitBtn = document.getElementById("submit-btn");
  submitBtn.disabled = true;
  submitBtn.textContent = t("thinking");
  form.setAttribute("aria-busy", "true");

  const payload = {
    event_type: document.getElementById("event-type").value,
    event_date: document.getElementById("event-date").value,
    budget: document.getElementById("budget").value,
    guests: document.getElementById("guests").value,
    language: lang,
  };

  const controller = new AbortController();
  const timeoutId = setTimeout(() => controller.abort(), 90000);

  try {
    const response = await fetch("/api/plan", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
      signal: controller.signal,
    });
    const data = await response.json().catch(() => ({}));
    if (!response.ok) {
      showFieldError(data.field || "event_type", data.error || t("errGeneric"));
      return;
    }
    lastResult = data;

    const arena = document.getElementById("arena");
    const results = document.getElementById("results");
    arena.hidden = false;
    results.hidden = true;
    document.getElementById("mode-banner").hidden = data.mode !== "offline";
    arena.scrollIntoView({ behavior: reducedMotion() ? "auto" : "smooth" });

    await replayDebate(data);
    renderPlan(data);
    results.hidden = false;
    results.scrollIntoView({ behavior: reducedMotion() ? "auto" : "smooth" });
  } catch (err) {
    showFieldError("event_type", t("errNetwork"));
  } finally {
    clearTimeout(timeoutId);
    form.removeAttribute("aria-busy");
    submitBtn.disabled = false;
    submitBtn.textContent = t("submit");
  }
}

/* ---------- wire-up ---------- */
document.addEventListener("DOMContentLoaded", () => {
  document.getElementById("event-form").addEventListener("submit", submitEvent);
  document.getElementById("lang-en").addEventListener("click", () => applyLanguage("en"));
  document.getElementById("lang-hi").addEventListener("click", () => applyLanguage("hi"));

  document.querySelectorAll(".chip").forEach((chip) => {
    chip.addEventListener("click", () => {
      document.querySelectorAll(".chip").forEach((c) => c.classList.remove("selected"));
      chip.classList.add("selected");
      document.getElementById("event-type").value = chip.dataset.preset;
      document.getElementById("event-type").focus();
    });
  });

  // Tabs (click + WAI-ARIA arrow-key navigation)
  const tabs = Array.from(document.querySelectorAll(".tab"));
  function activateTab(tab) {
    tabs.forEach((other) => {
      const active = other === tab;
      other.classList.toggle("active", active);
      other.setAttribute("aria-selected", String(active));
      other.tabIndex = active ? 0 : -1;
    });
    ["schedule", "budget", "checklist"].forEach((name) => {
      document.getElementById("panel-" + name).hidden = tab.id !== "tab-" + name;
    });
  }
  tabs.forEach((tab, index) => {
    tab.addEventListener("click", () => activateTab(tab));
    tab.addEventListener("keydown", (e) => {
      let next = -1;
      if (e.key === "ArrowRight") next = (index + 1) % tabs.length;
      else if (e.key === "ArrowLeft") next = (index - 1 + tabs.length) % tabs.length;
      else if (e.key === "Home") next = 0;
      else if (e.key === "End") next = tabs.length - 1;
      if (next !== -1) {
        e.preventDefault();
        activateTab(tabs[next]);
        tabs[next].focus();
      }
    });
  });

  document.getElementById("copy-plan").addEventListener("click", async () => {
    const note = document.getElementById("copy-note");
    if (!lastResult) return;
    try {
      await navigator.clipboard.writeText(planAsMarkdown(lastResult));
      note.textContent = t("copied");
    } catch (err) {
      note.textContent = t("copyFailed");
    }
    note.hidden = false;
  });

  document.getElementById("download-plan").addEventListener("click", () => {
    if (!lastResult) return;
    const blob = new Blob([planAsMarkdown(lastResult)], { type: "text/markdown" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = "planarena-plan.md";
    a.click();
    URL.revokeObjectURL(url);
  });

  document.getElementById("new-plan").addEventListener("click", () => {
    document.getElementById("results").hidden = true;
    document.getElementById("arena").hidden = true;
    lastResult = null;
    document.getElementById("hero").scrollIntoView({ behavior: reducedMotion() ? "auto" : "smooth" });
    document.getElementById("event-type").focus();
  });

  // Default the date field to a sensible near-future day.
  const dateInput = document.getElementById("event-date");
  const soon = new Date(Date.now() + 30 * 24 * 60 * 60 * 1000);
  dateInput.value = soon.toISOString().slice(0, 10);
  dateInput.min = new Date().toISOString().slice(0, 10);
});
