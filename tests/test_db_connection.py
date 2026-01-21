"""Tests for database connection."""

import pytest
from app.db.client import get_supabase_client


def test_supabase_client_instantiates():
    """Test that Supabase client can be created."""
    client = get_supabase_client()
    assert client is not None


def test_supabase_client_is_singleton():
    """Test that multiple calls return the same client instance."""
    client1 = get_supabase_client()
    client2 = get_supabase_client()
    assert client1 is client2
