"""Tests for address normalization."""

import pytest
from app.services.normalizer import (
    normalize_address,
    extract_district,
    is_arabic_address,
)


class TestNormalizeAddress:
    """Tests for normalize_address function."""

    def test_lowercase(self):
        """Test that addresses are lowercased."""
        assert normalize_address("King Fahd Road") == "king fahd road"

    def test_whitespace_normalized(self):
        """Test that extra whitespace is collapsed."""
        assert normalize_address("King   Fahd    Road") == "king fahd road"
        assert normalize_address("  King Fahd Road  ") == "king fahd road"

    def test_riyadh_spelling_normalized(self):
        """Test that Riyadh spelling variations are normalized."""
        assert "riyadh" in normalize_address("Riyad, Saudi Arabia")
        assert "riyadh" in normalize_address("Riyadh, Saudi Arabia")

    def test_abbreviations_expanded(self):
        """Test that common abbreviations are expanded."""
        assert "road" in normalize_address("King Fahd Rd")
        assert "street" in normalize_address("Main St")

    def test_arabic_preserved(self):
        """Test that Arabic characters are preserved."""
        result = normalize_address("طريق الملك فهد، الرياض")
        assert "طريق" in result
        assert "الرياض" in result

    def test_empty_input(self):
        """Test empty input handling."""
        assert normalize_address("") == ""
        assert normalize_address("   ") == ""


class TestExtractDistrict:
    """Tests for extract_district function."""

    def test_arabic_district(self):
        """Test extraction of Arabic district name."""
        result = extract_district("حي العليا")
        assert result == "العليا"

    def test_english_district(self):
        """Test extraction of English district pattern."""
        result = extract_district("olaya district")
        assert result == "olaya"

    def test_al_pattern(self):
        """Test extraction of Al-X pattern."""
        result = extract_district("al-olaya")
        assert result is not None

    def test_no_district(self):
        """Test when no district is found."""
        result = extract_district("king fahd road")
        assert result is None


class TestIsArabicAddress:
    """Tests for is_arabic_address function."""

    def test_arabic_only(self):
        """Test pure Arabic address."""
        assert is_arabic_address("طريق الملك فهد") is True

    def test_english_only(self):
        """Test pure English address."""
        assert is_arabic_address("King Fahd Road") is False

    def test_mixed(self):
        """Test mixed Arabic/English address."""
        assert is_arabic_address("King Fahd Road الرياض") is True

    def test_empty(self):
        """Test empty string."""
        assert is_arabic_address("") is False
