from __future__ import annotations

import uuid
from urllib.parse import urlencode

import httpx
from fastapi import APIRouter, HTTPException
from fastapi.responses import RedirectResponse

from app.config import get_settings
from app.workers.review_worker import AUDIT_LOGS_STORE

router = APIRouter(prefix="/api/auth/github", tags=["auth"])


@router.get("/url")
async def get_github_oauth_url():
    settings = get_settings()
    redirect_uri = f"{settings.api_url.rstrip('/')}/api/auth/github/callback"
    params = urlencode(
        {
            "client_id": settings.github_client_id or "your-github-client-id",
            "redirect_uri": redirect_uri,
            "scope": "read:user repo",
        }
    )
    return {
        "url": f"https://github.com/login/oauth/authorize?{params}",
        "redirect_uri": redirect_uri,
    }


@router.get("/callback")
async def github_oauth_callback(code: str | None = None):
    settings = get_settings()
    if not code:
        raise HTTPException(status_code=400, detail="Missing OAuth code parameter")

    if not settings.github_client_id or not settings.github_client_secret:
        raise HTTPException(status_code=500, detail="GitHub OAuth client credentials are not configured")

    redirect_uri = f"{settings.api_url.rstrip('/')}/api/auth/github/callback"
    async with httpx.AsyncClient(timeout=20.0) as client:
        token_res = await client.post(
            "https://github.com/login/oauth/access_token",
            headers={"Accept": "application/json"},
            data={
                "client_id": settings.github_client_id,
                "client_secret": settings.github_client_secret,
                "code": code,
                "redirect_uri": redirect_uri,
            },
        )
        token_data = token_res.json()
        access_token = token_data.get("access_token")
        if not access_token:
            error_desc = token_data.get("error_description") or token_data.get("error") or "OAuth token exchange failed"
            raise HTTPException(status_code=400, detail=error_desc)

        user_res = await client.get(
            "https://api.github.com/user",
            headers={
                "Authorization": f"Bearer {access_token}",
                "Accept": "application/vnd.github+json",
            },
        )
        user_data = user_res.json() if user_res.status_code == 200 else {}
        github_login = user_data.get("login", "github-user")

    AUDIT_LOGS_STORE.insert(
        0,
        {
            "id": f"oauth-{uuid.uuid4().hex[:8]}",
            "action": "github.oauth.connected",
            "actor_label": github_login,
            "resource_type": "github_account",
            "resource_id": github_login,
            "metadata": {"scopes": token_data.get("scope", "")},
        },
    )

    params = urlencode({"github_connected": "1", "github_user": github_login})
    return RedirectResponse(url=f"{settings.web_url.rstrip('/')}/?{params}")
