from __future__ import annotations

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from app.db.repository import (
    fetch_repositories_from_supabase,
    toggle_repository_in_supabase,
    upsert_repository_in_supabase,
)

router = APIRouter(prefix="/api", tags=["repos"])


class RepoCreateRequest(BaseModel):
    full_name: str
    default_branch: str = "main"


class RepoToggleRequest(BaseModel):
    is_active: bool


@router.get("/repos")
async def list_repositories():
    rows = fetch_repositories_from_supabase()
    return {"repositories": rows or []}


@router.post("/repos")
async def add_repository(payload: RepoCreateRequest):
    full_name = payload.full_name.strip()
    if "/" not in full_name:
        raise HTTPException(status_code=400, detail="Repository must use owner/repo format")
    created = upsert_repository_in_supabase(full_name, payload.default_branch)
    if not created:
        raise HTTPException(status_code=503, detail="Supabase is not configured")
    return {"repository": created}


@router.patch("/repos/{repo_id}")
async def update_repository(repo_id: str, payload: RepoToggleRequest):
    updated = toggle_repository_in_supabase(repo_id, payload.is_active)
    if not updated:
        raise HTTPException(status_code=404, detail="Repository not found")
    return {"repository": updated}
