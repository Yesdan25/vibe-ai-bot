import discord
from discord.ext import commands

from src.utils.config import Config
from src.utils.logger import setup_logger

logger = setup_logger()


class VibeAIBot(commands.Bot):
    def __init__(self):
        intents = discord.Intents.default()
        intents.message_content = True
        intents.voice_states = True

        super().__init__(
            command_prefix="!",
            intents=intents,
            help_command=None
        )

    async def setup_hook(self):
        logger.info("Configurando el bot...")
        await self.load_extension("src.bot.cogs.music")

    async def on_ready(self):
        logger.info(f"Bot conectado como {self.user}")
        logger.info(f"ID: {self.user.id}")

        try:
            synced = await self.tree.sync()
            logger.info(f"Comandos de slash sincronizados: {len(synced)} comandos")
        except Exception as e:
            logger.error(f"Error al sincronizar comandos: {e}")

    async def on_command_error(self, ctx: commands.Context, error: commands.CommandError):
        logger.error(f"Error en comando: {error}")
