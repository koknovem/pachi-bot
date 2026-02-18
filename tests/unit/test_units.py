"""Tests for units parser."""
import pytest

from src.utils.units import parse_amount


class TestParseAmount:
    """Test cases for parse_amount function."""

    def test_k_suffix(self):
        """Test k suffix (thousands)."""
        assert parse_amount("10k") == 10000
        assert parse_amount("10K") == 10000
        assert parse_amount("-5k") == -5000
        assert parse_amount("0k") == 0

    def test_m_suffix(self):
        """Test m suffix (millions)."""
        assert parse_amount("1m") == 1000000
        assert parse_amount("1M") == 1000000
        assert parse_amount("-2.5m") == -2500000
        assert parse_amount("0.5m") == 500000

    def test_decimal_k(self):
        """Test decimal values with k suffix."""
        assert parse_amount("5.5k") == 5500
        assert parse_amount("-12.5k") == -12500
        assert parse_amount("0.1k") == 100

    def test_no_suffix(self):
        """Test raw yen values without suffix."""
        assert parse_amount("500") == 500
        assert parse_amount("-1000") == -1000
        assert parse_amount("0") == 0

    def test_plus_prefix(self):
        """Test optional + prefix."""
        assert parse_amount("+10k") == 10000
        assert parse_amount("+500") == 500
        assert parse_amount(" +5k ") == 5000  # with whitespace

    def test_whitespace(self):
        """Test whitespace handling."""
        assert parse_amount("  10k  ") == 10000
        assert parse_amount("  -5k  ") == -5000

    def test_invalid_input(self):
        """Test invalid inputs return None."""
        assert parse_amount("") is None
        assert parse_amount("abc") is None
        assert parse_amount("10x") is None
        assert parse_amount("k") is None
        assert parse_amount("m") is None
        assert parse_amount("10.5.5k") is None
        assert parse_amount("--10k") is None

    def test_zero(self):
        """Test zero values."""
        assert parse_amount("0") == 0
        assert parse_amount("0k") == 0
        assert parse_amount("0m") == 0
        assert parse_amount("0.0k") == 0
