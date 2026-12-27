from __future__ import annotations

import time

import httpx
import jwt

from app.config import get_settings
from app.models.schemas import DiffFileInput, ReviewReport
from app.services.security_guards import sanitize_markdown

GITHUB_API = "https://api.github.com"


def _headers(token: str) -> dict[str, str]:
    return {
        "Authorization": f"Bearer {token}",
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
    }


def create_app_jwt(app_id: str | None = None, private_key: str | None = None) -> str:
    """Mints a short-lived RS256 JWT for authenticating as the GitHub App."""
    settings = get_settings()
    resolved_app_id = app_id or settings.github_app_id
    resolved_key = (private_key or settings.github_private_key).replace("\\n", "\n").strip()
    if not resolved_app_id or not resolved_key:
        raise ValueError("GITHUB_APP_ID and GITHUB_PRIVATE_KEY must be configured.")

    now = int(time.time())
    payload = {
        "iat": now - 60,
        "exp": now + (9 * 60),
        "iss": resolved_app_id,
    }
    return jwt.encode(payload, resolved_key, algorithm="RS256")


async def get_installation_access_token(installation_id: int) -> str:
    """Exchanges a GitHub App JWT for a short-lived repository installation token."""
    app_jwt = create_app_jwt()
    url = f"{GITHUB_API}/app/installations/{installation_id}/access_tokens"
    async with httpx.AsyncClient(timeout=20.0) as client:
        res = await client.post(url, headers=_headers(app_jwt))
        res.raise_for_status()
        data = res.json()
    return data["token"]


async def fetch_pr_files(owner: str, repo: str, pr_number: int, token: str) -> list[DiffFileInput]:
    """Fetches changed PR files and unified patches from GitHub REST API."""
    if not token:
        return []
    url = f"{GITHUB_API}/repos/{owner}/{repo}/pulls/{pr_number}/files?per_page=100"
    async with httpx.AsyncClient(timeout=20.0) as client:
        res = await client.get(url, headers=_headers(token))
        res.raise_for_status()
        data = res.json()

    return [
        DiffFileInput(
            path=item["filename"],
            status=item.get("status", "modified"),
            patch=item.get("patch") or "",
        )
        for item in data
    ]


def build_pr_summary_markdown(report: ReviewReport) -> str:
    badge = "APPROVED" if report.gate_status == "pass" else "CHANGES REQUESTED" if report.gate_status == "fail" else "NEUTRAL"
    lines = [
        f"## CodeGuard AI — Automated Review ({badge})",
        "",
        sanitize_markdown(report.summary),
        "",
        "| Metric | Score |",
        "| :--- | :--- |",
        f"| **Overall Quality** | `{report.scores.overall}/100` |",
        f"| Security | `{report.scores.security}/100` |",
        f"| Code Quality | `{report.scores.code_quality}/100` |",
        f"| Maintainability | `{report.scores.maintainability}/100` |",
        f"| Performance | `{report.scores.performance}/100` |",
        f"| Reliability | `{report.scores.reliability}/100` |",
        "",
    ]
    if report.gate_reasons:
        lines.append("### Quality Gate Failures")
        for r in report.gate_reasons:
            lines.append(f"- {sanitize_markdown(r)}")
        lines.append("")
    if report.findings:
        lines.append(f"### Findings ({len(report.findings)})")
        for f in report.findings[:15]:
            lines.append(f"- **[{f.severity.upper()}]** `{f.file_path}:{f.line_number}` — {sanitize_markdown(f.issue)}")
    return "\n".join(lines)


async def publish_github_review(
    owner: str,
    repo: str,
    pr_number: int,
    head_sha: str,
    report: ReviewReport,
    token: str,
) -> dict:
    """Posts summary review + inline comments on GitHub PR."""
    if not token:
        return {"published": False, "reason": "missing_token"}

    event = (
        "APPROVE" if report.recommendation == "approve"
        else "REQUEST_CHANGES" if report.recommendation == "request_changes"
        else "COMMENT"
    )
    comments = [
        {
            "path": f.file_path,
            "line": f.line_number,
            "body": sanitize_markdown(
                f"**[{f.severity.upper()} · {f.category}] {f.issue}**\n\n{f.explanation}"
                + (f"\n\n**Suggested fix:** {f.suggested_fix}" if f.suggested_fix else "")
            ),
        }
        for f in report.findings[:25]
    ]

    url = f"{GITHUB_API}/repos/{owner}/{repo}/pulls/{pr_number}/reviews"
    payload = {
        "commit_id": head_sha,
        "body": build_pr_summary_markdown(report),
        "event": event,
        "comments": comments,
    }
    async with httpx.AsyncClient(timeout=20.0) as client:
        res = await client.post(url, headers=_headers(token), json=payload)
        return {"published": res.status_code < 300, "status_code": res.status_code}


async def publish_check_run(
    owner: str,
    repo: str,
    head_sha: str,
    report: ReviewReport,
    token: str,
) -> dict:
    """Publishes a GitHub Check Run reflecting the Quality Gate status."""
    if not token:
        return {"published": False, "reason": "missing_token"}

    conclusion = "success" if report.gate_status == "pass" else "failure" if report.gate_status == "fail" else "neutral"
    url = f"{GITHUB_API}/repos/{owner}/{repo}/check-runs"
    payload = {
        "name": "CodeGuard AI / Quality Gate",
        "head_sha": head_sha,
        "status": "completed",
        "conclusion": conclusion,
        "output": {
            "title": f"Overall Score: {report.scores.overall}/100 ({report.gate_status.upper()})",
            "summary": build_pr_summary_markdown(report),
        },
    }
    async with httpx.AsyncClient(timeout=20.0) as client:
        res = await client.post(url, headers=_headers(token), json=payload)
        return {"published": res.status_code < 300, "status_code": res.status_code}
