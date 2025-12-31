import discord
from src.utils.logger import setup_logger

logger = setup_logger()


class AudioPlayer:
    def __init__(self):
        pass

    async def play(self, voice_client: discord.VoiceClient, source: str):
        pass

    async def stop(self, voice_client: discord.VoiceClient):
        pass
