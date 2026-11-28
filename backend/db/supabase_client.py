"""InsightIQ Supabase Client Initialization & Connectivity Verification."""

from __future__ import annotations
import logging
from typing import Optional
from backend.config import settings

logger = logging.getLogger("insightiq.db")

_supabase_client = None


def is_supabase_configured() -> bool:
    """Check if valid Supabase URL and Key are configured in the environment."""
    return bool(
        settings.SUPABASE_URL
        and settings.SUPABASE_KEY
        and not settings.SUPABASE_URL.startswith("https://your-project-id")
    )


def get_supabase_client():
    """Returns the initialized Supabase client singleton if configured, or None."""
    global _supabase_client
    if _supabase_client is not None:
        return _supabase_client

    if not is_supabase_configured():
        return None

    try:
        from supabase import create_client, Client  # type: ignore

        key = settings.SUPABASE_SERVICE_ROLE_KEY or settings.SUPABASE_KEY
        _supabase_client = create_client(settings.SUPABASE_URL, key)
        logger.info("Successfully connected to Supabase PostgreSQL at %s", settings.SUPABASE_URL)
        return _supabase_client
    except Exception as exc:
        logger.warning("Could not initialize Supabase client: %s. Using local store.", exc)
        return None
