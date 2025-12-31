import asyncio
import discord
from discord import app_commands
from discord.ext import commands

from src.brain import VibeBrain
from src.audio import YTDLSource
from src.utils.logger import setup_logger

logger = setup_logger()


class MusicControls(discord.ui.View):
    def __init__(self, cog_instance):
        super().__init__(timeout=None)
        self.cog = cog_instance

    @discord.ui.button(label="Pausar", style=discord.ButtonStyle.primary, emoji="⏯️")
    async def pause_resume_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.defer()

        try:
            voice_client = interaction.guild.voice_client

            if not voice_client or not voice_client.is_connected():
                await interaction.followup.send("❌ El bot no está conectado a ningún canal de voz.", ephemeral=True)
                return

            if voice_client.is_paused():
                voice_client.resume()
                button.label = "Pausar"
                button.emoji = "⏯️"
                await interaction.followup.send("▶️ Reproducción reanudada", ephemeral=True)
                logger.info(f"Reproducción reanudada por {interaction.user.name} desde botón")
            elif voice_client.is_playing():
                voice_client.pause()
                button.label = "Reanudar"
                button.emoji = "▶️"
                await interaction.followup.send("⏸️ Reproducción pausada", ephemeral=True)
                logger.info(f"Reproducción pausada por {interaction.user.name} desde botón")
            else:
                await interaction.followup.send("❌ No hay música reproduciéndose.", ephemeral=True)

            await interaction.message.edit(view=self)

        except Exception as e:
            logger.error(f"Error en botón pause/resume: {e}")
            print(f"Error: {e}")
            await interaction.followup.send(f"❌ Error: {str(e)}", ephemeral=True)

    @discord.ui.button(label="Saltar", style=discord.ButtonStyle.secondary, emoji="⏭️")
    async def skip_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.defer()

        try:
            voice_client = interaction.guild.voice_client

            if not voice_client or not voice_client.is_connected():
                await interaction.followup.send("❌ El bot no está conectado a ningún canal de voz.", ephemeral=True)
                return

            if not voice_client.is_playing() and not voice_client.is_paused():
                await interaction.followup.send("❌ No hay ninguna canción reproduciéndose.", ephemeral=True)
                return

            voice_client.stop()
            await interaction.followup.send("⏭️ Saltando canción...", ephemeral=True)
            logger.info(f"Canción saltada por {interaction.user.name} desde botón")

        except Exception as e:
            logger.error(f"Error en botón skip: {e}")
            print(f"Error: {e}")
            await interaction.followup.send(f"❌ Error: {str(e)}", ephemeral=True)

    @discord.ui.button(label="Detener", style=discord.ButtonStyle.danger, emoji="⏹️")
    async def stop_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.defer()

        try:
            voice_client = interaction.guild.voice_client

            if not voice_client or not voice_client.is_connected():
                await interaction.followup.send("❌ El bot no está conectado a ningún canal de voz.", ephemeral=True)
                return

            self.cog.current_vibe = None
            self.cog.play_history = []
            self.cog.text_channel = None
            self.cog.last_text_channel = None
            self.cog.now_playing_title = None
            self.cog.dj_comment = None

            while not self.cog.queue.empty():
                try:
                    self.cog.queue.get_nowait()
                except:
                    pass

            if voice_client.is_playing() or voice_client.is_paused():
                voice_client.stop()

            await voice_client.disconnect()

            await interaction.followup.send("⏹️ Bot detenido y desconectado", ephemeral=True)
            logger.info(f"Bot detenido por {interaction.user.name} desde botón")

            for item in self.children:
                item.disabled = True
            await interaction.message.edit(view=self)

        except Exception as e:
            logger.error(f"Error en botón stop: {e}")
            print(f"Error: {e}")
            await interaction.followup.send(f"❌ Error: {str(e)}", ephemeral=True)


class MusicCog(commands.Cog):
    def __init__(self, bot: commands.Bot, brain: VibeBrain):
        self.bot = bot
        self.brain = brain
        self.queue = asyncio.Queue()
        self.current_vibe = None
        self.play_history = []
        self.text_channel = None
        self.last_text_channel = None
        self.now_playing_title = None
        self.dj_comment = None
        logger.info("MusicCog inicializado")

    def is_url(self, text: str) -> bool:
        return text.startswith(('http://', 'https://', 'www.')) or 'youtube.com' in text or 'youtu.be' in text

    async def ensure_voice(self, ctx) -> discord.VoiceClient:
        if isinstance(ctx, discord.Interaction):
            user = ctx.user
            guild = ctx.guild
        else:
            user = ctx.author
            guild = ctx.guild

        if not user.voice or not user.voice.channel:
            raise commands.CommandError("Debes estar en un canal de voz para usar este comando.")

        channel = user.voice.channel
        voice_client = guild.voice_client

        if not voice_client:
            await channel.connect()
            voice_client = guild.voice_client
            logger.info(f"Bot conectado al canal: {channel.name}")

        elif voice_client.channel != channel:
            await voice_client.move_to(channel)
            logger.info(f"Bot movido al canal: {channel.name}")

        return voice_client

    async def play_next(self, voice_client: discord.VoiceClient):
        try:
            print(f"🔮 Consultando IA. Historial actual (Bloqueado): {self.play_history}")
            logger.info(f"🔮 Consultando IA. Historial actual (Bloqueado): {self.play_history}")

            if not self.queue.empty():
                query = await self.queue.get()
                logger.info(f"Reproduciendo siguiente de la cola: {query}")
            elif self.current_vibe:
                logger.info(f"Cola vacía, generando recomendación para vibe: {self.current_vibe}")

                suggestion_data = None
                max_attempts = 3

                for i in range(max_attempts):
                    suggestion_data = self.brain.get_next_recommendation(
                        self.current_vibe,
                        self.play_history
                    )

                    suggestion = suggestion_data.get("song", "").replace('"', '').replace("'", "").strip()

                    print(f"🧠 IA Sugiere (intento {i+1}/{max_attempts}): {suggestion}")
                    logger.info(f"🧠 IA Sugiere (intento {i+1}/{max_attempts}): {suggestion}")

                    is_duplicate = False

                    if suggestion in self.play_history:
                        is_duplicate = True
                        print(f"⚠️ IA sugirió repetido (está en historial): {suggestion}")

                    if self.now_playing_title and self.now_playing_title.lower() in suggestion.lower():
                        is_duplicate = True
                        print(f"⚠️ IA sugirió repetido (contiene now_playing): {suggestion}")

                    if self.now_playing_title and suggestion.lower() in self.now_playing_title.lower():
                        is_duplicate = True
                        print(f"⚠️ IA sugirió repetido (está en now_playing): {suggestion}")

                    if is_duplicate:
                        print(f"⚠️ IA sugirió repetido ({suggestion}). Reintentando ({i+1}/{max_attempts})...")
                        logger.warning(f"⚠️ IA sugirió repetido ({suggestion}). Reintentando ({i+1}/{max_attempts})...")
                        continue
                    else:
                        print(f"✅ Sugerencia válida (no duplicada): {suggestion}")
                        break

                if not suggestion_data or not suggestion_data.get("song") or (suggestion in self.play_history) or (self.now_playing_title and self.now_playing_title.lower() in suggestion.lower()):
                    print(f"⚠️ Fallback: Después de {max_attempts} intentos, usando búsqueda genérica")
                    logger.warning(f"⚠️ Fallback: Después de {max_attempts} intentos, usando búsqueda genérica")
                    suggestion = f"{self.current_vibe} mix"
                    suggestion_data = {
                        "song": suggestion,
                        "comment": f"🎵 Siguiendo el vibe de {self.current_vibe}, aquí viene la siguiente canción!"
                    }
                    print(f"🔄 Fallback sugerencia: {suggestion}")

                query = suggestion_data["song"]
                self.dj_comment = suggestion_data.get("comment", f"🎵 Siguiendo el vibe de {self.current_vibe}, aquí viene la siguiente canción!")
            else:
                logger.info("No hay más música para reproducir")
                return

            try:
                source = await YTDLSource.from_url(query, loop=self.bot.loop, volume=0.5)
            except Exception as e:
                logger.error(f"Error al obtener el audio: {e}")
                if self.current_vibe:
                    self.bot.loop.create_task(self.play_next(voice_client))
                return

            if source.title not in self.play_history:
                self.play_history.append(source.title)
                if len(self.play_history) > 20:
                    self.play_history.pop(0)
                print(f"📝 Write-on-Start: Agregado al historial: {source.title}")
                logger.info(f"📝 Write-on-Start: Agregado al historial: {source.title}")

            self.now_playing_title = source.title
            print(f"🎵 Now Playing guardado: {self.now_playing_title}")
            logger.info(f"🎵 Now Playing guardado: {self.now_playing_title}")

            def after_playing(error):
                if error:
                    logger.error(f"Error en reproducción: {error}")

                if self.current_vibe and hasattr(self, 'dj_comment') and self.dj_comment and self.last_text_channel:
                    try:
                        view = MusicControls(self)
                        self.bot.loop.create_task(
                            self.last_text_channel.send(f"🎙️ **DJ AI:** {self.dj_comment} 🎶", view=view)
                        )
                        self.dj_comment = None
                    except Exception as e:
                        logger.error(f"Error al enviar comentario del DJ: {e}")

                if self.current_vibe or not self.queue.empty():
                    self.bot.loop.create_task(self.play_next(voice_client))

            voice_client.play(source, after=after_playing)

            if self.text_channel:
                try:
                    embed = discord.Embed(
                        title="🎵 Reproduciendo",
                        description=f"**{source.title}**",
                        color=discord.Color.green()
                    )

                    if self.current_vibe:
                        embed.add_field(
                            name="🤖 Auto-DJ",
                            value=f"Vibe: `{self.current_vibe}`",
                            inline=False
                        )

                    if source.duration:
                        minutes = source.duration // 60
                        seconds = source.duration % 60
                        embed.add_field(
                            name="⏱️ Duración",
                            value=f"{minutes}:{seconds:02d}",
                            inline=True
                        )

                    view = MusicControls(self)
                    await self.text_channel.send(embed=embed, view=view)
                except Exception as e:
                    logger.error(f"Error al enviar mensaje: {e}")

            logger.info(f"Reproduciendo: {source.title}")

        except Exception as e:
            logger.error(f"Error en play_next: {e}")
            if self.current_vibe:
                self.bot.loop.create_task(self.play_next(voice_client))

    @app_commands.command(name="play", description="Reproduce música desde YouTube o busca por descripción")
    @app_commands.describe(query="URL de YouTube o descripción de la música que quieres (ej: 'música de batalla')")
    async def play(self, ctx: discord.Interaction, query: str):
        await ctx.response.defer()

        try:
            voice_client = await self.ensure_voice(ctx)

            original_query = query
            used_ai = False

            if self.is_url(query):
                logger.info(f"Reproduciendo URL directa: {query}")
                self.current_vibe = None
            else:
                logger.info(f"Procesando prompt con IA: {query}")
                processed_query = self.brain.get_music_query(query)
                self.current_vibe = original_query
                self.play_history = []
                query = processed_query
                used_ai = True

            if voice_client.is_playing() or voice_client.is_paused():
                await self.queue.put(query)
                message_text = "🎵 Canción agregada a la cola"
                if used_ai:
                    message_text += f"\n🧠 Vibe detectado: {original_query} -> 🎵 Buscando: {query}"

                embed = discord.Embed(
                    title="➕ Agregado a la cola",
                    description=message_text,
                    color=discord.Color.blue()
                )
                await ctx.followup.send(embed=embed)
                return

            self.text_channel = ctx.channel
            self.last_text_channel = ctx.channel

            try:
                source = await YTDLSource.from_url(query, loop=self.bot.loop, volume=0.5)
            except Exception as e:
                logger.error(f"Error al obtener el audio: {e}")
                await ctx.followup.send(f"❌ Error al obtener el audio: {str(e)}")
                return

            if source.title not in self.play_history:
                self.play_history.append(source.title)
                if len(self.play_history) > 20:
                    self.play_history.pop(0)
                print(f"📝 Write-on-Start: Agregado al historial: {source.title}")
                logger.info(f"📝 Write-on-Start: Agregado al historial: {source.title}")

            self.now_playing_title = source.title
            print(f"🎵 Now Playing guardado: {self.now_playing_title}")
            logger.info(f"🎵 Now Playing guardado: {self.now_playing_title}")

            if used_ai:
                self.current_vibe = original_query

            def after_playing(error):
                if error:
                    logger.error(f"Error en reproducción: {error}")

                if self.current_vibe or not self.queue.empty():
                    self.bot.loop.create_task(self.play_next(voice_client))

            voice_client.play(source, after=after_playing)

            if used_ai:
                message_text = f"🧠 Vibe detectado: {original_query} -> 🎵 Buscando: {query}"
            else:
                message_text = "🎵 Reproduciendo URL"

            embed = discord.Embed(
                title="🎵 Iniciando reproducción",
                description=message_text,
                color=discord.Color.green()
            )

            if used_ai:
                embed.add_field(
                    name="🤖 Auto-DJ Activado",
                    value="La música continuará automáticamente basada en tu vibe",
                    inline=False
                )

            await ctx.followup.send(embed=embed)

        except commands.CommandError as e:
            await ctx.followup.send(f"❌ {str(e)}")
        except Exception as e:
            logger.error(f"Error en comando play: {e}")
            await ctx.followup.send(f"❌ Error inesperado: {str(e)}")

    @app_commands.command(name="stop", description="Detiene la música y desconecta al bot")
    async def stop(self, ctx: discord.Interaction):
        try:
            voice_client = ctx.guild.voice_client

            if not voice_client or not voice_client.is_connected():
                await ctx.response.send_message("❌ El bot no está conectado a ningún canal de voz.")
                return

            self.current_vibe = None
            self.play_history = []
            self.text_channel = None
            self.last_text_channel = None
            self.now_playing_title = None
            self.dj_comment = None

            while not self.queue.empty():
                try:
                    self.queue.get_nowait()
                except:
                    pass

            if voice_client.is_playing() or voice_client.is_paused():
                voice_client.stop()

            await voice_client.disconnect()

            embed = discord.Embed(
                title="⏹️ Detenido",
                description="La música se ha detenido y el bot se ha desconectado.",
                color=discord.Color.red()
            )

            await ctx.response.send_message(embed=embed)
            logger.info(f"Bot desconectado del servidor: {ctx.guild.name}")

        except Exception as e:
            logger.error(f"Error en comando stop: {e}")
            await ctx.response.send_message(f"❌ Error al detener: {str(e)}")

    @app_commands.command(name="skip", description="Salta la canción actual")
    async def skip(self, ctx: discord.Interaction):
        try:
            voice_client = ctx.guild.voice_client

            if not voice_client or not voice_client.is_connected():
                await ctx.response.send_message("❌ El bot no está conectado a ningún canal de voz.")
                return

            if not voice_client.is_playing() and not voice_client.is_paused():
                await ctx.response.send_message("❌ No hay ninguna canción reproduciéndose.")
                return

            voice_client.stop()

            embed = discord.Embed(
                title="⏭️ Saltando canción...",
                description="Saltando a la siguiente canción.",
                color=discord.Color.orange()
            )

            await ctx.response.send_message(embed=embed)
            logger.info(f"Canción saltada por {ctx.user.name}")

        except Exception as e:
            logger.error(f"Error en comando skip: {e}")
            await ctx.response.send_message(f"❌ Error al saltar: {str(e)}")

    @app_commands.command(name="pause", description="Pausa la reproducción")
    async def pause(self, ctx: discord.Interaction):
        try:
            voice_client = ctx.guild.voice_client

            if not voice_client or not voice_client.is_connected():
                await ctx.response.send_message("❌ El bot no está conectado a ningún canal de voz.")
                return

            if not voice_client.is_playing():
                await ctx.response.send_message("❌ No hay ninguna canción reproduciéndose.")
                return

            if voice_client.is_paused():
                await ctx.response.send_message("⏸️ La música ya está pausada.")
                return

            voice_client.pause()

            embed = discord.Embed(
                title="⏸️ Pausado",
                description="La reproducción ha sido pausada.",
                color=discord.Color.blue()
            )

            await ctx.response.send_message(embed=embed)
            logger.info(f"Reproducción pausada por {ctx.user.name}")

        except Exception as e:
            logger.error(f"Error en comando pause: {e}")
            await ctx.response.send_message(f"❌ Error al pausar: {str(e)}")

    @app_commands.command(name="resume", description="Reanuda la reproducción")
    async def resume(self, ctx: discord.Interaction):
        try:
            voice_client = ctx.guild.voice_client

            if not voice_client or not voice_client.is_connected():
                await ctx.response.send_message("❌ El bot no está conectado a ningún canal de voz.")
                return

            if not voice_client.is_paused():
                await ctx.response.send_message("▶️ La música no está pausada.")
                return

            voice_client.resume()

            embed = discord.Embed(
                title="▶️ Reanudado",
                description="La reproducción ha sido reanudada.",
                color=discord.Color.green()
            )

            await ctx.response.send_message(embed=embed)
            logger.info(f"Reproducción reanudada por {ctx.user.name}")

        except Exception as e:
            logger.error(f"Error en comando resume: {e}")
            await ctx.response.send_message(f"❌ Error al reanudar: {str(e)}")

    @app_commands.command(name="queue", description="Muestra la cola de reproducción y el vibe actual")
    async def queue(self, ctx: discord.Interaction):
        try:
            voice_client = ctx.guild.voice_client

            if not voice_client or not voice_client.is_connected():
                await ctx.response.send_message("❌ El bot no está conectado a ningún canal de voz.")
                return

            queue_items = []
            temp_queue = asyncio.Queue()

            while not self.queue.empty():
                try:
                    item = await self.queue.get()
                    queue_items.append(item)
                    await temp_queue.put(item)
                except:
                    break

            while not temp_queue.empty():
                try:
                    item = await temp_queue.get()
                    await self.queue.put(item)
                except:
                    break

            embed = discord.Embed(
                title="📋 Cola de Reproducción",
                color=discord.Color.blue()
            )

            if self.current_vibe:
                embed.add_field(
                    name="🤖 Auto-DJ",
                    value=f"**Vibe activo:** `{self.current_vibe}`\n"
                          f"**Canciones reproducidas:** {len(self.play_history)}",
                    inline=False
                )
            else:
                embed.add_field(
                    name="🤖 Auto-DJ",
                    value="❌ No hay vibe activo",
                    inline=False
                )

            if voice_client.is_playing():
                status = "▶️ Reproduciendo"
            elif voice_client.is_paused():
                status = "⏸️ Pausado"
            else:
                status = "⏹️ Detenido"

            embed.add_field(
                name="Estado",
                value=status,
                inline=True
            )

            if queue_items:
                queue_text = "\n".join([f"{i+1}. {item[:50]}" for i, item in enumerate(queue_items[:10])])
                if len(queue_items) > 10:
                    queue_text += f"\n... y {len(queue_items) - 10} más"
                embed.add_field(
                    name=f"🎵 Cola ({len(queue_items)} canciones)",
                    value=queue_text or "Vacía",
                    inline=False
                )
            else:
                embed.add_field(
                    name="🎵 Cola",
                    value="La cola está vacía",
                    inline=False
                )

            if self.play_history:
                recent_history = "\n".join([f"• {song[:50]}" for song in self.play_history[-3:]])
                embed.add_field(
                    name="📜 Recientes",
                    value=recent_history,
                    inline=False
                )

            await ctx.response.send_message(embed=embed)

        except Exception as e:
            logger.error(f"Error en comando queue: {e}")
            await ctx.response.send_message(f"❌ Error al mostrar la cola: {str(e)}")

    @commands.command(name='skip')
    async def skip_prefix(self, ctx: commands.Context):
        try:
            voice_client = ctx.guild.voice_client

            if not voice_client or not voice_client.is_connected():
                await ctx.send("❌ El bot no está conectado a ningún canal de voz.")
                return

            if not voice_client.is_playing() and not voice_client.is_paused():
                await ctx.send("❌ No hay ninguna canción reproduciéndose.")
                return

            voice_client.stop()

            await ctx.send("⏭️ Saltando canción...")
            logger.info(f"Canción saltada por {ctx.author.name}")

        except Exception as e:
            logger.error(f"Error en comando skip: {e}")
            await ctx.send(f"❌ Error al saltar: {str(e)}")

    @commands.command(name='pause')
    async def pause_prefix(self, ctx: commands.Context):
        try:
            voice_client = ctx.guild.voice_client

            if not voice_client or not voice_client.is_connected():
                await ctx.send("❌ El bot no está conectado a ningún canal de voz.")
                return

            if not voice_client.is_playing():
                await ctx.send("❌ No hay ninguna canción reproduciéndose.")
                return

            if voice_client.is_paused():
                await ctx.send("⏸️ La música ya está pausada.")
                return

            voice_client.pause()
            await ctx.send("⏸️ Pausado")
            logger.info(f"Reproducción pausada por {ctx.author.name}")

        except Exception as e:
            logger.error(f"Error en comando pause: {e}")
            await ctx.send(f"❌ Error al pausar: {str(e)}")

    @commands.command(name='resume')
    async def resume_prefix(self, ctx: commands.Context):
        try:
            voice_client = ctx.guild.voice_client

            if not voice_client or not voice_client.is_connected():
                await ctx.send("❌ El bot no está conectado a ningún canal de voz.")
                return

            if not voice_client.is_paused():
                await ctx.send("▶️ La música no está pausada.")
                return

            voice_client.resume()
            await ctx.send("▶️ Reanudando")
            logger.info(f"Reproducción reanudada por {ctx.author.name}")

        except Exception as e:
            logger.error(f"Error en comando resume: {e}")
            await ctx.send(f"❌ Error al reanudar: {str(e)}")

    @commands.command(name='queue')
    async def queue_prefix(self, ctx: commands.Context):
        try:
            voice_client = ctx.guild.voice_client

            if not voice_client or not voice_client.is_connected():
                await ctx.send("❌ El bot no está conectado a ningún canal de voz.")
                return

            queue_items = []
            temp_queue = asyncio.Queue()

            while not self.queue.empty():
                try:
                    item = await self.queue.get()
                    queue_items.append(item)
                    await temp_queue.put(item)
                except:
                    break

            while not temp_queue.empty():
                try:
                    item = await temp_queue.get()
                    await self.queue.put(item)
                except:
                    break

            message_parts = []

            if self.current_vibe:
                message_parts.append(f"🤖 **Auto-DJ:** Vibe activo: `{self.current_vibe}`")
                message_parts.append(f"📊 Canciones reproducidas: {len(self.play_history)}")
            else:
                message_parts.append("🤖 **Auto-DJ:** ❌ No hay vibe activo")

            if voice_client.is_playing():
                status = "▶️ Reproduciendo"
            elif voice_client.is_paused():
                status = "⏸️ Pausado"
            else:
                status = "⏹️ Detenido"
            message_parts.append(f"**Estado:** {status}")

            if queue_items:
                message_parts.append(f"\n🎵 **Cola ({len(queue_items)} canciones):**")
                for i, item in enumerate(queue_items[:10], 1):
                    message_parts.append(f"{i}. {item[:50]}")
                if len(queue_items) > 10:
                    message_parts.append(f"... y {len(queue_items) - 10} más")
            else:
                message_parts.append("\n🎵 **Cola:** La cola está vacía")

            if self.play_history:
                message_parts.append(f"\n📜 **Recientes:**")
                for song in self.play_history[-3:]:
                    message_parts.append(f"• {song[:50]}")

            await ctx.send("\n".join(message_parts))

        except Exception as e:
            logger.error(f"Error en comando queue: {e}")
            await ctx.send(f"❌ Error al mostrar la cola: {str(e)}")


async def setup(bot: commands.Bot):
    brain = VibeBrain()
    await bot.add_cog(MusicCog(bot, brain))
    logger.info("MusicCog cargado correctamente")
