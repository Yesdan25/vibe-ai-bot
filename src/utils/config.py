import os
from dotenv import load_dotenv

load_dotenv()


class _EnvVar:
    def __init__(self, key: str):
        self.key = key

    def __get__(self, obj, objtype=None):
        return os.getenv(self.key)


class Config:
    DISCORD_TOKEN = _EnvVar("DISCORD_TOKEN")
    GROQ_API_KEY = _EnvVar("GROQ_API_KEY")

    @classmethod
    def validate(cls) -> bool:
        required_vars = {
            "DISCORD_TOKEN": cls.DISCORD_TOKEN,
            "GROQ_API_KEY": cls.GROQ_API_KEY,
        }

        missing = [key for key, value in required_vars.items() if not value]

        if missing:
            raise ValueError(
                f"Faltan las siguientes variables de entorno: {', '.join(missing)}"
            )

        return True
