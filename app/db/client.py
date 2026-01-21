"""Supabase client singleton wrapper."""

from supabase import create_client, Client
from app.core.config import settings

_client: Client | None = None


def get_supabase_client() -> Client:
    """Get or create the Supabase client singleton.

    Returns:
        Supabase Client instance configured with project URL and key.
    """
    global _client
    if _client is None:
        _client = create_client(
            settings.supabase_url,
            settings.supabase_key
        )
    return _client
