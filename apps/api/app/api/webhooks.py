from __future__ import annotations

import uuid

from fastapi import APIRouter, BackgroundTasks, HTTPException, Request

from app.config import get_settings
from app.db.repository import is_delivery_seen_in_supabase, record_review_job_in_supabase
from app.models.schemas import DiffFileInput, ReviewRequest
from app.services.github_service import (
    fetch_pr_files,
    get_installation_access_token,
    publish_check_run,
    publish_github_review,
)
from app.services.security_guards import verify_github_webhook_signature
from app.workers.review_worker import AUDIT_LOGS_STORE, SEEN_DELIVERIES, execute_review_pipeline

router = APIRouter(prefix="/api/webhooks", tags=["webhooks"])


async def _process_pr_webhook_job(
    installation_id: int | None,
    owner: str,
    repo_name: str,
    pr_number: int,
    head_sha: str,
    pr_title: str,
    pr_description: str,
) -> None:
    repo_full_name = f"{owner}/{repo_name}"
    token = ""
    files: list[DiffFileInput] = []

    if installation_id:
        try:
            token = await get_installation_access_token(installation_id)
            files = await fetch_pr_files(owner, repo_name, pr_number, token)
        except Exception as exc:
            print(f"[webhook] Failed to fetch PR files for {repo_full_name}#{pr_number}: {exc}")

    if not files:
        files = [DiffFileInput(path="README.md", status="modified", patch="+ // No diff returned from GitHub")]

    req = ReviewRequest(
        repo_full_name=repo_full_name,
        pr_number=pr_number,
        pr_title=pr_title,
        pr_description=pr_description,
        head_sha=head_sha,
        files=files,
    )
    report = await execute_review_pipeline(req)

    if token:
        try:
            review_pub = await publish_github_review(owner, repo_name, pr_number, head_sha, report, token)
            check_pub = await publish_check_run(owner, repo_name, head_sha, report, token)
            AUDIT_LOGS_STORE.insert(
                0,
                {
                    "id": f"pub-{uuid.uuid4().hex[:8]}",
                    "action": "github.review.published",
                    "actor_label": "codeguard-app",
                    "resource_type": "pull_request",
                    "resource_id": f"{repo_full_name}#{pr_number}",
                    "metadata": {"review": review_pub, "check_run": check_pub},
                },
            )
        except Exception as exc:
            print(f"[webhook] Failed to publish review to GitHub: {exc}")


@router.post("/github", status_code=202)
async def github_webhook(request: Request, background_tasks: BackgroundTasks):
    settings = get_settings()
    raw_body = await request.body()
    signature = request.headers.get("x-hub-signature-256")
    event = request.headers.get("x-github-event", "unknown")
    delivery_id = request.headers.get("x-github-delivery", "")

    if not verify_github_webhook_signature(raw_body, signature, settings.github_webhook_secret):
        raise HTTPException(status_code=401, detail="Invalid webhook HMAC-SHA256 signature")

    if delivery_id and (delivery_id in SEEN_DELIVERIES or is_delivery_seen_in_supabase(delivery_id)):
        return {"status": "duplicate_ignored", "delivery_id": delivery_id}
    if delivery_id:
        SEEN_DELIVERIES.add(delivery_id)

    payload = await request.json()
    if event == "ping":
        return {"status": "pong"}

    if event == "pull_request":
        action = payload.get("action")
        if action not in {"opened", "reopened", "synchronize", "ready_for_review"}:
            return {"status": "ignored", "reason": f"unsupported action: {action}"}

        pr = payload.get("pull_request", {})
        repo = payload.get("repository", {})
        full_name = repo.get("full_name", "unknown/repo")
        owner, repo_name = full_name.split("/", 1) if "/" in full_name else ("unknown", full_name)
        pr_number = int(pr.get("number", 0))
        head_sha = pr.get("head", {}).get("sha", "")
        installation_id = payload.get("installation", {}).get("id")

        record_review_job_in_supabase(full_name, delivery_id, event, action, head_sha, status="queued")
        AUDIT_LOGS_STORE.insert(
            0,
            {
                "id": f"wh-{delivery_id or uuid.uuid4().hex[:8]}",
                "action": f"webhook.pull_request.{action}",
                "actor_label": payload.get("sender", {}).get("login", "github"),
                "resource_type": "pull_request",
                "resource_id": f"{full_name}#{pr_number}",
                "metadata": {"delivery_id": delivery_id, "head_sha": head_sha, "installation_id": installation_id},
            },
        )
        background_tasks.add_task(
            _process_pr_webhook_job,
            installation_id,
            owner,
            repo_name,
            pr_number,
            head_sha,
            pr.get("title", "Pull Request"),
            pr.get("body") or "",
        )
        return {"status": "accepted", "delivery_id": delivery_id, "repo": full_name, "pr_number": pr_number}

    return {"status": "ignored", "event": event}
