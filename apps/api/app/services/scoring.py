from __future__ import annotations

from app.models.schemas import Finding, GateConfig, GateStatus, Recommendation, ScoreBreakdown

SEVERITY_PENALTY = {
    "critical": 22,
    "high": 12,
    "medium": 6,
    "low": 2,
    "info": 0,
}


def compute_scores_and_gate(
    findings: list[Finding],
    gate_config: GateConfig,
) -> tuple[ScoreBreakdown, Recommendation, GateStatus, list[str], str]:
    """Calculates 5 independent quality scores + overall score + configurable Quality Gate."""
    security = 100
    code_quality = 100
    maintainability = 100
    performance = 100
    reliability = 100

    for f in findings:
        penalty = SEVERITY_PENALTY.get(f.severity, 0)
        if f.category in {"security", "dependency"}:
            security -= penalty
            reliability -= max(0, penalty // 3)
        elif f.category == "bug":
            reliability -= penalty
            code_quality -= max(0, penalty // 2)
        elif f.category == "performance":
            performance -= penalty
            maintainability -= max(0, penalty // 3)
        elif f.category == "quality":
            code_quality -= penalty
            maintainability -= penalty

    security = max(10, min(100, security))
    code_quality = max(10, min(100, code_quality))
    maintainability = max(10, min(100, maintainability))
    performance = max(10, min(100, performance))
    reliability = max(10, min(100, reliability))

    overall = round((security * 0.30) + (reliability * 0.25) + (code_quality * 0.20) + (maintainability * 0.15) + (performance * 0.10))

    scores = ScoreBreakdown(
        overall=overall,
        security=security,
        code_quality=code_quality,
        maintainability=maintainability,
        performance=performance,
        reliability=reliability,
    )

    # Gate evaluation (per PDF: default to blocking only on deterministic or configured thresholds)
    reasons: list[str] = []
    det_critical = [f for f in findings if f.severity == "critical" and f.is_deterministic]
    all_critical = [f for f in findings if f.severity == "critical"]
    secrets = [f for f in findings if f.source == "secret_scanner" and f.cwe in {"CWE-798", "CWE-321"}]
    high_issues = [f for f in findings if f.severity == "high"]

    if gate_config.block_on_secrets and secrets:
        reasons.append(f"Blocked: {len(secrets)} exposed secret(s) detected.")
    if gate_config.block_on_critical_deterministic and det_critical:
        reasons.append(f"Blocked: {len(det_critical)} critical deterministic security finding(s).")
    if gate_config.block_on_ai_only and all_critical and not det_critical:
        reasons.append(f"Blocked: {len(all_critical)} critical AI-detected finding(s).")
    if len(high_issues) > gate_config.max_high_issues:
        reasons.append(f"Blocked: {len(high_issues)} high-severity issues exceed limit ({gate_config.max_high_issues}).")
    if overall < gate_config.min_overall_score:
        reasons.append(f"Blocked: Overall score {overall}/100 is below threshold ({gate_config.min_overall_score}/100).")

    if reasons:
        gate_status: GateStatus = "fail"
        recommendation: Recommendation = "request_changes"
    elif all_critical or high_issues:
        gate_status = "neutral"
        recommendation = "comment"
    else:
        gate_status = "pass"
        recommendation = "approve"

    if not findings:
        summary = "No bugs, security vulnerabilities, or quality issues were detected. This PR is safe to merge."
    else:
        crit_n = len(all_critical)
        high_n = len(high_issues)
        summary = (
            f"Found {len(findings)} actionable finding(s) "
            f"({crit_n} critical, {high_n} high). "
            f"Overall quality score: {overall}/100. Gate: {gate_status.upper()}."
        )

    return scores, recommendation, gate_status, reasons, summary
