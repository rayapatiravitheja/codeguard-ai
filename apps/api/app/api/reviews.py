from __future__ import annotations

from fastapi import APIRouter, HTTPException

from app.db.repository import (
    fetch_audit_logs_from_supabase,
    fetch_reviews_from_supabase,
    fetch_team_members_from_supabase,
    fetch_usage_summary_from_supabase,
)
from app.models.schemas import ReviewReport, ReviewRequest
from app.workers.review_worker import AUDIT_LOGS_STORE, REVIEWS_STORE, execute_review_pipeline

router = APIRouter(prefix="/api", tags=["reviews"])


def _load_reviews() -> list[dict]:
    sb_rows = fetch_reviews_from_supabase()
    if sb_rows is not None and len(sb_rows) > 0:
        return sb_rows
    return [r.model_dump() for r in REVIEWS_STORE]


@router.post("/reviews/analyze", response_model=ReviewReport)
async def analyze_review(request: ReviewRequest):
    return await execute_review_pipeline(request)


@router.get("/reviews")
async def list_reviews():
    return {"reviews": _load_reviews()}


@router.get("/reviews/{review_id}")
async def get_review(review_id: str):
    for rev in _load_reviews():
        if rev["id"] == review_id:
            return rev
    raise HTTPException(status_code=404, detail="Review not found")


@router.get("/analytics")
async def get_analytics():
    reviews = _load_reviews()
    total_reviews = len(reviews)
    all_findings = [f for r in reviews for f in r["findings"]]
    sev_counts = {"critical": 0, "high": 0, "medium": 0, "low": 0, "info": 0}
    cat_counts: dict[str, int] = {}
    for f in all_findings:
        sev_counts[f["severity"]] = sev_counts.get(f["severity"], 0) + 1
        cat_counts[f["category"]] = cat_counts.get(f["category"], 0) + 1

    avg_overall = round(sum(r["scores"]["overall"] for r in reviews) / total_reviews) if total_reviews else 90
    avg_security = round(sum(r["scores"]["security"] for r in reviews) / total_reviews) if total_reviews else 92
    total_cost = round(sum(r.get("estimated_cost_usd", 0.0) for r in reviews), 6)

    usage = fetch_usage_summary_from_supabase() or {
        "runs": total_reviews,
        "total_tokens": 0,
        "total_cost_usd": total_cost,
        "avg_latency_ms": 0,
    }

    return {
        "total_reviews": total_reviews,
        "total_findings": len(all_findings),
        "avg_overall_score": avg_overall,
        "avg_security_score": avg_security,
        "total_cost_usd": usage["total_cost_usd"],
        "total_tokens": usage["total_tokens"],
        "avg_latency_ms": usage["avg_latency_ms"],
        "severity_counts": sev_counts,
        "category_counts": cat_counts,
        "recent_scores": [
            {
                "pr": r["pr_title"][:16],
                "overall": r["scores"]["overall"],
                "security": r["scores"]["security"],
                "findings": len(r["findings"]),
            }
            for r in reversed(reviews[:15])
        ],
    }


@router.get("/team")
async def list_team():
    members = fetch_team_members_from_supabase()
    return {"members": members or []}


@router.get("/audit-logs")
async def list_audit_logs():
    sb_logs = fetch_audit_logs_from_supabase()
    if sb_logs is not None and len(sb_logs) > 0:
        return {"logs": sb_logs}
    return {"logs": AUDIT_LOGS_STORE}
