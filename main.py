import asyncio
from dotenv import load_dotenv

from src.bot.bot import VibeAIBot
from src.utils.config import Config
from src.utils.logger import setup_logger

load_dotenv()

logger = setup_logger()


async def main():
    try:
        Config.validate()
    except ValueError as e:
        logger.error(f"Error de configuración: {e}")
        return

    bot = VibeAIBot()

    try:
        await bot.start(Config.DISCORD_TOKEN)
    except KeyboardInterrupt:
        logger.info("Bot detenido por el usuario")
    except Exception as e:
        logger.error(f"Error al ejecutar el bot: {e}")
    finally:
        await bot.close()


if __name__ == "__main__":
    asyncio.run(main())
