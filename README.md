# NUTRIVA

**Adaptive Nutrition Intelligence** — *Nutrition that adapts to you.*

An AI-assisted adaptive nutrition **decision-support prototype**. NUTRIVA builds
personalized nutrition recommendations from a user's health profile, medical
report signals, allergies, preferences, lifestyle, and — crucially — their
actual behaviour over time. It doesn't hand out a static daily plan; it observes
what happened and adapts what it recommends next.

> **Academic prototype.** NUTRIVA is a college major-project demonstration, not a
> medical or diagnostic service and not a replacement for a doctor. It does not
> diagnose, treat, or cure any condition. Do not upload a real person's real
> medical report — use the synthetic samples provided.

---

## Build status

**NUTRIVA V2 — complete, tested, and runnable (67 backend tests passing).**

V2 adds, on top of the V1 base below: a **Pantry** ("use what I have"), real
**meal-plan generation** with quantities, per-meal macros and instructions,
**meal customization** (edit quantity, remove, **swap** with safe alternatives,
**regenerate**), a **shopping list** (already-have vs need-to-buy), an expanded
onboarding (region, preferred cuisine, main concern, disliked foods, plus
pescatarian / build-muscle / gluten / sesame options), and the **critical gluten
hard-filter**: a gluten-allergic user is never shown wheat bread or wheat
chapati — even when they sit in their pantry — while naturally gluten-free items
(e.g. bajra roti) remain available. Meal generation is deterministic and draws
only from the safe pool (allergy → diet → dislikes → condition), so a swap or
regenerate can never introduce an unsafe food.

Navigation: **Home · My Health · My Plan · Track · Insights · Pantry** (Medical
Report and nutrition targets are reached from My Health).

### V1 base — all 10 phases complete.

| Phase | Scope | Status |
|------:|-------|--------|
| 1 | Project setup · design system · app shell · authentication | ✅ Done |
| 2 | DB models · profile · onboarding · allergies · conditions | ✅ Done |
| 3 | Food dataset · nutrition target engine · meal recommendations | ✅ Done |
| 4 | Medical report upload · PDF extraction · health signals | ✅ Done |
| 5 | Daily tracking · intelligence dashboard | ✅ Done |
| 6 | Habit Learning Engine | ✅ Done |
| 7 | Adaptive Recovery Engine | ✅ Done |
| 8 | Gemini explanation layer (+ deterministic fallback) | ✅ Done |
| 9 | Testing (54 passing) · error/empty states · responsive | ✅ Done |
| 10 | Deployment files · docs | ✅ Done |

The complete demonstration journey works end to end: create account → onboarding
assessment → upload a sample medical report → extracted health signals → personalized
targets → allergy-safe, condition-aware meal plan → log meals & water → dashboard
updates → habit patterns detected → miss a target → **Adaptive Recovery** redistributes
it across upcoming days → the plan adapts, and you can inspect **why** at every step.

> **Tip for a quick demo/viva:** sign in and click **"Load demo data"** on the
> dashboard. It seeds several days of tracking (with a deliberate protein gap),
> creates an active recovery event, detects habit patterns, and attaches a sample
> report — so the whole system is alive without entering a week of data by hand.

### The four engines (viva-ready, each its own module)

1. **Health Analysis** (`app/engines/health_analysis.py`) — PyMuPDF text extraction
   + deterministic marker parsing (HbA1c, glucose, hemoglobin, cholesterol, LDL, HDL,
   creatinine, vitamin D) with reference-range status. Markers in `app/rules/markers.py`.
2. **Nutrition Intelligence** (`app/engines/nutrition_engine.py` +
   `recommendation_engine.py`): Mifflin-St Jeor BMR → TDEE → goal → protein → carbs/fat
   → fibre → hydration; then the recommendation pipeline **(1) allergy hard-filter →
   (2) diet hard-filter → (3) condition scoring → (4) nutritional fit → (5) rank**.
   Steps 1–2 are non-negotiable safety filters.
3. **Habit Learning** (`app/engines/habit_engine.py`): transparent rules + statistics
   over recent days (protein gap, low hydration, skipped meals). Not an ML model.
4. **Adaptive Recovery** (`app/engines/recovery_engine.py`): nutrient-specific deficit
   redistribution with allocation factor, per-day cap, and decay. **Protein** carries
   forward; **calories** cautiously; **water is never banked** (safety guarantee).

AI (Gemini) is confined to `app/services/ai_service.py` and only ever *explains*
already-computed, already-safe data. No key → deterministic fallbacks; the app is
fully functional with AI off.

### Legacy per-phase notes

- **Targets** (`app/engines/nutrition_engine.py`): Mifflin-St Jeor BMR -> TDEE ->
  goal adjustment -> protein -> carbs/fat -> fibre -> hydration. Every constant is
  documented in `app/rules/nutrition_config.py`. Transparent prototype heuristics.
- **Recommendations** (`app/engines/recommendation_engine.py`): a deliberate
  pipeline - **(1) allergy hard-filter -> (2) diet hard-filter -> (3) condition
  scoring -> (4) nutritional fit -> (5) rank**. Steps 1-2 are non-negotiable
  safety filters; an allergen or incompatible food can never surface. Condition
  rules live in `app/rules/conditions.py`.
- **Food dataset** (`app/data/foods.json`): 109 curated foods with macros,
  serving, dietary type, allergen tags and property tags. Extend by appending rows.

### Supported conditions & the four engines

The four conditions (spec §6) are chosen to exercise recommendation logic in
**both directions**: diabetes, hypertension, and high cholesterol are *restriction*
problems, while iron-deficiency/anaemia is a *boost* problem — the same engine
gets to pull a nutrient down and push one up.

---

## Architecture

Two cleanly separated services. **Deterministic logic is the core; AI is a thin
explanation layer on top that the app never depends on.**

```
Medical report → text extraction → structured health data → validation
      → deterministic safety rules (allergies, conditions)
      → nutrition target engine → habit engine → recovery engine
      → meal recommendation engine
      → Gemini: explanation & personalization ONLY (optional, with fallback)
```

The four viva engines each live in their own module under `backend/app/engines/`
(added Phase 3–7), so they are individually inspectable:

1. **Health Analysis Engine** — turns report-derived signals into profile inputs.
2. **Nutrition Intelligence Engine** — calculates targets, ranks meals.
3. **Habit Learning Engine** — transparent rule/statistics pattern detection.
4. **Adaptive Recovery Engine** — redistributes missed targets within safe,
   nutrient-specific limits.

Gemini is **never** the source of allergy safety, disease filtering, or any
numeric calculation. `GEMINI_API_KEY` unset → deterministic fallbacks run and
the app is fully functional.

### Tech stack

- **Frontend:** React 19 · Vite 6 · TypeScript · Tailwind CSS v4 · React Router 7 · Recharts · Geist (bundled)
- **Backend:** Python 3.11 · FastAPI · Pydantic v2 · SQLAlchemy 2 · JWT (PyJWT) · bcrypt
- **DB:** SQLite in dev; Postgres-ready (one env var to switch — see Deployment)

---

## Project structure

```
nutriva/
├── backend/
│   ├── app/
│   │   ├── main.py              # FastAPI app + CORS + table bootstrap
│   │   ├── core/                # config (env), security (bcrypt + JWT)
│   │   ├── db/                  # SQLAlchemy engine/session/Base
│   │   ├── models/              # ORM models (User now; more in Phase 2)
│   │   ├── schemas/             # Pydantic request/response models
│   │   ├── api/                 # thin HTTP routes (auth now)
│   │   ├── rules/               # allergy + condition config      (Phase 3)
│   │   ├── engines/             # the 4 engines                    (Phase 3–7)
│   │   ├── services/            # ai_service (Gemini + fallback)   (Phase 8)
│   │   └── utils/
│   ├── tests/                   # pytest (auth + security; 11 passing)
│   └── requirements.txt
└── frontend/
    └── src/
        ├── components/ui/       # design system (Button, Card, Pill, Field, ScoreRing…)
        ├── components/layout/   # Sidebar, BottomNav, AppShell, AuthShell
        ├── pages/               # Login, Register, Dashboard, Placeholder
        ├── context/             # AuthContext (session)
        ├── services/            # typed API client + auth service
        ├── lib/  types/  assets/
        └── index.css            # Tailwind v4 @theme — the brand tokens
```

---

## Running locally

### Easiest way (Windows): one double-click

From the project folder, **double-click `START-NUTRIVA.bat`**. It opens the
backend and frontend each in their own window (installing everything the first
time), then opens the app in your browser. To stop, close both windows.
You can also run just `run-backend.bat` or `run-frontend.bat` on their own.

### Manual way

Two terminals. **Backend first** (the frontend calls it).

### 1) Backend — http://localhost:8000

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate         # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env               # then set NUTRIVA_SECRET_KEY
uvicorn app.main:app --reload
```

API docs (Swagger UI) at http://localhost:8000/docs.

### 2) Frontend — http://localhost:5173

```bash
cd frontend
npm install
cp .env.example .env               # VITE_API_BASE_URL defaults to localhost:8000/api
npm run dev
```

Open http://localhost:5173, create an account, and you land in the app shell.

---

## Testing

```bash
cd backend && source .venv/bin/activate
pytest -q
```

Covers password hashing (never plaintext, salted, verifies), JWT round-trip and
tamper rejection, register/login success + failure, protected-route rejection,
**user isolation**, and Phase 2: profile upsert + retrieval, onboarding
completion flip, condition/allergen catalog validation (422 on bad keys), and
profile isolation between users. Engine tests (allergy hard-filter, target math,
recovery allocation, hydration safety, habit detection) arrive with those
engines in Phases 3–7. **18 tests passing.**

> **Upgrading an existing DB:** new tables are created automatically on startup,
> so a `nutriva.db` from Phase 1 keeps your account and just gains the new
> tables. If you ever want a clean slate, stop the backend and delete
> `backend/nutriva.db`, then sign up again.

---

## Environment variables

**Backend** (`backend/.env`, prefix `NUTRIVA_`):

| Var | Purpose | Default |
|-----|---------|---------|
| `NUTRIVA_SECRET_KEY` | JWT signing key — **set a strong value** | dev placeholder |
| `NUTRIVA_ACCESS_TOKEN_EXPIRE_MINUTES` | Token lifetime | 10080 (7 days) |
| `NUTRIVA_DATABASE_URL` | DB connection | `sqlite:///./nutriva.db` |
| `NUTRIVA_CORS_ORIGINS` | Allowed frontend origins (CSV) | localhost:5173 |
| `GEMINI_API_KEY` | Free Gemini key; blank ⇒ fallbacks | *(blank)* |
| `GEMINI_MODEL` | Model name | gemini-2.5-flash |

Generate a secret: `python -c "import secrets; print(secrets.token_urlsafe(48))"`

**Frontend** (`frontend/.env`): `VITE_API_BASE_URL` — the backend `/api` base.

---

## Deployment (free tier, ₹0)

- **Frontend → Vercel.** Set `VITE_API_BASE_URL` to your backend's public `/api`.
- **Backend → Render** free web service (a `render.yaml` blueprint and `Procfile`
  are included in `backend/`). Start command:
  `uvicorn app.main:app --host 0.0.0.0 --port $PORT`.
  ⚠️ Free instances **cold-start (~1 min after idle)** — hit the URL a few
  minutes before a live demo/viva to wake it.
- **Database → managed Postgres** (Neon or Supabase free tier). Set
  `NUTRIVA_DATABASE_URL=postgresql+psycopg://…` — **no code changes**. Add
  `psycopg[binary]` to `requirements.txt` when you switch (kept out by default so
  local SQLite installs stay light). A SQLite file on a free host's ephemeral disk
  is wiped on redeploy, so use Postgres for anything that must persist.
- A `frontend/vercel.json` is included (SPA rewrites + build config).
- Set `NUTRIVA_CORS_ORIGINS` to your Vercel URL.
- Tables are created on startup for the prototype; a production build would use
  Alembic migrations.

---

## Design language

Dark-first "calm clinical intelligence": ~70% dark neutrals, colour used
**semantically** (lime = brand/recovery, mint = nutrition, blue = health,
amber = attention, red = safety), generous whitespace, tabular figures for
metrics, restrained motion. All tokens live in `frontend/src/index.css`
(`@theme`). Swap the official logo by dropping the PNG into
`frontend/src/assets/` and updating `components/ui/Logo.tsx`.

---

*Built as an academic major project. Not for clinical use.*
