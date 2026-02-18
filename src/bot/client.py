"""Discord bot client with command tree."""
import discord
from discord import app_commands

from src.config.settings import settings


class PachiBot(discord.Client):
    """Pachinko Discord bot client."""

    def __init__(self):
        intents = discord.Intents.default()
        intents.message_content = True
        super().__init__(intents=intents)
        self.tree = app_commands.CommandTree(self)

    async def setup_hook(self):
        """Called when the bot is starting up."""
        # Sync commands
        if settings.discord_guild_id:
            # Fast sync to specific guild
            guild = discord.Object(id=settings.discord_guild_id)
            self.tree.copy_global_to(guild=guild)
            await self.tree.sync(guild=guild)
            print(f"Synced commands to guild {settings.discord_guild_id}")
        else:
            # Global sync (can take up to 1 hour)
            await self.tree.sync()
            print("Synced commands globally")

    async def on_ready(self):
        """Called when the bot is ready."""
        print(f"Logged in as {self.user} (ID: {self.user.id})")
        print("------")
