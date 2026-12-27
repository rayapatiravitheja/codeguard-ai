from __future__ import annotations

import time
import uuid

from app.config import get_settings
from app.db.repository import persist_review_to_supabase
from app.models.schemas import GateConfig, ReviewReport, ReviewRequest
from app.services.ai.factory import get_ai_provider
from app.services.ai.orchestrator import deduplicate_findings, run_multi_agent_review
from app.services.diff_analyzer import parse_all_diffs
from app.services.scoring import compute_scores_and_gate
from app.services.static_analyzers.eslint_runner import run_eslint
from app.services.static_analyzers.secret_scanner import scan_secrets_and_patterns
from app.services.static_analyzers.semgrep_runner import run_semgrep

# Local in-memory store (synced with Supabase whenever SUPABASE_URL + service role key are set)
REVIEWS_STORE: list[ReviewReport] = []
AUDIT_LOGS_STORE: list[dict] = []
SEEN_DELIVERIES: set[str] = set()


async def execute_review_pipeline(request: ReviewRequest) -> ReviewReport:
    start = time.perf_counter()
    settings = get_settings()
    gate_config = request.gate_config or GateConfig(ai_provider=settings.ai_provider)
    provider = get_ai_provider(request.ai_provider or gate_config.ai_provider)

    parsed_files = parse_all_diffs(request.files)
    analyzers_run = ["diff_analyzer", "secret_scanner"]

    # Deterministic SAST & secret analysis first
    sast_findings = scan_secrets_and_patterns(parsed_files)

    semgrep_findings, semgrep_ok = run_semgrep(parsed_files)
    if semgrep_ok:
        analyzers_run.append("semgrep")
        sast_findings.extend(semgrep_findings)

    eslint_findings, eslint_ok = run_eslint(parsed_files)
    if eslint_ok:
        analyzers_run.append("eslint")
        sast_findings.extend(eslint_findings)

    # Multi-agent AI review (Ollama local 0.40.26+ / Groq production)
    ai_findings, p_tok, c_tok, cost, ai_ok = await run_multi_agent_review(
        provider=provider,
        parsed_files=parsed_files,
        sast_anchors=sast_findings,
        pr_title=request.pr_title,
    )
    if ai_ok:
        analyzers_run.append(f"{provider.provider_name}_multi_agent")

    # Deduplicate + validate + score + quality gate
    combined = deduplicate_findings([*sast_findings, *ai_findings])
    scores, recommendation, gate_status, gate_reasons, summary = compute_scores_and_gate(
        combined, gate_config
    )
    latency_ms = int((time.perf_counter() - start) * 1000)

    report = ReviewReport(
        id=f"rev-{uuid.uuid4().hex[:10]}",
        repo_full_name=request.repo_full_name,
        pr_number=request.pr_number,
        pr_title=request.pr_title,
        head_sha=request.head_sha,
        ai_provider=provider.provider_name,
        ai_model=provider.model_name,
        scores=scores,
        recommendation=recommendation,
        gate_status=gate_status,
        gate_reasons=gate_reasons,
        summary=summary,
        findings=combined,
        analyzers_run=analyzers_run,
        prompt_tokens=p_tok,
        completion_tokens=c_tok,
        estimated_cost_usd=cost,
        latency_ms=latency_ms,
    )

    REVIEWS_STORE.insert(0, report)
    persist_review_to_supabase(report)
    AUDIT_LOGS_STORE.insert(
        0,
        {
            "id": f"aud-{uuid.uuid4().hex[:8]}",
            "action": "review.completed",
            "actor_label": f"{provider.provider_name}:{provider.model_name}",
            "resource_type": "review",
            "resource_id": report.id,
            "metadata": {
                "repo": report.repo_full_name,
                "pr_number": report.pr_number,
                "score": report.scores.overall,
                "gate_status": report.gate_status,
                "findings_count": len(report.findings),
            },
            "created_at": report.created_at,
        },
    )
    return report
