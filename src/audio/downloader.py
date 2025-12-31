import yt_dlp
from src.utils.logger import setup_logger

logger = setup_logger()


class AudioDownloader:
    def __init__(self):
        self.ydl_opts = {
            "format": "bestaudio/best",
            "postprocessors": [{
                "key": "FFmpegExtractAudio",
                "preferredcodec": "opus",
                "preferredquality": "192",
            }],
            "quiet": True,
            "no_warnings": True,
        }

    async def download(self, url: str) -> str:
        pass

    async def get_info(self, url: str) -> dict:
        pass
