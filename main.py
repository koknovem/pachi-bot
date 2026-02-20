"""Main entry point for the Pachinko Discord bot."""
import asyncio

from src.bot.client import PachiBot
from src.config.settings import settings
from src.cogs.pachi import setup as setup_pachi_cog
from src.storage.json_store import JSONStore
from src.utils.logger import logger


async def main():
    """Main async function."""
    logger.info("Starting bot")
    
    # Create storage instance
    store = JSONStore(settings.data_dir)
    logger.info("Initialized storage", data_dir=settings.data_dir)

    # Create bot with store reference (cog will be loaded in setup_hook)
    bot = PachiBot(store=store)

    # Run bot (setup_hook will load cog and sync commands)
    logger.info("Connecting to Discord")
    await bot.start(settings.discord_token)


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("Bot stopped by user")
    except Exception as e:
        import traceback
        logger.error("Fatal error occurred", error=e)
        traceback.print_exc()
        raise
