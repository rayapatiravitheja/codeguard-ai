# CodeGuard AI — Architecture

```text
GitHub PR / Webhook ──▶ FastAPI API (apps/api)
                           ├── HMAC-SHA256 verification + idempotency + rate limit
                           ├── Diff Analyzer (unified diff parser & line mapper)
                           ├── Static Analyzers (secret scanner, Semgrep, ESLint)
                           ├── Multi-Agent AI Engine (Ollama local 0.40.26 / Groq prod)
                           │     ├── Bug Detection Agent
                           │     ├── Security Agent
                           │     ├── Performance Agent
                           │     └── Quality Agent
                           ├── Scoring & Quality Gate (5 independent scores)
                           ├── GitHub Publisher (summary + inline comments + Check Run)
                           └── Supabase PostgreSQL (13 tables + RLS + usage_records)
                                      ▲
React 19 + TS Dashboard (apps/web) ───┘
```
