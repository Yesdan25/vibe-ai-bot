import os
import json
import re
from groq import Groq
from src.utils.logger import setup_logger

logger = setup_logger()


class VibeBrain:
    def __init__(self):
        api_key = os.getenv("GROQ_API_KEY")

        if not api_key:
            raise ValueError("GROQ_API_KEY no está configurada en las variables de entorno")

        self.client = Groq(api_key=api_key)
        self.model = "llama-3.3-70b-versatile"
        self.system_message = (
            "Eres un DJ experto. Tu trabajo es interpretar situaciones abstractas "
            "(ej: 'volando un helicóptero', 'programando a las 3am') y convertirlas "
            "en una búsqueda de YouTube específica (Canción + Artista) o un estilo "
            "(ej: 'lofi hip hop radio'). SOLO responde con el término de búsqueda. "
            "No uses comillas ni explicaciones."
        )
        logger.info("VibeBrain inicializado correctamente")

    def get_music_query(self, user_prompt: str) -> str:
        try:
            logger.debug(f"Procesando prompt del usuario: {user_prompt}")

            chat_completion = self.client.chat.completions.create(
                messages=[
                    {
                        "role": "system",
                        "content": self.system_message
                    },
                    {
                        "role": "user",
                        "content": user_prompt
                    }
                ],
                model=self.model,
                temperature=0.7,
                max_tokens=100
            )

            music_query = chat_completion.choices[0].message.content.strip()
            music_query = music_query.strip('"').strip("'")

            logger.info(f"Prompt convertido: '{user_prompt}' -> '{music_query}'")
            return music_query

        except Exception as e:
            logger.error(f"Error al procesar prompt con Groq: {e}")
            logger.warning(f"Usando prompt original como fallback: {user_prompt}")
            return user_prompt

    def get_next_recommendation(self, vibe: str, history: list[str]) -> dict:
        try:
            if history:
                history_text = ", ".join(history)
            else:
                history_text = "ninguna"

            vibe_lower = vibe.lower()
            if any(word in vibe_lower for word in ["fiesta", "party", "energía", "bailar", "dance"]):
                tone = "animado y energético"
            elif any(word in vibe_lower for word in ["calma", "relax", "lofi", "chill", "tranquilo"]):
                tone = "calmado y relajante"
            elif any(word in vibe_lower for word in ["triste", "sad", "melancolía", "nostalgia"]):
                tone = "melancólico y emotivo"
            else:
                tone = "carismático y profesional"

            system_message = (
                f"Eres un DJ de radio carismático. El usuario está en el vibe: '{vibe}'. "
                f"Historial reciente: {history_text}. "
                f"Tarea:\n"
                f"1. Elige una canción que siga el vibe (NO REPETIR).\n"
                f"2. Escribe una frase corta (1 oración) presentándola con personalidad, acorde al vibe (ej: animado para fiesta, calmado para lofi). "
                f"El tono debe ser {tone}.\n"
                f"FORMATO DE RESPUESTA: Debes responder ÚNICAMENTE con un JSON válido:\n"
                f'{{\n'
                f'  "song": "Artista - Canción",\n'
                f'  "comment": "Tu frase de DJ aquí"\n'
                f'}}'
            )

            logger.debug(f"Generando recomendación para vibe: {vibe}")
            logger.debug(f"Historial recibido ({len(history)} canciones): {history_text[:200]}...")

            chat_completion = self.client.chat.completions.create(
                messages=[
                    {
                        "role": "system",
                        "content": system_message
                    },
                    {
                        "role": "user",
                        "content": "¿Qué canción recomiendas ahora?"
                    }
                ],
                model=self.model,
                temperature=0.8,
                max_tokens=200
            )

            response = chat_completion.choices[0].message.content.strip()

            if response.startswith("```json"):
                response = response[7:]
            if response.startswith("```"):
                response = response[3:]
            if response.endswith("```"):
                response = response[:-3]
            response = response.strip()

            try:
                data = json.loads(response)

                if "song" not in data or "comment" not in data:
                    raise ValueError("JSON no contiene 'song' o 'comment'")

                data["song"] = str(data["song"]).strip('"').strip("'").strip()
                data["comment"] = str(data["comment"]).strip('"').strip("'").strip()

                logger.info(f"Recomendación generada: song='{data['song']}', comment='{data['comment']}'")
                return data

            except json.JSONDecodeError as e:
                logger.error(f"Error al parsear JSON de la IA: {e}")
                logger.error(f"Respuesta recibida: {response}")
                return self._parse_fallback_response(response, vibe)

        except Exception as e:
            logger.error(f"Error al generar recomendación con Groq: {e}")
            emergency_query = f"{vibe} mix playlist"
            logger.warning(f"⚠️ API de Groq falló. Usando búsqueda de emergencia: {emergency_query}")
            print(f"⚠️ API de Groq falló. Usando búsqueda de emergencia: {emergency_query}")
            return {
                "song": emergency_query,
                "comment": f"🎵 Siguiendo el vibe de {vibe}, aquí viene la siguiente canción!"
            }

    def _parse_fallback_response(self, response: str, vibe: str) -> dict:
        try:
            song = response
            comment = f"🎵 Siguiendo el vibe de {vibe}, aquí viene la siguiente canción!"

            if '"song"' in response or "'song'" in response:
                song_match = re.search(r'["\']song["\']\s*:\s*["\']([^"\']+)["\']', response)
                if song_match:
                    song = song_match.group(1)

            if '"comment"' in response or "'comment'" in response:
                comment_match = re.search(r'["\']comment["\']\s*:\s*["\']([^"\']+)["\']', response)
                if comment_match:
                    comment = comment_match.group(1)

            return {
                "song": song.strip(),
                "comment": comment
            }
        except Exception as e:
            logger.error(f"Error en fallback parsing: {e}")
            return {
                "song": f"{vibe} mix playlist",
                "comment": f"🎵 Siguiendo el vibe de {vibe}, aquí viene la siguiente canción!"
            }
