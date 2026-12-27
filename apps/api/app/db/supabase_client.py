from __future__ import annotations

from functools import lru_cache

from app.config import get_settings


@lru_cache
def get_supabase_admin():
    """Returns server-side Supabase client if credentials are configured, else None."""
    settings = get_settings()
    if not settings.supabase_url or not settings.supabase_service_role_key:
        return None
    try:
        from supabase import create_client

        return create_client(settings.supabase_url, settings.supabase_service_role_key)
    except Exception:
        return None
