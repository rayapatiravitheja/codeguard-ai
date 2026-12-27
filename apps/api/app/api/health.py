from __future__ import annotations

import shutil

from fastapi import APIRouter

from app.config import get_settings
from app.db.supabase_client import get_supabase_admin

router = APIRouter(prefix="/api", tags=["health"])


@router.get("/health")
async def health():
    settings = get_settings()
    return {
        "status": "ok",
        "service": "codeguard-ai-api",
        "ai_provider": settings.ai_provider,
        "ai_model": settings.groq_model if settings.ai_provider == "groq" else settings.ollama_model,
        "analyzers": {
            "secret_scanner": True,
            "semgrep": shutil.which("semgrep") is not None,
            "eslint": shutil.which("eslint") is not None,
        },
        "supabase_configured": get_supabase_admin() is not None,
    }
