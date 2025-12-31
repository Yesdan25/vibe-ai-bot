import asyncio
import yt_dlp
import discord
from src.utils.logger import setup_logger

logger = setup_logger()

YTDL_OPTIONS = {
    'format': 'bestaudio/best',
    'noplaylist': True,
    'quiet': True,
}

FFMPEG_OPTIONS = {
    'before_options': '-reconnect 1 -reconnect_streamed 1 -reconnect_delay_max 5',
    'options': '-vn'
}


class YTDLSource(discord.PCMVolumeTransformer):
    def __init__(self, source: discord.FFmpegPCMAudio, *, data: dict, volume: float = 0.5):
        super().__init__(source, volume)
        self.data = data
        self.title = data.get('title', 'Audio desconocido')
        self.url = data.get('url', '')
        self.duration = data.get('duration', 0)
        self.thumbnail = data.get('thumbnail', '')

    @classmethod
    async def from_url(cls, query: str, *, loop: asyncio.AbstractEventLoop = None, volume: float = 0.5):
        loop = loop or asyncio.get_event_loop()

        if not query.startswith(('http://', 'https://', 'www.')):
            query = f"ytsearch:{query}"

        logger.info(f"Obteniendo información de audio para: {query}")

        def extract_info():
            with yt_dlp.YoutubeDL(YTDL_OPTIONS) as ytdl:
                try:
                    info = ytdl.extract_info(query, download=False)

                    if 'entries' in info:
                        info = info['entries'][0]

                    if 'url' in info:
                        return info
                    else:
                        formats = info.get('formats', [])
                        if formats:
                            audio_format = None
                            for fmt in formats:
                                if fmt.get('acodec') != 'none' and fmt.get('vcodec') == 'none':
                                    audio_format = fmt
                                    break

                            if audio_format:
                                info['url'] = audio_format['url']
                                return info

                        raise Exception("No se pudo obtener la URL del stream de audio")

                except Exception as e:
                    logger.error(f"Error al extraer información: {e}")
                    raise

        try:
            data = await loop.run_in_executor(None, extract_info)
        except Exception as e:
            logger.error(f"Error al procesar la consulta '{query}': {e}")
            raise Exception(f"No se pudo obtener el audio: {str(e)}")

        url = data.get('url')
        if not url:
            raise Exception("No se encontró URL de stream disponible")

        logger.info(f"Stream obtenido: {data.get('title', 'Sin título')} - URL: {url[:50]}...")

        ffmpeg_source = discord.FFmpegPCMAudio(
            url,
            **FFMPEG_OPTIONS
        )

        return cls(ffmpeg_source, data=data, volume=volume)
