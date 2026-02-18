"""Pachinko command cog."""
import discord
from discord import app_commands
from discord.ext import commands

from src.config.settings import settings
from src.storage.json_store import JSONStore
from src.utils import messages
from src.utils.units import parse_amount


class PachiCog(commands.Cog):
    """Pachinko recording commands."""

    def __init__(self, bot: discord.Client, store: JSONStore):
        """
        Initialize the cog.

        Args:
            bot: Discord bot client
            store: JSON storage instance
        """
        self.bot = bot
        self.store = store

    def _check_channel(self, interaction: discord.Interaction) -> bool:
        """
        Check if command is used in the correct channel.

        Args:
            interaction: Discord interaction

        Returns:
            True if channel is allowed, False otherwise
        """
        if settings.pachi_channel_id is None:
            return True
        return interaction.channel_id == settings.pachi_channel_id

    def _check_milestone(self, previous_total: int, new_total: int) -> str:
        """
        Check if milestone reached and return message.

        Args:
            previous_total: Previous total
            new_total: New total

        Returns:
            Milestone message or empty string
        """
        # Crossed zero to positive
        if previous_total < 0 and new_total >= 0:
            return messages.MILESTONE_POSITIVE

        # Milestones
        milestones = [
            (100000, messages.MILESTONE_100K),
            (500000, messages.MILESTONE_500K),
            (1000000, messages.MILESTONE_1M),
        ]

        for threshold, message in milestones:
            if previous_total < threshold <= new_total:
                return message

        return ""

    @app_commands.command(name="pachi", description="パチンコ記録コマンド")
    async def pachi(
        self, interaction: discord.Interaction, a: str = None
    ):
        """
        Main pachinko command.
        Usage: /pachi 10k (record), /pachi my, /pachi scoreboard, etc.
        """
        if not self._check_channel(interaction):
            await interaction.response.send_message(
                messages.WRONG_CHANNEL, ephemeral=True
            )
            return

        # If no command provided, show help
        if a is None:
            await self._show_help(interaction)
            return

        command_lower = a.strip().lower()

        # Parse command
        if command_lower in ["help", "h"]:
            await self._show_help(interaction)
        elif command_lower in ["my", "m"]:
            await self._my_total(interaction)
        elif command_lower in ["scoreboard", "sb", "board"]:
            await self._scoreboard(interaction)
        elif command_lower.startswith("history") or command_lower.startswith("hist"):
            # Parse history command with optional number: "history 10" or "history"
            parts = command_lower.split()
            n = 5  # default
            if len(parts) > 1:
                try:
                    n = int(parts[1])
                    if n < 1 or n > 50:
                        n = 5
                except ValueError:
                    n = 5
            await self._history(interaction, n)
        elif command_lower in ["undo", "u"]:
            await self._undo(interaction)
        elif command_lower in ["export", "e", "exp"]:
            await self._export(interaction)
        elif command_lower in ["info", "i"]:
            await self._info(interaction)
        else:
            # Try to parse as amount (record command)
            parsed_amount = parse_amount(a)
            if parsed_amount is not None:
                await self._record(interaction, parsed_amount)
            else:
                await interaction.response.send_message(
                    messages.INVALID_AMOUNT + "\n使用可能なコマンド: my, scoreboard, history, undo, export, info, help",
                    ephemeral=True
                )

    async def _show_help(self, interaction: discord.Interaction):
        """Show help message."""
        embed = discord.Embed(
            title=messages.HELP_TITLE,
            description=messages.HELP_DESCRIPTION,
            color=discord.Color.blue(),
        )

        embed.add_field(
            name="記録", value=messages.HELP_RECORD, inline=False
        )
        embed.add_field(name="自分の合計", value=messages.HELP_MY, inline=False)
        embed.add_field(
            name="スコアボード", value=messages.HELP_SCOREBOARD, inline=False
        )
        embed.add_field(
            name="履歴", value=messages.HELP_HISTORY, inline=False
        )
        embed.add_field(name="取り消し", value=messages.HELP_UNDO, inline=False)
        embed.add_field(
            name="リセット", value=messages.HELP_RESET, inline=False
        )
        embed.add_field(name="エクスポート", value=messages.HELP_EXPORT, inline=False)
        embed.add_field(name="情報", value=messages.HELP_INFO, inline=False)

        await interaction.response.send_message(embed=embed, ephemeral=True)

    async def _record(self, interaction: discord.Interaction, parsed_amount: int):
        """Record a pachinko amount."""
        if parsed_amount == 0:
            await interaction.response.send_message(
                messages.ZERO_AMOUNT, ephemeral=True
            )
            return

        guild_id = str(interaction.guild_id)
        user_id = str(interaction.user.id)
        display_name = interaction.user.display_name

        # Get previous total for milestone check
        previous_total = self.store.get_user_total(guild_id, user_id)

        # Add entry
        self.store.add_entry(guild_id, user_id, parsed_amount, display_name)

        # Get new total
        new_total = self.store.get_user_total(guild_id, user_id)

        # Format response
        sign, formatted_amount = messages.format_amount_with_sign(parsed_amount)
        response = messages.RECORDED.format(
            amount_sign=sign,
            amount=abs(parsed_amount),
            total=new_total,
        )

        # Check milestones
        milestone_msg = self._check_milestone(previous_total, new_total)
        if milestone_msg:
            response += f"\n{milestone_msg}"

        await interaction.response.send_message(response)

    async def _my_total(self, interaction: discord.Interaction):
        """Show user's current total."""
        guild_id = str(interaction.guild_id)
        user_id = str(interaction.user.id)

        total = self.store.get_user_total(guild_id, user_id)

        if total == 0:
            response = messages.MY_TOTAL_ZERO
        else:
            response = messages.MY_TOTAL.format(total=total)

        await interaction.response.send_message(response, ephemeral=True)

    async def _scoreboard(self, interaction: discord.Interaction):
        """Show leaderboard."""
        guild_id = str(interaction.guild_id)
        leaderboard = self.store.get_leaderboard(guild_id, limit=10)

        embed = discord.Embed(
            title=messages.SCOREBOARD_TITLE,
            color=discord.Color.gold(),
        )

        if not leaderboard:
            embed.description = messages.SCOREBOARD_EMPTY
        else:
            # Format leaderboard
            leaderboard_text = []
            for rank, (user_id_str, display_name, total) in enumerate(
                leaderboard, start=1
            ):
                rank_str = messages.SCOREBOARD_RANK.format(rank=rank)
                total_str = messages.SCOREBOARD_YEN.format(amount=total)
                leaderboard_text.append(f"{rank_str} {display_name}: {total_str}")

            embed.description = "\n".join(leaderboard_text)

        await interaction.response.send_message(embed=embed)

    async def _history(self, interaction: discord.Interaction, n: int = 5):
        """Show user's entry history."""
        guild_id = str(interaction.guild_id)
        user_id = str(interaction.user.id)

        entries = self.store.get_entries(guild_id, user_id, last_n=n)
        total = self.store.get_user_total(guild_id, user_id)

        if not entries:
            response = messages.HISTORY_EMPTY
        else:
            # Format entries
            entry_lines = []
            for entry in entries:
                amount = entry["amount"]
                timestamp = entry["at"]
                # Format timestamp to YYYY-MM-DD (hide timezone)
                display_date = messages.format_timestamp_display(timestamp)
                sign, formatted_amount = messages.format_amount_with_sign(amount)
                entry_lines.append(
                    messages.HISTORY_ENTRY.format(
                        amount_sign=sign,
                        amount=abs(amount),
                        timestamp=display_date,
                    )
                )

            response = f"{messages.HISTORY_HEADER.format(count=len(entries))}\n"
            response += "\n".join(entry_lines)
            response += f"\n{messages.HISTORY_TOTAL.format(total=total)}"

        await interaction.response.send_message(response, ephemeral=True)

    async def _undo(self, interaction: discord.Interaction):
        """Undo last entry."""
        guild_id = str(interaction.guild_id)
        user_id = str(interaction.user.id)

        new_total = self.store.undo_last(guild_id, user_id)

        if new_total is None:
            response = messages.UNDO_NO_ENTRIES
        else:
            response = messages.UNDO_DONE.format(total=new_total)

        await interaction.response.send_message(response, ephemeral=True)

    async def _reset(self, interaction: discord.Interaction, user: discord.Member = None):
        """Reset user's timeline (admin only)."""
        # Check permissions
        if not interaction.user.guild_permissions.administrator:
            await interaction.response.send_message(
                messages.RESET_NO_PERMISSION, ephemeral=True
            )
            return

        guild_id = str(interaction.guild_id)
        target_user = user or interaction.user
        user_id = str(target_user.id)
        display_name = target_user.display_name

        self.store.reset_user(guild_id, user_id, display_name)

        if target_user == interaction.user:
            response = messages.RESET_DONE_SELF
        else:
            response = messages.RESET_DONE.format(user=target_user.display_name)

        await interaction.response.send_message(response)

    async def _export(self, interaction: discord.Interaction):
        """Export user's timeline to DM."""
        guild_id = str(interaction.guild_id)
        user_id = str(interaction.user.id)

        entries = self.store.get_entries(guild_id, user_id, last_n=None)
        total = self.store.get_user_total(guild_id, user_id)

        if not entries:
            await interaction.response.send_message(
                messages.EXPORT_EMPTY, ephemeral=True
            )
            return

        # Format as CSV-like text
        export_lines = ["記録,金額,日時"]
        for entry in entries:
            amount = entry["amount"]
            timestamp = entry["at"]
            # Format timestamp to YYYY-MM-DD (hide timezone)
            display_date = messages.format_timestamp_display(timestamp)
            export_lines.append(f"{len(export_lines)},{amount},{display_date}")

        export_lines.append(f"\n合計: {total:,}円")

        export_text = "\n".join(export_lines)

        try:
            await interaction.user.send(export_text)
            await interaction.response.send_message(
                messages.EXPORT_SENT, ephemeral=True
            )
        except discord.Forbidden:
            await interaction.response.send_message(
                messages.EXPORT_ERROR, ephemeral=True
            )

    async def _info(self, interaction: discord.Interaction):
        """Show guild ID and channel ID for configuration."""
        guild_id = interaction.guild_id
        channel_id = interaction.channel_id

        embed = discord.Embed(
            title=messages.INFO_TITLE,
            color=discord.Color.green(),
        )

        embed.add_field(
            name=messages.INFO_GUILD_ID,
            value=f"`{guild_id}`",
            inline=True,
        )
        embed.add_field(
            name=messages.INFO_CHANNEL_ID,
            value=f"`{channel_id}`",
            inline=True,
        )

        instructions = messages.INFO_INSTRUCTIONS.format(
            guild_id=guild_id,
            channel_id=channel_id,
        )
        embed.add_field(
            name="設定方法",
            value=instructions,
            inline=False,
        )

        await interaction.response.send_message(embed=embed, ephemeral=True)


async def setup(bot: discord.Client, store: JSONStore):
    """
    Setup function for the cog.

    Args:
        bot: Discord bot client
        store: JSON storage instance
    """
    await bot.add_cog(PachiCog(bot, store))
