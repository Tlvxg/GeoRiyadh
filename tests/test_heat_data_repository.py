"""Tests for HeatDataRepository."""

import pytest
from datetime import datetime, timedelta
from uuid import uuid4
from unittest.mock import MagicMock, patch

from app.repositories.heat_data import HeatDataRepository, get_heat_data_repository
from app.models.domain.heat_data import HeatData
from app.core.exceptions import DatabaseError


@pytest.fixture
def mock_supabase():
    """Mock Supabase client."""
    with patch('app.repositories.heat_data.get_supabase_client') as mock:
        yield mock.return_value


@pytest.fixture
def sample_heat_data_row():
    """Sample database row."""
    return {
        "id": str(uuid4()),
        "property_id": str(uuid4()),
        "source": "open_meteo",
        "data_type": "historical_weather",
        "value_json": {"temp": 45.5},
        "period_start": "2024-01-01",
        "period_end": "2024-12-31",
        "fetched_at": "2024-07-15T12:00:00Z"
    }


class TestHeatDataRepository:
    """Tests for HeatDataRepository."""

    def test_find_recent_returns_cached_data(self, mock_supabase, sample_heat_data_row):
        """Test finding recent cached data."""
        # Setup mock chain
        mock_response = MagicMock()
        mock_response.data = [sample_heat_data_row]

        mock_table = MagicMock()
        mock_table.select.return_value = mock_table
        mock_table.eq.return_value = mock_table
        mock_table.gte.return_value = mock_table
        mock_table.order.return_value = mock_table
        mock_table.limit.return_value = mock_table
        mock_table.execute.return_value = mock_response

        mock_supabase.table.return_value = mock_table

        repo = HeatDataRepository()
        repo._client = mock_supabase

        import asyncio
        result = asyncio.get_event_loop().run_until_complete(
            repo.find_recent(
                property_id=uuid4(),
                source="open_meteo",
                data_type="historical_weather",
                max_age_hours=168
            )
        )

        assert result is not None
        assert isinstance(result, HeatData)
        assert result.source == "open_meteo"

    def test_find_recent_returns_none_when_no_data(self, mock_supabase):
        """Test returns None when no cached data."""
        mock_response = MagicMock()
        mock_response.data = []

        mock_table = MagicMock()
        mock_table.select.return_value = mock_table
        mock_table.eq.return_value = mock_table
        mock_table.gte.return_value = mock_table
        mock_table.order.return_value = mock_table
        mock_table.limit.return_value = mock_table
        mock_table.execute.return_value = mock_response

        mock_supabase.table.return_value = mock_table

        repo = HeatDataRepository()
        repo._client = mock_supabase

        import asyncio
        result = asyncio.get_event_loop().run_until_complete(
            repo.find_recent(
                property_id=uuid4(),
                source="sentinel_hub",
                data_type="surface_temp",
                max_age_hours=24
            )
        )

        assert result is None

    def test_save_inserts_data(self, mock_supabase, sample_heat_data_row):
        """Test saving heat data."""
        mock_response = MagicMock()
        mock_response.data = [sample_heat_data_row]

        mock_table = MagicMock()
        mock_table.insert.return_value = mock_table
        mock_table.execute.return_value = mock_response

        mock_supabase.table.return_value = mock_table

        repo = HeatDataRepository()
        repo._client = mock_supabase

        import asyncio
        result = asyncio.get_event_loop().run_until_complete(
            repo.save(
                property_id=uuid4(),
                source="open_meteo",
                data_type="historical_weather",
                value_json={"temp": 45.5}
            )
        )

        assert result is not None
        mock_table.insert.assert_called_once()


def test_singleton_returns_same_instance():
    """Test get_heat_data_repository returns singleton."""
    import app.repositories.heat_data as module
    module._repository = None

    with patch('app.repositories.heat_data.get_supabase_client'):
        repo1 = get_heat_data_repository()
        repo2 = get_heat_data_repository()
        assert repo1 is repo2
