# CodeGuard AI — Database Design (Supabase PostgreSQL)

Migrations live in `supabase/migrations/`:
- `001_initial_schema.sql` — 13 tables, constraints, indexes, and triggers (`set_updated_at`, `handle_new_user`)
- `002_rls_policies.sql` — Row Level Security on every table + `is_org_member` / `has_org_role` helpers + PostgREST `GRANT`s

## Tables
| Table | Purpose |
| :--- | :--- |
| `profiles` | User profiles linked 1:1 to `auth.users` |
| `organizations` | Multi-tenant organizations & AI budget |
| `organization_members` | Org membership and RBAC role (`owner`, `admin`, `reviewer`, `developer`, `viewer`) |
| `github_installations` | GitHub App installations linked to orgs |
| `repositories` | Connected repos, branch, active state, and `gate_config` JSONB |
| `pull_requests` | PR metadata & `head_sha` tracking |
| `review_jobs` | Webhook delivery idempotency & async queue status |
| `reviews` | Review execution reports & 6 quality scores |
| `review_findings` | Individual deterministic + AI findings with fingerprints |
| `review_comments` | Published GitHub comments (deduplication across re-runs) |
| `review_rules` | Custom org/repo enforce & suppress policies |
| `audit_logs` | Security and review execution audit trail |
| `usage_records` | AI provider, model, token counts, cost, and latency |
