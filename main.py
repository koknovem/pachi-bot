"""Main entry point for the Pachinko Discord bot."""
import asyncio

from src.bot.client import PachiBot
from src.config.settings import settings
from src.cogs.pachi import setup as setup_pachi_cog
from src.storage.json_store import JSONStore


async def main():
    """Main async function."""
    # Create storage instance
    store = JSONStore(settings.data_dir)

    # Create bot
    bot = PachiBot()

    # Setup cog
    await setup_pachi_cog(bot, store)

    # Run bot
    await bot.start(settings.discord_token)


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\nBot stopped by user")
    except Exception as e:
        print(f"Error: {e}")
        raise
