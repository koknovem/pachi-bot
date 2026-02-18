"""Configuration settings loaded from environment variables."""
import os
from pathlib import Path
from typing import Optional

from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()


class Settings:
    """Application settings loaded from environment variables."""

    def __init__(self):
        # Required
        self.discord_token: str = os.getenv("DISCORD_TOKEN", "")
        if not self.discord_token:
            raise ValueError("DISCORD_TOKEN environment variable is required")

        # Optional
        self.discord_guild_id: Optional[int] = None
        guild_id_str = os.getenv("DISCORD_GUILD_ID", "").strip()
        if guild_id_str:
            try:
                self.discord_guild_id = int(guild_id_str)
            except ValueError:
                raise ValueError(f"Invalid DISCORD_GUILD_ID: {guild_id_str}")

        self.data_dir: Path = Path(os.getenv("DATA_DIR", "./data")).resolve()
        self.data_dir.mkdir(parents=True, exist_ok=True)

        self.pachi_channel_id: Optional[int] = None
        channel_id_str = os.getenv("PACHI_CHANNEL_ID", "").strip()
        if channel_id_str:
            try:
                self.pachi_channel_id = int(channel_id_str)
            except ValueError:
                raise ValueError(f"Invalid PACHI_CHANNEL_ID: {channel_id_str}")


# Global settings instance
settings = Settings()
