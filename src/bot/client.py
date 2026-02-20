"""Discord bot client with command tree."""
import discord
from discord import app_commands
from discord.ext import commands

from src.config.settings import settings
from src.utils.logger import logger


class PachiBot(commands.Bot):
    """Pachinko Discord bot client."""

    def __init__(self, store=None):
        intents = discord.Intents.default()
        intents.message_content = True
        super().__init__(command_prefix="!", intents=intents)
        self._store = store  # Store reference for setup_hook
        # Bot already has self.tree for app_commands

    async def setup_hook(self):
        """Called when the bot is starting up."""
        # Load cog here before syncing commands
        if self._store:
            from src.cogs.pachi import setup as setup_pachi_cog
            await setup_pachi_cog(self, self._store)
            logger.info("Loaded pachi cog")
        
        # Debug: Log registered commands before sync
        commands_list = [cmd.name for cmd in self.tree.get_commands()]
        logger.info("Registered app commands before sync", commands=commands_list)
        
        # Sync commands
        if settings.discord_guild_id:
            # Fast sync to specific guild
            guild = discord.Object(id=settings.discord_guild_id)
            self.tree.copy_global_to(guild=guild)
            await self.tree.sync(guild=guild)
            logger.info("Synced commands to guild", guild_id=settings.discord_guild_id)
        else:
            # Global sync (can take up to 1 hour)
            await self.tree.sync()
            logger.info("Synced commands globally")
        
        # Debug: Log registered commands after sync
        commands_list = [cmd.name for cmd in self.tree.get_commands()]
        logger.info("Registered app commands after sync", commands=commands_list)

    async def on_ready(self):
        """Called when the bot is ready."""
        logger.info("Bot is ready", bot_name=str(self.user), bot_id=self.user.id)
        # Debug: Log registered commands
        commands_list = [cmd.name for cmd in self.tree.get_commands()]
        logger.info("Registered app commands", commands=commands_list)

    async def on_app_command_error(
        self, interaction: discord.Interaction, error: app_commands.AppCommandError
    ):
        """Handle app command errors."""
        import traceback
        logger.error(
            "Command error occurred",
            error=error,
            command=interaction.command.name if interaction.command else None,
            user_id=interaction.user.id,
            guild_id=interaction.guild_id,
        )
        traceback.print_exc()
        try:
            # Check if interaction is still valid and hasn't expired
            if interaction.response.is_done():
                # Already responded, use followup
                try:
                    await interaction.followup.send(f"エラーが発生しました: {error}", ephemeral=True)
                except discord.InteractionResponded:
                    # Followup also failed, log it
                    logger.error("Interaction already fully responded, cannot send error message")
            else:
                # Not yet responded, try to respond
                try:
                    await interaction.response.send_message(f"エラーが発生しました: {error}", ephemeral=True)
                except discord.InteractionResponded:
                    # Response failed, try followup as fallback
                    try:
                        await interaction.followup.send(f"エラーが発生しました: {error}", ephemeral=True)
                    except Exception:
                        logger.error("Failed to send error message via followup")
        except Exception as e:
            logger.error("Failed to send error message to user", error=e)

    async def on_interaction(self, interaction: discord.Interaction):
        """Called when any interaction is received."""
        command_name = interaction.command.name if interaction.command else None
        logger.info(
            "Interaction received",
            interaction_type=str(interaction.type),
            command=command_name,
            user_id=interaction.user.id,
            guild_id=interaction.guild_id,
        )
        await super().on_interaction(interaction)
