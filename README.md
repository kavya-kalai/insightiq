# InsightIQ — Autonomous Data Intelligence & Decision Support Platform

> **From Raw Data to Intelligent Decisions**

InsightIQ is a production full-stack web application that unifies automated data profiling, non-destructive cleaning, exploratory analysis, and an evidence-first AI analyst into one seamless workspace — built for the Final Round evaluation of CMR University's B.Tech CSE (Data Science) Product Development project.

---

## 🌐 Live Deployment

| Service | URL |
|---------|-----|
| **Frontend (React)** | https://insightiq-web.onrender.com |
| **Backend API (FastAPI)** | https://insightiq-api-nixg.onrender.com |
| **API Documentation** | https://insightiq-api-nixg.onrender.com/docs |

> **Free-tier cold start note:** The backend spins down after 15 min of inactivity. If the first request takes ~25 seconds, that is normal. Refresh once and it will respond instantly afterwards.

---

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                        USER BROWSER                             │
│         React 18 + TypeScript + Tailwind CSS + Plotly           │
│         Vite SPA — served from Render CDN (Static Site)         │
└──────────────────────────┬──────────────────────────────────────┘
                           │  HTTPS + JWT Bearer token
                           ▼
┌─────────────────────────────────────────────────────────────────┐
│                     FastAPI BACKEND                             │
│         Python 3.11 · Uvicorn · Docker on Render Web Service   │
│                                                                 │
│  Routers: auth · datasets · profiling · cleaning · eda ·       │
│           analyst · projects · compliance (DPDP)               │
│                                                                 │
│  core/ (framework-independent)                                  │
│    ingestion.py  profiler.py  cleaner.py  eda.py  analyst/     │
└──────────┬─────────────────────────┬───────────────────────────┘
           │                         │
           ▼                         ▼
┌─────────────────────┐   ┌─────────────────────────────────────┐
│  Supabase           │   │  Google Gemini 2.5 Flash API         │
│  PostgreSQL + RLS   │   │  Evidence-first query planning &     │
│  Private Storage    │   │  natural-language explanation        │
│  Auth (optional)    │   └─────────────────────────────────────┘
└─────────────────────┘
```

### Key Design Principle

**`core/` is 100% framework-independent.** It has zero imports from FastAPI, React, or Streamlit. Every algorithm — health scoring, cleaning recipes, EDA charts, AI planning — lives here and is tested in isolation. The API layer only wraps it.

---

## 📁 Project Structure

```
InsightIQ/
├── core/                        # Pure analytical engine (no framework deps)
│   ├── ingestion.py             # Upload validation, encoding fallback, type inference
│   ├── profiler.py              # 0–100 Health Score (completeness 30%, uniqueness 25%,
│   │                            #   validity 25%, uniformity 20%), anomaly detection
│   ├── cleaner.py               # Non-destructive cleaning recipes, before/after diffs,
│   │                            #   DatasetVersionManager (immutable version chain)
│   ├── eda.py                   # Statistical summaries, correlation matrix, auto-chart
│   └── analyst/
│       ├── schema.py            # ExecutionPlan Pydantic schema (5 operations whitelist)
│       ├── planner.py           # Gemini 2.5-flash → JSON plan; rule-based fallback
│       ├── validator.py         # Column existence + type safety checks
│       ├── executor.py          # Deterministic Pandas execution (no LLM-generated code)
│       └── explainer.py        # Gemini explanation of results; template fallback
│
├── backend/                     # FastAPI layer (wraps core/, never modifies it)
│   ├── main.py                  # App factory, CORS, rate limiting, routers
│   ├── config.py                # Settings from environment variables
│   ├── auth.py                  # PBKDF2 password hashing, PyJWT token lifecycle
│   ├── schemas.py               # Pydantic request/response models
│   ├── dependencies.py          # FastAPI dependency injection (DB, store)
│   ├── db/
│   │   ├── repository.py        # DatabaseRepository — SQLite fallback + Supabase cloud
│   │   └── supabase_client.py   # Supabase client factory
│   ├── migrations/
│   │   └── 001_initial_schema.sql  # 8 tables + RLS policies + storage bucket config
│   └── routers/
│       ├── health.py            # GET /health
│       ├── auth.py              # Register, login, logout, /me, DPDP export/erasure
│       ├── datasets.py          # Upload, list, versions, switch
│       ├── profiling.py         # Data health report
│       ├── cleaning.py          # Recipes, execute pipeline
│       ├── eda.py               # Summary stats, correlations, chart recommendation
│       ├── analyst.py           # AI question answering
│       ├── projects.py          # Project CRUD
│       └── compliance.py        # DPDP Act 2023 consent records
│
├── frontend/                    # React 18 + TypeScript + Tailwind CSS SPA
│   ├── src/
│   │   ├── api.ts               # Typed Axios client for all backend endpoints
│   │   ├── App.tsx              # Router + providers
│   │   ├── context/AuthContext  # JWT state, login/logout
│   │   ├── components/          # AppLayout, Sidebar, ProtectedRoute
│   │   └── pages/
│   │       ├── LoginPage        # Register / Login with JWT
│   │       ├── ProjectsPage     # Project grid + create modal
│   │       ├── DatasetsPage     # File upload dropzone + dataset list
│   │       ├── HealthPage       # 5 score cards + anomaly list + column table
│   │       ├── CleanPage        # Recipe checkboxes + before/after health delta
│   │       ├── EDAPage          # Plotly charts (numeric, categorical, correlation)
│   │       ├── AnalystPage      # Demo chips + AI answer with chart
│   │       └── VersionsPage     # Immutable version timeline + switch
│   └── vite.config.ts           # Vite + dev proxy
│
├── tests/                       # 61 pytest tests (all passing)
├── Dockerfile                   # Python 3.11-slim; CMD uvicorn ... --port $PORT
├── render.yaml                  # Render IaC: 2 services (backend Docker + static site)
├── .dockerignore
├── .env.example                 # Template for local development
└── requirements.txt
```

---

## ⚙️ Local Development Setup

### Prerequisites
- Python 3.10+
- Node.js 18+
- Git

### 1. Clone & install Python dependencies

```bash
git clone https://github.com/kavya-kalai/insightiq.git
cd insightiq
pip install -r requirements.txt
```

### 2. Configure environment variables

```bash
cp .env.example .env
# Edit .env and fill in:
#   GEMINI_API_KEY   — from https://aistudio.google.com
#   SUPABASE_URL     — from Supabase project Settings → API
#   SUPABASE_KEY     — anon/publishable key
#   SUPABASE_SERVICE_ROLE_KEY — secret key
#   JWT_SECRET       — any long random string
```

### 3. Run the FastAPI backend

```bash
uvicorn backend.main:app --reload --port 8000
# API docs: http://localhost:8000/docs
```

### 4. Run the React frontend

```bash
cd frontend
npm install
npm run dev
# App: http://localhost:5173
```

### 5. Run all tests

```bash
pytest tests/ -v
# Expected: 61 passed
```

---

## 🚀 Deployment (Render)

Both services are defined in [`render.yaml`](./render.yaml).

| Service | Type | Config |
|---------|------|--------|
| `insightiq-api` | Docker Web Service | `Dockerfile` at repo root; `$PORT` injected by Render |
| `insightiq-web` | Static Site | `cd frontend && npm install && npm run build`; publish `frontend/dist` |

**Required environment variables on Render (backend):**
`GEMINI_API_KEY`, `SUPABASE_URL`, `SUPABASE_KEY`, `SUPABASE_SERVICE_ROLE_KEY`, `JWT_SECRET`, `CORS_ORIGINS`

**Required environment variables on Render (frontend):**
`VITE_API_URL=https://insightiq-api-nixg.onrender.com`

---

## ✅ Feature Status

### DONE (deployed and working)

| Feature | Evidence |
|---------|----------|
| File upload (CSV/Excel, ≤ 25 MB) | `core/ingestion.py`, `POST /api/datasets/upload` |
| 0–100 Data Health Score | `core/profiler.py`, `GET /api/datasets/{id}/profile` |
| Non-destructive cleaning recipes | `core/cleaner.py`, `POST /api/datasets/{id}/cleaning/execute` |
| Dataset version manager | `core/cleaner.py::DatasetVersionManager`, `GET /api/datasets/{id}/versions` |
| Automated EDA (stats + charts) | `core/eda.py`, `GET /api/datasets/{id}/eda/summary` |
| Auto-chart recommendation | `core/eda.py::recommend_chart()` — 6 chart types |
| AI Analyst (5 operations) | `core/analyst/`, `POST /api/datasets/{id}/analyst/ask` |
| Gemini 2.5-flash integration | `core/analyst/planner.py` + rule-based fallback |
| JWT authentication | `backend/auth.py`, `/api/auth/register`, `/api/auth/login` |
| Project workspaces | `/api/projects` CRUD |
| Supabase PostgreSQL + RLS | `backend/db/repository.py`, `migrations/001_initial_schema.sql` |
| DPDP Act compliance | `/api/auth/data-export`, `/api/auth/account` DELETE |
| React SPA (8 pages) | `frontend/src/pages/` |
| Render deployment | Live at links above |
| 61 unit tests passing | `pytest tests/ -q` |

### PLANNED (architecture documented, not built)

| Feature | Reason deferred |
|---------|----------------|
| K-Means customer segmentation | Time constraint (1-week build window) |
| Sales forecasting (ARIMA/Prophet) | Time constraint |
| Multi-turn conversational memory | Requires session state store |
| Cross-dataset querying | Requires query federation layer |
| Geospatial heatmaps | Requires PostGIS or external map API |
| What-If Simulation Studio | Full sub-system; planned for 16-week roadmap |
| PostgreSQL connector (live DB sync) | Needs Supabase Edge Functions |

---

## 🔒 Security

- API keys only in environment variables — never committed
- File type and size validated server-side before any processing
- LLM **never** computes numbers and **never** runs generated code
- Parameterised queries; no raw SQL string interpolation
- Row Level Security on every Supabase table
- Dataset contents never logged

---

## 👥 Team

**CMR University — B.Tech CSE (Data Science), 2024–2028**

| Name | Role |
|------|------|
| Kavya K | Full-stack development, AI integration, deployment |
| *(Team Member 2)* | *(role)* |
| *(Team Member 3)* | *(role)* |

---

## 📄 License

Academic project — CMR University. Not licensed for commercial use.
