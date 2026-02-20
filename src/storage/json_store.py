"""JSON-based storage for user pachinko timelines."""
import json
import threading
import time
from datetime import datetime
from pathlib import Path
from typing import List, Optional, Tuple
from zoneinfo import ZoneInfo

# JST timezone
JST = ZoneInfo("Asia/Tokyo")


class JSONStore:
    """Thread-safe JSON storage for user timelines."""

    def __init__(self, data_dir: Path):
        """
        Initialize storage with data directory.

        Args:
            data_dir: Root directory for data storage
        """
        self.data_dir = data_dir
        self.guilds_dir = data_dir / "guilds"
        self.guilds_dir.mkdir(parents=True, exist_ok=True)
        # Per-file locks: key is (guild_id, user_id)
        # Use RLock (reentrant lock) to allow nested lock acquisition
        self._locks: dict[Tuple[str, str], threading.RLock] = {}
        self._locks_lock = threading.Lock()

    def _get_lock(self, guild_id: str, user_id: str) -> threading.RLock:
        """Get or create a lock for a specific user file."""
        key = (guild_id, user_id)
        with self._locks_lock:
            if key not in self._locks:
                self._locks[key] = threading.RLock()
            return self._locks[key]

    def _get_user_file_path(self, guild_id: str, user_id: str) -> Path:
        """Get the file path for a user's timeline."""
        guild_dir = self.guilds_dir / str(guild_id) / "users"
        guild_dir.mkdir(parents=True, exist_ok=True)
        return guild_dir / f"{user_id}.json"

    def _load_user_data(self, guild_id: str, user_id: str) -> Optional[dict]:
        """Load user data from file, or None if not found."""
        file_path = self._get_user_file_path(guild_id, user_id)
        if not file_path.exists():
            return None
        try:
            with open(file_path, "r", encoding="utf-8") as f:
                return json.load(f)
        except (json.JSONDecodeError, IOError):
            return None

    def _save_user_data(self, guild_id: str, user_id: str, data: dict) -> None:
        """Save user data to file."""
        start_time = time.time()
        file_path = self._get_user_file_path(guild_id, user_id)
        print(f"[STORAGE] _save_user_data | file_path={file_path}")
        
        elapsed = time.time() - start_time
        print(f"[STORAGE] About to open file for writing | elapsed={elapsed:.3f}s")
        with open(file_path, "w", encoding="utf-8") as f:
            elapsed = time.time() - start_time
            print(f"[STORAGE] File opened, about to json.dump | elapsed={elapsed:.3f}s")
            json.dump(data, f, ensure_ascii=False, indent=2)
            elapsed = time.time() - start_time
            print(f"[STORAGE] json.dump completed | elapsed={elapsed:.3f}s")
        elapsed = time.time() - start_time
        print(f"[STORAGE] File closed | elapsed={elapsed:.3f}s")

    def get_or_create_user_data(
        self, guild_id: str, user_id: str, display_name: str
    ) -> dict:
        """
        Get existing user data or create new.

        Args:
            guild_id: Discord guild ID
            user_id: Discord user ID
            display_name: User display name

        Returns:
            User data dictionary
        """
        lock = self._get_lock(guild_id, user_id)
        with lock:
            data = self._load_user_data(guild_id, user_id)
            if data is None:
                data = {
                    "version": 1,
                    "user_id": str(user_id),
                    "guild_id": str(guild_id),
                    "display_name": display_name,
                    "total": 0,
                    "entries": [],
                }
                self._save_user_data(guild_id, user_id, data)
            else:
                # Update display_name if provided
                if display_name:
                    data["display_name"] = display_name
                    self._save_user_data(guild_id, user_id, data)
            return data

    def add_entry(
        self, guild_id: str, user_id: str, amount: int, display_name: str
    ) -> dict:
        """
        Add a new entry to user timeline.

        Args:
            guild_id: Discord guild ID
            user_id: Discord user ID
            amount: Amount in yen (positive or negative)
            display_name: User display name

        Returns:
            Updated user data dictionary
        """
        start_time = time.time()
        print(f"[STORAGE] add_entry started | guild_id={guild_id} | user_id={user_id} | amount={amount}")
        
        lock = self._get_lock(guild_id, user_id)
        elapsed = time.time() - start_time
        print(f"[STORAGE] Got lock | elapsed={elapsed:.3f}s")
        
        with lock:
            elapsed = time.time() - start_time
            print(f"[STORAGE] Acquired lock | elapsed={elapsed:.3f}s")
            
            elapsed = time.time() - start_time
            print(f"[STORAGE] About to get_or_create_user_data | elapsed={elapsed:.3f}s")
            data = self.get_or_create_user_data(guild_id, user_id, display_name)
            elapsed = time.time() - start_time
            print(f"[STORAGE] Got user data | elapsed={elapsed:.3f}s")
            
            # Create entry with JST timestamp
            now_jst = datetime.now(JST)
            entry = {
                "amount": amount,
                "at": now_jst.isoformat(),
            }
            data["entries"].append(entry)
            data["total"] += amount
            data["display_name"] = display_name
            
            elapsed = time.time() - start_time
            print(f"[STORAGE] About to save user data | elapsed={elapsed:.3f}s")
            self._save_user_data(guild_id, user_id, data)
            elapsed = time.time() - start_time
            print(f"[STORAGE] Saved user data | elapsed={elapsed:.3f}s")
            
            return data

    def get_user_total(self, guild_id: str, user_id: str) -> int:
        """
        Get user's current total.

        Args:
            guild_id: Discord guild ID
            user_id: Discord user ID

        Returns:
            Current total in yen, or 0 if user has no data
        """
        lock = self._get_lock(guild_id, user_id)
        with lock:
            data = self._load_user_data(guild_id, user_id)
            if data is None:
                return 0
            # Validate total matches sum of entries
            calculated_total = sum(e["amount"] for e in data.get("entries", []))
            return data.get("total", calculated_total)

    def get_leaderboard(
        self, guild_id: str, limit: int = 10
    ) -> List[Tuple[str, str, int]]:
        """
        Get leaderboard for a guild.

        Args:
            guild_id: Discord guild ID
            limit: Maximum number of entries to return

        Returns:
            List of (user_id, display_name, total) tuples, sorted by total descending
        """
        guild_dir = self.guilds_dir / str(guild_id) / "users"
        if not guild_dir.exists():
            return []

        leaderboard = []
        for user_file in guild_dir.glob("*.json"):
            try:
                with open(user_file, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    user_id = data.get("user_id", "")
                    display_name = data.get("display_name", "Unknown")
                    total = data.get("total", 0)
                    # Validate total
                    calculated_total = sum(e["amount"] for e in data.get("entries", []))
                    total = calculated_total if calculated_total != total else total
                    leaderboard.append((user_id, display_name, total))
            except (json.JSONDecodeError, IOError):
                continue

        # Sort by total descending
        leaderboard.sort(key=lambda x: x[2], reverse=True)
        return leaderboard[:limit]

    def get_entries(
        self, guild_id: str, user_id: str, last_n: Optional[int] = None
    ) -> List[dict]:
        """
        Get user's entries.

        Args:
            guild_id: Discord guild ID
            user_id: Discord user ID
            last_n: Number of recent entries to return (None for all)

        Returns:
            List of entry dictionaries
        """
        lock = self._get_lock(guild_id, user_id)
        with lock:
            data = self._load_user_data(guild_id, user_id)
            if data is None:
                return []
            entries = data.get("entries", [])
            if last_n is None:
                return entries
            return entries[-last_n:] if last_n > 0 else []

    def undo_last(self, guild_id: str, user_id: str) -> Optional[int]:
        """
        Remove the last entry for a user.

        Args:
            guild_id: Discord guild ID
            user_id: Discord user ID

        Returns:
            New total after undo, or None if no entries
        """
        lock = self._get_lock(guild_id, user_id)
        with lock:
            data = self._load_user_data(guild_id, user_id)
            if data is None or not data.get("entries"):
                return None

            entries = data["entries"]
            if not entries:
                return None

            # Remove last entry
            last_entry = entries.pop()
            amount = last_entry["amount"]
            data["total"] -= amount
            # Recompute total to ensure accuracy
            data["total"] = sum(e["amount"] for e in entries)
            self._save_user_data(guild_id, user_id, data)
            return data["total"]

    def reset_user(self, guild_id: str, user_id: str, display_name: str) -> None:
        """
        Reset user's timeline (clear all entries).

        Args:
            guild_id: Discord guild ID
            user_id: Discord user ID
            display_name: User display name
        """
        lock = self._get_lock(guild_id, user_id)
        with lock:
            data = self.get_or_create_user_data(guild_id, user_id, display_name)
            data["entries"] = []
            data["total"] = 0
            data["display_name"] = display_name
            self._save_user_data(guild_id, user_id, data)
