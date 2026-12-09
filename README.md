# PlanArena - Event Manager AI

Three AI agents argue until your event plan survives. Give PlanArena an
event type, date, budget (INR) and guest count, and watch the debate:

- **Mastermind** breaks the event down and assigns every task to a role.
- **Workhorse** turns the breakdown into a concrete schedule, budget
  split and checklist.
- **Devil's Advocate** audits the plan - money, time, coverage - and
  sends weak work back for another round.

The plan that survives is rendered as a day-of timeline, a budget
breakdown with a donut chart, and a checklist you can tick off. The
whole debate is replayed live in the UI, round by round.

Built for **PromptWars x Syntax Squad** (9 Dec 2026).

## Live demo

**https://planarena.onrender.com**

(Free tier: the first load after ~15 idle minutes can take up to a minute
while the service wakes up.)

## Tech stack

- **Backend:** Python 3.11, Flask, Gunicorn
- **AI:** Google Gemini (`gemini-3.1-flash-lite`) through the REST API,
  JSON-mode responses, one system prompt per agent
- **Frontend:** hand-written HTML/CSS/JS (no build step), dark arena
  theme, English/Hindi UI toggle
- **Resilience:** if Gemini is unreachable or out of quota, a
  deterministic offline planner serves a complete reference plan, so
  the app can never break during a demo
- **Hosting:** Render free tier

## The agent loop

```
event brief
   |
   v
Mastermind  -> workstreams, owners, watchpoints
   |
   v
Workhorse   -> schedule + budget split (sums to the rupee) + checklist
   |
   v
Devil's Advocate -> APPROVE or REVISE with concrete issues
   |
   +-- REVISE: issues go back to the Mastermind, next round begins
   |
   max 2 rounds; every round is kept and replayed in the UI
```

If the model fails mid-debate (quota, network), the last completed
round's plan is returned instead of an error.

## Key prompts

The full system prompts live in [`prompts/`](prompts/). The rules that
do the heavy lifting:

- **Mastermind** (`prompts/mastermind.md`): "Assign every task to a
  named role, never to a vague 'team'. Flag the 2-3 biggest risks for
  this specific event."
- **Workhorse** (`prompts/workhorse.md`): "The budget must be split
  into 5-8 categories with rupee amounts that sum EXACTLY to the total
  budget... Include a contingency line of 5-10%."
- **Devil's Advocate** (`prompts/devils_advocate.md`): "Audit money,
  time and coverage. Verdict REVISE when there is at least one real,
  specific issue... Do not invent issues to look busy."

All three reply in strict JSON (`response_mime_type:
application/json`), which keeps the UI rendering deterministic.

## Run locally

```bash
python -m venv venv && source venv/bin/activate
pip install -r requirements.txt
export GEMINI_API_KEY="your-key"   # optional: without it the offline planner serves
gunicorn app:app --timeout 240 -w 1
# open http://localhost:8000
```

### Tests

```bash
pip install -r requirements-dev.txt
pytest -q    # 25 tests: validation, offline planner, agent loop, API
```

## Quality notes

- **Input validation** (`validation.py`): every field is checked and
  normalized server-side; event type is stripped of anything but
  letters, digits and basic punctuation; dates, budget and guests are
  range-checked.
- **Security:** the API key lives only in the `GEMINI_API_KEY`
  environment variable; it is never logged, never committed, never
  sent to the browser. No secrets in this repo.
- **Accessibility:** labelled inputs, `aria-live` debate feed, real tab
  semantics, keyboard-safe focus rings, `prefers-reduced-motion`
  support, print-friendly plan view.
- **Error handling:** Gemini timeouts and 429s retry with backoff;
  mid-debate failure degrades to the last good round; total failure
  degrades to the offline planner; the UI shows a clear banner in
  offline mode.

## Known limits

- Render's free tier sleeps after ~15 minutes idle; the first load
  after a nap takes up to a minute.
- A full two-round debate takes about 60-90 seconds because six model
  calls run in sequence.
- Gemini free-tier quota is limited; heavy use can tip the app into
  offline mode for a while.
