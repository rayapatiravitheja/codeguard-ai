from __future__ import annotations

from app.db.supabase_client import get_supabase_admin
from app.models.schemas import ReviewReport

DEFAULT_ORG_SLUG = "codeguard-default"
DEFAULT_ORG_NAME = "CodeGuard AI Default Org"


def _ensure_org_and_repo(sb, repo_full_name: str) -> tuple[str, str]:
    """Ensures a default organization and repository row exist and returns (org_id, repo_id)."""
    org_res = sb.table("organizations").select("id").eq("slug", DEFAULT_ORG_SLUG).limit(1).execute()
    if org_res.data:
        org_id = org_res.data[0]["id"]
    else:
        created_org = (
            sb.table("organizations")
            .insert({"name": DEFAULT_ORG_NAME, "slug": DEFAULT_ORG_SLUG})
            .execute()
        )
        org_id = created_org.data[0]["id"]

    repo_res = sb.table("repositories").select("id").eq("full_name", repo_full_name).limit(1).execute()
    if repo_res.data:
        repo_id = repo_res.data[0]["id"]
    else:
        created_repo = (
            sb.table("repositories")
            .insert({"organization_id": org_id, "full_name": repo_full_name})
            .execute()
        )
        repo_id = created_repo.data[0]["id"]

    return org_id, repo_id


def persist_review_to_supabase(report: ReviewReport) -> bool:
    """Persists a ReviewReport, its findings, and an audit log entry to Supabase."""
    sb = get_supabase_admin()
    if not sb:
        return False

    try:
        org_id, repo_id = _ensure_org_and_repo(sb, report.repo_full_name)

        sev_counts = {"critical": 0, "high": 0, "medium": 0, "low": 0, "info": 0}
        for f in report.findings:
            sev_counts[f.severity] = sev_counts.get(f.severity, 0) + 1

        rev_row = (
            sb.table("reviews")
            .upsert(
                {
                    "organization_id": org_id,
                    "repository_id": repo_id,
                    "head_sha": report.head_sha,
                    "pr_title": report.pr_title,
                    "ai_provider": report.ai_provider,
                    "ai_model": report.ai_model,
                    "overall_score": report.scores.overall,
                    "security_score": report.scores.security,
                    "code_quality_score": report.scores.code_quality,
                    "maintainability_score": report.scores.maintainability,
                    "performance_score": report.scores.performance,
                    "reliability_score": report.scores.reliability,
                    "recommendation": report.recommendation,
                    "gate_status": report.gate_status,
                    "gate_reasons": report.gate_reasons,
                    "summary": report.summary,
                    "findings_count": len(report.findings),
                    "critical_count": sev_counts["critical"],
                    "high_count": sev_counts["high"],
                    "medium_count": sev_counts["medium"],
                    "low_count": sev_counts["low"],
                    "info_count": sev_counts["info"],
                    "latency_ms": report.latency_ms,
                },
                on_conflict="repository_id,head_sha",
            )
            .execute()
        )
        review_uuid = rev_row.data[0]["id"]

        if report.findings:
            # Replace findings for this review UUID on re-run
            sb.table("review_findings").delete().eq("review_id", review_uuid).execute()
            sb.table("review_findings").insert(
                [
                    {
                        "organization_id": org_id,
                        "review_id": review_uuid,
                        "file_path": f.file_path,
                        "line_number": f.line_number,
                        "diff_position": f.diff_position,
                        "category": f.category,
                        "severity": f.severity,
                        "confidence": f.confidence,
                        "source": f.source,
                        "is_deterministic": f.is_deterministic,
                        "rule_id": f.rule_id,
                        "cwe": f.cwe,
                        "issue": f.issue,
                        "explanation": f.explanation,
                        "suggested_fix": f.suggested_fix,
                        "evidence": f.evidence,
                        "fingerprint": f.fingerprint,
                        "status": f.status,
                    }
                    for f in report.findings
                ]
            ).execute()

        sb.table("audit_logs").insert(
            {
                "organization_id": org_id,
                "actor_label": f"{report.ai_provider}:{report.ai_model}",
                "action": "review.completed",
                "resource_type": "review",
                "resource_id": review_uuid,
                "metadata": {
                    "repo": report.repo_full_name,
                    "pr_number": report.pr_number,
                    "overall_score": report.scores.overall,
                    "gate_status": report.gate_status,
                    "findings_count": len(report.findings),
                },
            }
        ).execute()

        sb.table("usage_records").insert(
            {
                "organization_id": org_id,
                "repository_id": repo_id,
                "review_id": review_uuid,
                "ai_provider": report.ai_provider,
                "ai_model": report.ai_model,
                "agent_name": "multi_agent_orchestrator",
                "prompt_tokens": report.prompt_tokens,
                "completion_tokens": report.completion_tokens,
                "total_tokens": report.prompt_tokens + report.completion_tokens,
                "estimated_cost_usd": report.estimated_cost_usd,
                "latency_ms": report.latency_ms,
            }
        ).execute()

        return True
    except Exception as exc:
        print(f"[supabase] persist_review_to_supabase failed: {exc}")
        return False


def fetch_reviews_from_supabase(limit: int = 30) -> list[dict] | None:
    """Loads persisted reviews + findings from Supabase for the dashboard."""
    sb = get_supabase_admin()
    if not sb:
        return None
    try:
        repos_res = sb.table("repositories").select("id,full_name").execute()
        repo_names = {r["id"]: r["full_name"] for r in (repos_res.data or [])}

        revs_res = (
            sb.table("reviews")
            .select("*")
            .order("created_at", desc=True)
            .limit(limit)
            .execute()
        )
        rows = revs_res.data or []
        if not rows:
            return []

        rev_ids = [r["id"] for r in rows]
        findings_res = sb.table("review_findings").select("*").in_("review_id", rev_ids).execute()
        findings_by_rev: dict[str, list[dict]] = {}
        for f in findings_res.data or []:
            findings_by_rev.setdefault(f["review_id"], []).append(
                {
                    "id": f["id"],
                    "file_path": f["file_path"],
                    "line_number": f["line_number"],
                    "diff_position": f.get("diff_position"),
                    "category": f["category"],
                    "severity": f["severity"],
                    "confidence": float(f["confidence"]),
                    "source": f["source"],
                    "is_deterministic": bool(f.get("is_deterministic")),
                    "rule_id": f.get("rule_id"),
                    "cwe": f.get("cwe"),
                    "issue": f["issue"],
                    "explanation": f["explanation"],
                    "suggested_fix": f.get("suggested_fix"),
                    "evidence": f["evidence"],
                    "fingerprint": f["fingerprint"],
                    "status": f.get("status", "open"),
                }
            )

        out: list[dict] = []
        for r in rows:
            out.append(
                {
                    "id": r["id"],
                    "repo_full_name": repo_names.get(r["repository_id"], "unknown/repo"),
                    "pr_number": 0,
                    "pr_title": r["pr_title"],
                    "head_sha": r["head_sha"],
                    "ai_provider": r["ai_provider"],
                    "ai_model": r["ai_model"],
                    "scores": {
                        "overall": r["overall_score"],
                        "security": r["security_score"],
                        "code_quality": r["code_quality_score"],
                        "maintainability": r["maintainability_score"],
                        "performance": r["performance_score"],
                        "reliability": r["reliability_score"],
                    },
                    "recommendation": r["recommendation"],
                    "gate_status": r["gate_status"],
                    "gate_reasons": r.get("gate_reasons") or [],
                    "summary": r["summary"],
                    "findings": findings_by_rev.get(r["id"], []),
                    "analyzers_run": [],
                    "prompt_tokens": 0,
                    "completion_tokens": 0,
                    "estimated_cost_usd": 0.0,
                    "latency_ms": r.get("latency_ms", 0),
                    "created_at": r["created_at"],
                }
            )
        return out
    except Exception as exc:
        print(f"[supabase] fetch_reviews_from_supabase failed: {exc}")
        return None


def fetch_audit_logs_from_supabase(limit: int = 50) -> list[dict] | None:
    """Loads persisted audit logs from Supabase."""
    sb = get_supabase_admin()
    if not sb:
        return None
    try:
        res = (
            sb.table("audit_logs")
            .select("*")
            .order("created_at", desc=True)
            .limit(limit)
            .execute()
        )
        return res.data or []
    except Exception as exc:
        print(f"[supabase] fetch_audit_logs_from_supabase failed: {exc}")
        return None


def fetch_repositories_from_supabase() -> list[dict] | None:
    """Loads repositories with review counts and latest overall score."""
    sb = get_supabase_admin()
    if not sb:
        return None
    try:
        repos_res = sb.table("repositories").select("*").order("created_at", desc=True).execute()
        revs_res = sb.table("reviews").select("repository_id,overall_score").execute()
        stats: dict[str, list[int]] = {}
        for rv in revs_res.data or []:
            stats.setdefault(rv["repository_id"], []).append(int(rv["overall_score"]))

        out: list[dict] = []
        for r in repos_res.data or []:
            scores = stats.get(r["id"], [])
            out.append(
                {
                    "id": r["id"],
                    "full_name": r["full_name"],
                    "default_branch": r.get("default_branch", "main"),
                    "is_active": bool(r.get("is_active", True)),
                    "is_private": bool(r.get("is_private", True)),
                    "reviews_count": len(scores),
                    "avg_score": round(sum(scores) / len(scores)) if scores else None,
                    "created_at": r["created_at"],
                }
            )
        return out
    except Exception as exc:
        print(f"[supabase] fetch_repositories_from_supabase failed: {exc}")
        return None


def upsert_repository_in_supabase(full_name: str, default_branch: str = "main") -> dict | None:
    sb = get_supabase_admin()
    if not sb:
        return None
    org_id, repo_id = _ensure_org_and_repo(sb, full_name)
    res = (
        sb.table("repositories")
        .update({"default_branch": default_branch, "is_active": True})
        .eq("id", repo_id)
        .execute()
    )
    return res.data[0] if res.data else {"id": repo_id, "organization_id": org_id, "full_name": full_name}


def toggle_repository_in_supabase(repo_id: str, is_active: bool) -> dict | None:
    sb = get_supabase_admin()
    if not sb:
        return None
    res = sb.table("repositories").update({"is_active": is_active}).eq("id", repo_id).execute()
    return res.data[0] if res.data else None


def is_delivery_seen_in_supabase(delivery_id: str) -> bool:
    """Checks persistent review_jobs table for duplicate webhook delivery IDs."""
    if not delivery_id:
        return False
    sb = get_supabase_admin()
    if not sb:
        return False
    try:
        res = sb.table("review_jobs").select("id").eq("delivery_id", delivery_id).limit(1).execute()
        return bool(res.data)
    except Exception:
        return False


def record_review_job_in_supabase(
    repo_full_name: str,
    delivery_id: str,
    event_type: str,
    action: str | None,
    head_sha: str,
    status: str = "queued",
) -> None:
    """Records webhook delivery in review_jobs for durable idempotency & observability."""
    if not delivery_id:
        return
    sb = get_supabase_admin()
    if not sb:
        return
    try:
        org_id, repo_id = _ensure_org_and_repo(sb, repo_full_name)
        sb.table("review_jobs").upsert(
            {
                "organization_id": org_id,
                "repository_id": repo_id,
                "delivery_id": delivery_id,
                "event_type": event_type,
                "action": action,
                "head_sha": head_sha,
                "status": status,
            },
            on_conflict="delivery_id",
        ).execute()
    except Exception as exc:
        print(f"[supabase] record_review_job_in_supabase failed: {exc}")


def fetch_usage_summary_from_supabase() -> dict | None:
    """Aggregates AI token usage, estimated cost, and average latency."""
    sb = get_supabase_admin()
    if not sb:
        return None
    try:
        res = sb.table("usage_records").select("total_tokens,estimated_cost_usd,latency_ms").execute()
        rows = res.data or []
        total_tokens = sum(int(r.get("total_tokens") or 0) for r in rows)
        total_cost = round(sum(float(r.get("estimated_cost_usd") or 0.0) for r in rows), 6)
        avg_latency = round(sum(int(r.get("latency_ms") or 0) for r in rows) / len(rows)) if rows else 0
        return {
            "runs": len(rows),
            "total_tokens": total_tokens,
            "total_cost_usd": total_cost,
            "avg_latency_ms": avg_latency,
        }
    except Exception:
        return None


def fetch_team_members_from_supabase() -> list[dict] | None:
    """Lists organization members and their RBAC roles."""
    sb = get_supabase_admin()
    if not sb:
        return None
    try:
        res = sb.table("organization_members").select("id,user_id,role,created_at").execute()
        members = res.data or []
        if not members:
            return []
        user_ids = [m["user_id"] for m in members]
        prof_res = sb.table("profiles").select("id,email,full_name,github_username").in_("id", user_ids).execute()
        profs = {p["id"]: p for p in (prof_res.data or [])}
        return [
            {
                "id": m["id"],
                "role": m["role"],
                "email": profs.get(m["user_id"], {}).get("email"),
                "full_name": profs.get(m["user_id"], {}).get("full_name"),
                "github_username": profs.get(m["user_id"], {}).get("github_username"),
                "created_at": m["created_at"],
            }
            for m in members
        ]
    except Exception:
        return None
