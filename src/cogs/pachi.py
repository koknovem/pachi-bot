"""Pachinko command cog."""
import time
import discord
from discord import app_commands
from discord.ext import commands

from src.config.settings import settings
from src.storage.json_store import JSONStore
from src.utils import messages
from src.utils.logger import logger
from src.utils.units import parse_amount


class PachiCog(commands.Cog):
    """Pachinko recording commands."""

    def __init__(self, bot: commands.Bot, store: JSONStore):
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
    @app_commands.describe(a="金額またはコマンド（例: 10k, my, scoreboard）")
    async def pachi(
        self, interaction: discord.Interaction, a: str = None
    ):
        """
        Main pachinko command.
        Usage: /pachi 10k (record), /pachi my, /pachi scoreboard, etc.
        """
        start_time = time.time()
        logger.info(
            "[TIMING] Received /pachi command",
            user=str(interaction.user),
            user_id=interaction.user.id,
            arg=a,
            guild_id=interaction.guild_id,
            channel_id=interaction.channel_id,
            elapsed=0.0,
        )
        
        try:
            elapsed = time.time() - start_time
            logger.info(f"[TIMING] After initial log | elapsed={elapsed:.3f}s")
            
            if not self._check_channel(interaction):
                elapsed = time.time() - start_time
                logger.info(f"[TIMING] Channel check failed | elapsed={elapsed:.3f}s")
                await interaction.response.send_message(
                    messages.WRONG_CHANNEL, ephemeral=True
                )
                elapsed = time.time() - start_time
                logger.info(f"[TIMING] Sent wrong channel message | elapsed={elapsed:.3f}s")
                return

            # If no command provided, show help
            if a is None:
                elapsed = time.time() - start_time
                logger.info(f"[TIMING] No arg provided, showing help | elapsed={elapsed:.3f}s")
                await self._show_help(interaction)
                elapsed = time.time() - start_time
                logger.info(f"[TIMING] Help shown | elapsed={elapsed:.3f}s")
                return

            command_lower = a.strip().lower()
            elapsed = time.time() - start_time
            logger.info(f"[TIMING] Parsed command | command={command_lower} | elapsed={elapsed:.3f}s")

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
                    elapsed = time.time() - start_time
                    logger.info(f"[TIMING] Invalid amount, sending error | elapsed={elapsed:.3f}s")
                    await interaction.response.send_message(
                        messages.INVALID_AMOUNT + "\n使用可能なコマンド: my, scoreboard, history, undo, export, info, help",
                        ephemeral=True
                    )
                    elapsed = time.time() - start_time
                    logger.info(f"[TIMING] Invalid amount message sent | elapsed={elapsed:.3f}s")
            
            elapsed = time.time() - start_time
            logger.info(f"[TIMING] Command handler completed | elapsed={elapsed:.3f}s")
        except Exception as e:
            # Log the error
            import traceback
            elapsed = time.time() - start_time
            logger.error(
                "[TIMING] Error in pachi command",
                error=str(e),
                user_id=interaction.user.id,
                guild_id=interaction.guild_id,
                elapsed=elapsed,
            )
            traceback.print_exc()
            
            # Try to respond to the interaction if it hasn't been responded to yet
            try:
                elapsed = time.time() - start_time
                logger.info(f"[TIMING] Attempting error response | response_done={interaction.response.is_done()} | elapsed={elapsed:.3f}s")
                if not interaction.response.is_done():
                    await interaction.response.send_message(
                        f"エラーが発生しました: {str(e)}", ephemeral=True
                    )
                    elapsed = time.time() - start_time
                    logger.info(f"[TIMING] Error response sent | elapsed={elapsed:.3f}s")
                else:
                    # If already responded, try to send a followup
                    await interaction.followup.send(
                        f"エラーが発生しました: {str(e)}", ephemeral=True
                    )
                    elapsed = time.time() - start_time
                    logger.info(f"[TIMING] Error followup sent | elapsed={elapsed:.3f}s")
            except Exception as response_error:
                elapsed = time.time() - start_time
                logger.error(
                    "[TIMING] Failed to send error response",
                    error=str(response_error),
                    original_error=str(e),
                    elapsed=elapsed,
                )

    async def _show_help(self, interaction: discord.Interaction):
        """Show help message."""
        start_time = time.time()
        logger.info(f"[TIMING] _show_help called")
        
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

        elapsed = time.time() - start_time
        logger.info(f"[TIMING] About to send help message | elapsed={elapsed:.3f}s")
        await interaction.response.send_message(embed=embed, ephemeral=True)
        elapsed = time.time() - start_time
        logger.info(f"[TIMING] Help message sent | elapsed={elapsed:.3f}s")

    async def _record(self, interaction: discord.Interaction, parsed_amount: int):
        """Record a pachinko amount."""
        start_time = time.time()
        logger.info(f"[TIMING] _record called | amount={parsed_amount}")
        
        if parsed_amount == 0:
            elapsed = time.time() - start_time
            logger.info(f"[TIMING] Zero amount, sending message | elapsed={elapsed:.3f}s")
            await interaction.response.send_message(
                messages.ZERO_AMOUNT, ephemeral=True
            )
            return

        # Defer immediately to avoid timeout
        elapsed = time.time() - start_time
        logger.info(f"[TIMING] About to defer | elapsed={elapsed:.3f}s")
        await interaction.response.defer()
        elapsed = time.time() - start_time
        logger.info(f"[TIMING] Deferred | elapsed={elapsed:.3f}s")

        guild_id = str(interaction.guild_id)
        user_id = str(interaction.user.id)
        display_name = interaction.user.display_name

        # Run blocking file operations in thread pool
        import asyncio
        loop = asyncio.get_event_loop()
        
        # Get previous total for milestone check
        elapsed = time.time() - start_time
        logger.info(f"[TIMING] About to get previous total | elapsed={elapsed:.3f}s")
        previous_total = await loop.run_in_executor(
            None, self.store.get_user_total, guild_id, user_id
        )
        elapsed = time.time() - start_time
        logger.info(f"[TIMING] Got previous total={previous_total} | elapsed={elapsed:.3f}s")

        # Add entry
        elapsed = time.time() - start_time
        logger.info(f"[TIMING] About to add entry | elapsed={elapsed:.3f}s")
        await loop.run_in_executor(
            None, self.store.add_entry, guild_id, user_id, parsed_amount, display_name
        )
        elapsed = time.time() - start_time
        logger.info(f"[TIMING] Entry added | elapsed={elapsed:.3f}s")

        # Get new total
        elapsed = time.time() - start_time
        logger.info(f"[TIMING] About to get new total | elapsed={elapsed:.3f}s")
        new_total = await loop.run_in_executor(
            None, self.store.get_user_total, guild_id, user_id
        )
        elapsed = time.time() - start_time
        logger.info(f"[TIMING] Got new total={new_total} | elapsed={elapsed:.3f}s")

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

        elapsed = time.time() - start_time
        logger.info(f"[TIMING] About to send followup | elapsed={elapsed:.3f}s")
        await interaction.followup.send(response)
        elapsed = time.time() - start_time
        logger.info(f"[TIMING] Followup sent | elapsed={elapsed:.3f}s")

    async def _my_total(self, interaction: discord.Interaction):
        """Show user's current total."""
        start_time = time.time()
        logger.info(f"[TIMING] _my_total called")
        
        # Defer immediately to avoid timeout
        elapsed = time.time() - start_time
        logger.info(f"[TIMING] About to defer | elapsed={elapsed:.3f}s")
        await interaction.response.defer(ephemeral=True)
        elapsed = time.time() - start_time
        logger.info(f"[TIMING] Deferred | elapsed={elapsed:.3f}s")
        
        guild_id = str(interaction.guild_id)
        user_id = str(interaction.user.id)

        # Run blocking file operations in thread pool
        import asyncio
        loop = asyncio.get_event_loop()
        elapsed = time.time() - start_time
        logger.info(f"[TIMING] About to get total | elapsed={elapsed:.3f}s")
        total = await loop.run_in_executor(
            None, self.store.get_user_total, guild_id, user_id
        )
        elapsed = time.time() - start_time
        logger.info(f"[TIMING] Got total={total} | elapsed={elapsed:.3f}s")

        if total == 0:
            response = messages.MY_TOTAL_ZERO
        else:
            response = messages.MY_TOTAL.format(total=total)

        elapsed = time.time() - start_time
        logger.info(f"[TIMING] About to send followup | elapsed={elapsed:.3f}s")
        await interaction.followup.send(response, ephemeral=True)
        elapsed = time.time() - start_time
        logger.info(f"[TIMING] Followup sent | elapsed={elapsed:.3f}s")

    async def _scoreboard(self, interaction: discord.Interaction):
        """Show leaderboard."""
        # Defer immediately to avoid timeout
        await interaction.response.defer()
        
        guild_id = str(interaction.guild_id)
        
        # Run blocking file operations in thread pool
        import asyncio
        loop = asyncio.get_event_loop()
        leaderboard = await loop.run_in_executor(
            None, self.store.get_leaderboard, guild_id, 10
        )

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

        await interaction.followup.send(embed=embed)

    async def _history(self, interaction: discord.Interaction, n: int = 5):
        """Show user's entry history."""
        # Defer immediately to avoid timeout
        await interaction.response.defer(ephemeral=True)
        
        guild_id = str(interaction.guild_id)
        user_id = str(interaction.user.id)

        # Run blocking file operations in thread pool
        import asyncio
        loop = asyncio.get_event_loop()
        entries = await loop.run_in_executor(
            None, self.store.get_entries, guild_id, user_id, n
        )
        total = await loop.run_in_executor(
            None, self.store.get_user_total, guild_id, user_id
        )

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

        await interaction.followup.send(response, ephemeral=True)

    async def _undo(self, interaction: discord.Interaction):
        """Undo last entry."""
        # Defer immediately to avoid timeout
        await interaction.response.defer(ephemeral=True)
        
        guild_id = str(interaction.guild_id)
        user_id = str(interaction.user.id)

        # Run blocking file operations in thread pool
        import asyncio
        loop = asyncio.get_event_loop()
        new_total = await loop.run_in_executor(
            None, self.store.undo_last, guild_id, user_id
        )

        if new_total is None:
            response = messages.UNDO_NO_ENTRIES
        else:
            response = messages.UNDO_DONE.format(total=new_total)

        await interaction.followup.send(response, ephemeral=True)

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
        # Defer immediately to avoid timeout
        await interaction.response.defer(ephemeral=True)
        
        guild_id = str(interaction.guild_id)
        user_id = str(interaction.user.id)

        # Run blocking file operations in thread pool
        import asyncio
        loop = asyncio.get_event_loop()
        entries = await loop.run_in_executor(
            None, self.store.get_entries, guild_id, user_id, None
        )
        total = await loop.run_in_executor(
            None, self.store.get_user_total, guild_id, user_id
        )

        if not entries:
            await interaction.followup.send(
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
            await interaction.followup.send(
                messages.EXPORT_SENT, ephemeral=True
            )
        except discord.Forbidden:
            await interaction.followup.send(
                messages.EXPORT_ERROR, ephemeral=True
            )

    async def _info(self, interaction: discord.Interaction):
        """Show guild ID and channel ID for configuration."""
        start_time = time.time()
        logger.info(f"[TIMING] _info called")
        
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

        elapsed = time.time() - start_time
        logger.info(f"[TIMING] About to send info message | elapsed={elapsed:.3f}s")
        await interaction.response.send_message(embed=embed, ephemeral=True)
        elapsed = time.time() - start_time
        logger.info(f"[TIMING] Info message sent | elapsed={elapsed:.3f}s")


async def setup(bot: commands.Bot, store: JSONStore):
    """
    Setup function for the cog.

    Args:
        bot: Discord bot client
        store: JSON storage instance
    """
    await bot.add_cog(PachiCog(bot, store))
