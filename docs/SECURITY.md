# CodeGuard AI — Security Controls

- **Webhook Integrity:** Raw-body HMAC-SHA256 verification using `hmac.compare_digest` (`401` on missing/invalid signature).
- **Replay Protection:** `X-GitHub-Delivery` deduplication prevents duplicate webhook processing.
- **Rate Limiting:** Per-IP sliding-window middleware (`120 req/min` on `/api/*`).
- **Prompt Injection Defense:** Untrusted PR diffs are sanitized and enclosed in `<untrusted_code_diff>` delimiters before LLM calls.
- **Secret Handling:** `SUPABASE_SERVICE_ROLE_KEY`, `GROQ_API_KEY`, `GITHUB_CLIENT_SECRET`, and `GITHUB_PRIVATE_KEY` stay strictly server-side in root `.env` (never in `apps/web/.env`).
- **Database Isolation:** Row Level Security (RLS) enabled on all 13 Supabase tables with `SECURITY DEFINER` membership checks.
- **Human-in-the-Loop:** CodeGuard AI never auto-merges PRs or pushes code changes directly.
