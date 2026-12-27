# CodeGuard AI — API Specification

Base URL (local): `http://localhost:8000`

| Method | Path | Description |
| :--- | :--- | :--- |
| `GET` | `/api/health` | Service status, active AI provider/model (`ollama`/`groq`), analyzer availability, Supabase connectivity |
| `POST` | `/api/webhooks/github` | GitHub App webhook ingress (raw-body HMAC-SHA256 verification, idempotency, async review job, `202 Accepted`) |
| `POST` | `/api/reviews/analyze` | Run synchronous SAST + multi-agent AI review on submitted diff files and persist to Supabase |
| `GET` | `/api/reviews` | List persisted reviews with nested findings |
| `GET` | `/api/reviews/{review_id}` | Fetch a single review report by ID |
| `GET` | `/api/repos` | List repositories with review counts and average overall score |
| `POST` | `/api/repos` | Add or upsert a repository (`owner/repo`) |
| `PATCH` | `/api/repos/{repo_id}` | Toggle repository active/paused status |
| `GET` | `/api/analytics` | Severity counts, category counts, recent PR scores, and AI token/cost telemetry |
| `GET` | `/api/audit-logs` | Persisted security and review audit log stream |
| `GET` | `/api/team` | List organization members and roles |
| `GET` | `/api/auth/github/url` | Generate GitHub OAuth authorization URL |
| `GET` | `/api/auth/github/callback` | Exchange OAuth code for token, log event, redirect to dashboard |
