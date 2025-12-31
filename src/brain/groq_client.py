from groq import Groq
from src.utils.config import Config
from src.utils.logger import setup_logger

logger = setup_logger()


class GroqClient:
    def __init__(self):
        self.client = Groq(api_key=Config.GROQ_API_KEY)
        logger.info("Cliente de Groq inicializado")

    async def generate_response(self, prompt: str, model: str = "mixtral-8x7b-32768") -> str:
        pass
