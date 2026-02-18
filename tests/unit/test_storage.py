"""Tests for JSON storage."""
import tempfile
from pathlib import Path

import pytest

from src.storage.json_store import JSONStore


@pytest.fixture
def temp_data_dir():
    """Create a temporary data directory for tests."""
    with tempfile.TemporaryDirectory() as tmpdir:
        yield Path(tmpdir)


@pytest.fixture
def store(temp_data_dir):
    """Create a JSONStore instance with temporary directory."""
    return JSONStore(temp_data_dir)


class TestJSONStore:
    """Test cases for JSONStore."""

    def test_get_or_create_user_data_new(self, store):
        """Test creating new user data."""
        data = store.get_or_create_user_data("123", "456", "TestUser")
        assert data["version"] == 1
        assert data["user_id"] == "456"
        assert data["guild_id"] == "123"
        assert data["display_name"] == "TestUser"
        assert data["total"] == 0
        assert data["entries"] == []

    def test_get_or_create_user_data_existing(self, store):
        """Test getting existing user data."""
        store.get_or_create_user_data("123", "456", "TestUser")
        data = store.get_or_create_user_data("123", "456", "UpdatedName")
        assert data["display_name"] == "UpdatedName"
        assert data["user_id"] == "456"

    def test_add_entry(self, store):
        """Test adding entries."""
        store.add_entry("123", "456", 10000, "TestUser")
        total = store.get_user_total("123", "456")
        assert total == 10000

        store.add_entry("123", "456", -5000, "TestUser")
        total = store.get_user_total("123", "456")
        assert total == 5000

    def test_get_user_total_missing(self, store):
        """Test getting total for non-existent user."""
        total = store.get_user_total("123", "999")
        assert total == 0

    def test_get_leaderboard(self, store):
        """Test leaderboard."""
        store.add_entry("123", "user1", 50000, "User1")
        store.add_entry("123", "user2", 30000, "User2")
        store.add_entry("123", "user3", 70000, "User3")

        leaderboard = store.get_leaderboard("123", limit=10)
        assert len(leaderboard) == 3
        # Should be sorted descending
        assert leaderboard[0][2] == 70000  # user3
        assert leaderboard[1][2] == 50000  # user1
        assert leaderboard[2][2] == 30000  # user2

    def test_get_entries(self, store):
        """Test getting entries."""
        store.add_entry("123", "456", 10000, "TestUser")
        store.add_entry("123", "456", -5000, "TestUser")
        store.add_entry("123", "456", 20000, "TestUser")

        entries = store.get_entries("123", "456")
        assert len(entries) == 3

        last_two = store.get_entries("123", "456", last_n=2)
        assert len(last_two) == 2
        assert last_two[0]["amount"] == -5000
        assert last_two[1]["amount"] == 20000

    def test_undo_last(self, store):
        """Test undoing last entry."""
        store.add_entry("123", "456", 10000, "TestUser")
        store.add_entry("123", "456", -5000, "TestUser")
        assert store.get_user_total("123", "456") == 5000

        new_total = store.undo_last("123", "456")
        assert new_total == 10000
        assert store.get_user_total("123", "456") == 10000

    def test_undo_last_no_entries(self, store):
        """Test undoing when no entries exist."""
        result = store.undo_last("123", "999")
        assert result is None

    def test_reset_user(self, store):
        """Test resetting user."""
        store.add_entry("123", "456", 10000, "TestUser")
        store.add_entry("123", "456", -5000, "TestUser")
        assert store.get_user_total("123", "456") == 5000

        store.reset_user("123", "456", "TestUser")
        assert store.get_user_total("123", "456") == 0
        entries = store.get_entries("123", "456")
        assert len(entries) == 0
