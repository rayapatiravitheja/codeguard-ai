# CodeGuard AI

An autonomous **AI-powered GitHub Pull Request Code Review & Security Platform** built from scratch. CodeGuard AI combines deterministic static analysis with multi-agent LLM reasoning to detect bugs, security vulnerabilities, exposed secrets, and code quality issues — posting **summary reviews, inline comments, and Quality Gate Check Runs** directly on GitHub.

---

## Key Features

- **Automated GitHub PR Reviews:** Listens to `pull_request` webhooks via a **GitHub App**, verifies raw-body HMAC-SHA256 signatures, tracks delivery idempotency in Supabase (`review_jobs`), fetches real PR diffs with short-lived installation tokens, and posts summary reviews + inline line-by-line comments + `CodeGuard AI / Quality Gate` Check Runs.
- **Hybrid Security & Code Analysis:** Runs deterministic secret & OWASP pattern scanning (SQL injection `CWE-89`, XSS `CWE-79`, hardcoded secrets `CWE-798`, `eval`/`exec` `CWE-95`, `shell=True` `CWE-78`, unverified JWT `CWE-347`) plus optional **Semgrep** and **ESLint** CLI runners.
- **Multi-Agent AI Engine (Local + Production):**
  - **Local:** **Ollama (`0.40.26+`)** — default `qwen2.5-coder:7b` (`$0.00` cost, private inference)
  - **Production:** **Groq** — default `llama-3.3-70b-versatile` (OpenAI-compatible API)
  - Concurrent specialized passes: **Bug**, **Security**, **Performance**, and **Quality** agents with diff line-number validation, confidence filtering, and deduplication.
- **5 Independent Quality Scores & Gate Engine:** Scores every PR on **Security**, **Code Quality**, **Maintainability**, **Performance**, and **Reliability** (plus **Overall**) with configurable blocking thresholds. Human review remains the final authority (never auto-merges).
- **Supabase Persistence & Multi-Tenant RBAC:** 13 PostgreSQL tables with **Row Level Security (RLS)**, organization roles (`owner`, `admin`, `reviewer`, `developer`, `viewer`), persistent review history, audit logs, and token/cost telemetry (`usage_records`).
- **Live React Dashboard:** Overview, Pull Requests (manual diff tester + scorecards + findings), Repositories (live Supabase CRUD + Active/Paused toggle), Security Center, Analytics (Recharts), Team, Audit Logs, Settings, Supabase Auth login, and GitHub OAuth account linking.

---

## Screenshots

### Overview
![Overview](Application%20images/01_overview.png)

### Pull Requests & Findings
![Pull Requests](Application%20images/02_pull_requests.png)

### Repositories (Live Supabase CRUD)
![Repositories](Application%20images/03_repositories.png)

### Security Center
![Security Center](Application%20images/04_security_center.png)

### Analytics (Recharts)
![Analytics](Application%20images/05_analytics.png)

### Audit Logs
![Audit Logs](Application%20images/06_audit_logs.png)

### Settings (AI Provider & Quality Gate)
![Settings](Application%20images/07_settings.png)

---

## Tech Stack

| Layer | Technology |
| :--- | :--- |
| **Frontend** | React 19, TypeScript, Vite 6, Tailwind CSS v4, Recharts, `lucide-react` |
| **Backend** | Python 3.12, FastAPI, Pydantic v2, Uvicorn, `httpx`, `PyJWT[crypto]` |
| **AI Engine** | Ollama (`0.40.26+`, local) & Groq (production) |
| **Database & Auth** | Supabase (PostgreSQL + Row Level Security + Supabase Auth) |
| **Static Analysis** | Deterministic Secret/OWASP Scanner + Semgrep CLI + ESLint CLI |
| **Version Control** | GitHub App (JWT installation tokens, webhooks, Checks API) + GitHub OAuth |

---

## Project Structure

```text
ai-code-review-bot/
├── apps/
│   ├── api/                        # Python + FastAPI backend
│   │   ├── app/
│   │   │   ├── api/                # health, webhooks, reviews, repos, github_oauth
│   │   │   ├── db/                 # supabase_client.py, repository.py
│   │   │   ├── models/             # Pydantic schemas
│   │   │   ├── services/
│   │   │   │   ├── ai/             # base, ollama_provider, groq_provider, factory, orchestrator
│   │   │   │   ├── static_analyzers/ # secret_scanner, semgrep_runner, eslint_runner
│   │   │   │   ├── diff_analyzer.py
│   │   │   │   ├── github_service.py
│   │   │   │   ├── scoring.py
│   │   │   │   └── security_guards.py
│   │   │   ├── workers/            # review_worker.py
│   │   │   ├── config.py
│   │   │   └── main.py
│   │   ├── tests/                  # pytest suite (10 passing tests)
│   │   ├── Dockerfile
│   │   └── requirements.txt
│   └── web/                        # React 19 + TypeScript + Vite dashboard
│       └── src/
│           ├── components/         # Sidebar, ScoreCard, FindingCard
│           ├── lib/                # api.ts, supabase.ts
│           ├── types/              # index.ts
│           └── App.tsx
├── supabase/
│   └── migrations/
│       ├── 001_initial_schema.sql  # 13 tables, constraints, indexes, triggers
│       └── 002_rls_policies.sql    # RLS policies + schema/table GRANTs
├── docs/
│   ├── ARCHITECTURE.md
│   ├── API_SPECIFICATION.md
│   ├── DATABASE_DESIGN.md
│   └── SECURITY.md
├── Application images/             # Live UI screenshots
├── docker-compose.yml
└── .env.example
```

---

## Setup & Running Locally (Windows PowerShell)

### 1. Environment Files
- Copy `.env.example` to **`.env`** in the project root and fill in:
  - `AI_PROVIDER=ollama` (or `groq` with `GROQ_API_KEY`)
  - `SUPABASE_URL`, `SUPABASE_ANON_KEY`, `SUPABASE_SERVICE_ROLE_KEY`
  - `GITHUB_APP_ID`, `GITHUB_CLIENT_ID`, `GITHUB_CLIENT_SECRET`, `GITHUB_PRIVATE_KEY` (single line with `\n`), `GITHUB_WEBHOOK_SECRET`
- Create **`apps/web/.env`** with **public** variables only:
  ```env
  VITE_API_URL=http://localhost:8000
  VITE_SUPABASE_URL=<your-supabase-url>
  VITE_SUPABASE_ANON_KEY=<your-supabase-anon-key>
  ```
  > Never put `SUPABASE_SERVICE_ROLE_KEY`, `GROQ_API_KEY`, or GitHub secrets/private keys in `apps/web/.env`.

### 2. Supabase Migrations
Open **Supabase → SQL Editor** and run in order:
1. `supabase/migrations/001_initial_schema.sql`
2. `supabase/migrations/002_rls_policies.sql`

### 3. Start Backend (`http://localhost:8000`)
```powershell
cd apps/api
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pip install "PyJWT[crypto]"
.\.venv\Scripts\uvicorn.exe app.main:app --reload --port 8000
```

### 4. Start Frontend (`http://localhost:5173`)
```powershell
cd apps/web
npm install
npm run dev -- --port 5173
```

### 5. Local GitHub Webhook Tunnel
```powershell
ngrok http 8000
```
Set your GitHub App **Webhook URL** to `https://<your-ngrok-domain>/api/webhooks/github` and **Callback URL** to `http://localhost:8000/api/auth/github/callback`.

---

## Testing & Verification

```powershell
# Backend unit & API smoke tests
cd apps/api
.\.venv\Scripts\pytest.exe -v

# Frontend type-check & production build
cd apps/web
npm run lint
npm run build
```

---

## Documentation
- [Architecture](docs/ARCHITECTURE.md)
- [API Specification](docs/API_SPECIFICATION.md)
- [Database Design](docs/DATABASE_DESIGN.md)
- [Security Controls](docs/SECURITY.md)

## Security Note
Never commit `.env`, `apps/web/.env`, or `*.pem` files. All secrets are excluded by `.gitignore`.

## License
Distributed under the [MIT License](LICENSE).
