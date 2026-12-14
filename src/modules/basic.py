import logging
import random

import discord
from discord import app_commands
from discord.ext import commands

from services.welcome_card import (
    WelcomeCardConfig,
    generate_welcome_card,
    guild_asset_directory,
)


class Basic(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.saludos = [
            "¡Hola!",
            "¡Saludos! Espero que tengas un buen día.",
            "¡Ey! ¿Qué andas haciendo?",
            "¡Hey! Me alegra verte por aquí.",
        ]

    @app_commands.command(name="talk", description="Miki te saluda aleatoriamente")
    async def talk(self, interaction: discord.Interaction):
        await interaction.response.send_message(random.choice(self.saludos))

    @app_commands.command(name="presentarse", description="Miki se presenta de manera oficial")
    async def presentarse(self, interaction: discord.Interaction):
        embed = discord.Embed(
            title="¡Hola a todos! (˶˃ ᵕ ˂˶) .ᐟ.ᐟ ",
            description=f"Soy **Miki**, un bot creado por {interaction.user.mention}. Estoy aquí para darle más vida al chat.",
            color=discord.Color.pink(),
        )
        embed.set_footer(text="¡Usa /ayuda para ver mis comandos!")
        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="say", description="Miki repite lo que dices")
    async def say(self, interaction: discord.Interaction, mensaje: str):
        await interaction.response.send_message(mensaje)

    @app_commands.command(
        name="tutorial_ia",
        description="Explica cómo conversar con la IA de Miki",
    )
    async def tutorial_ia(self, interaction: discord.Interaction) -> None:
        embed = discord.Embed(
            title="Tutorial de IA de Miki",
            description=(
                "Menciona a Miki en un mensaje para empezar. No responde a mensajes "
                "normales si no la mencionas. Por ejemplo: `@Miki hola, ¿cómo estás?`"
            ),
            color=discord.Color.from_rgb(143, 110, 214),
        )
        embed.add_field(
            name="Límites de uso",
            value=(
                "Hay un límite compartido de **15 solicitudes por minuto** y un "
                "presupuesto mensual predeterminado de **14.900 solicitudes**. "
                "Al llegar al **90% de fatiga**, Miki deja de consultar Gemini hasta "
                "el próximo mes."
            ),
            inline=False,
        )
        embed.add_field(
            name="Memoria corta",
            value=(
                "Miki solo conserva los **últimos cuatro mensajes individuales** de "
                "cada usuario. Olvida rápido: no recuerda conversaciones de ayer y "
                "su memoria se borra cuando se reinicia el bot."
            ),
            inline=False,
        )
        embed.add_field(
            name="Horario",
            value=(
                "Duerme de **06:00 a 15:00** según la zona horaria configurada. "
                "Durante ese horario responde con su mensaje de sueño y no usa la API."
            ),
            inline=False,
        )
        embed.set_footer(text="¡Hablemos un ratito! (｡•̀ᴗ-)✧")
        await interaction.response.send_message(embed=embed, ephemeral=True)

    @app_commands.command(name="testdm", description="Prueba si el bot puede enviar DMs")
    async def testdm(self, interaction: discord.Interaction):
        try:
            dm = await interaction.user.create_dm()
            await dm.send(
                "(´▽`) ¡Hola! Este es un mensaje de prueba del bot Miki. ¿Recibes este DM?"
            )
            await interaction.response.send_message(
                "(´▽`) He enviado un mensaje de prueba a tu DM!"
            )
        except discord.Forbidden:
            await interaction.response.send_message(
                "(´；ω；`) El bot NO puede enviar DMs. Verifica tu privacidad en Discord."
            )

    @app_commands.command(
        name="welcome-card-test",
        description="Envía una tarjeta de bienvenida de prueba a un canal",
    )
    @app_commands.guild_only()
    @app_commands.default_permissions(administrator=True)
    @app_commands.checks.has_permissions(administrator=True)
    async def welcome_card_test(
        self,
        interaction: discord.Interaction,
        canal: discord.TextChannel,
    ) -> None:
        guild = interaction.guild
        bot_member = guild.me if guild is not None else None
        if guild is None or bot_member is None:
            await interaction.response.send_message(
                "Este comando solo se puede usar dentro de un servidor.", ephemeral=True
            )
            return

        permissions = canal.permissions_for(bot_member)
        if not permissions.send_messages or not permissions.attach_files:
            await interaction.response.send_message(
                f"Necesito permisos para enviar mensajes y adjuntos en {canal.mention}.",
                ephemeral=True,
            )
            return

        await interaction.response.defer(ephemeral=True, thinking=True)
        try:
            raw_config = await self.bot.app.repositories.guilds.get_setting(
                guild.id, "welcome_card_config"
            )
            config = WelcomeCardConfig.from_json(raw_config)
            card = await generate_welcome_card(
                interaction.user,
                config,
                guild_asset_directory(self.bot.app.settings.database_path, guild.id),
            )
            await canal.send(file=discord.File(card, filename="welcome-test.png"))
        except Exception:
            logging.exception("Could not send a welcome-card test in %s", guild.name)
            await interaction.followup.send(
                "No pude generar o enviar la tarjeta. Revisa los permisos del canal y los logs del bot.",
                ephemeral=True,
            )
            return

        await interaction.followup.send(
            f"Tarjeta de prueba enviada a {canal.mention}.", ephemeral=True
        )

    @app_commands.command(name="ayuda", description="Muestra la lista de comandos disponibles")
    async def ayuda(self, interaction: discord.Interaction):
        embed = discord.Embed(
            title="[INFO] (´▽`) Comandos Disponibles",
            description="Aquí están todas las funcionalidades de Miki (´・ω・`)",
            color=discord.Color.from_rgb(100, 150, 255),
        )

        embed.add_field(
            name="[GIF] (´▽`)ノ Búsqueda de GIFs",
            value="**/gif <búsqueda>**\nBusca un GIF aleatorio (Ex: /gif anime)\n_ _",
            inline=False,
        )

        embed.add_field(
            name="[CLIMA] (´・_・`) Estado del Clima",
            value="**/clima <ciudad> [país]** o **/tiempo <ciudad>**\nObtén el clima actual\n_ _",
            inline=False,
        )

        embed.add_field(
            name="[PROFILE] (๑•́ ω •̀๑) Tu Perfil",
            value="**/profile view** - Mira tu perfil o el de alguien\n**/profile edit** - Ve qué puedes editar\n**/profile set** - Guarda una red\n_ _",
            inline=False,
        )

        embed.add_field(
            name="[MODS] (ง'̀-'́)ง Herramientas de Moderación",
            value="**/clear <numero>** (´▽`) Solo admins\nBorra los últimos N mensajes (máx: 100)\n_ _",
            inline=False,
        )

        embed.add_field(
            name="[FORTUNA] (´▽`) Fortuna del Día",
            value="El bot envía frases de sabiduría cada 12 horas en general\nSon mensajes automáticos para motivarte (´▽`)\n_ _",
            inline=False,
        )

        embed.add_field(
            name="[XP] (๑•́ ω •̀๑) Sistema de Experiencia",
            value="Ganas XP al conversar. Cada servidor tiene su propio progreso y ranking.",
            inline=False,
        )

        embed.add_field(
            name="[CONFIG] Administración",
            value="**/config view** - Ver opciones\n**/config set** - Cambiar un ajuste\nRequiere permiso Administrar Servidor",
            inline=False,
        )

        embed.add_field(
            name="[STATS] (´・_・`) Historial de Palabras",
            value="**/historial**\nMuestra las 10 palabras más repetidas (últimos 100 msgs)\n_ _",
            inline=False,
        )

        embed.add_field(
            name="[TOOLS] (´▽`)ノ Herramientas Generales",
            value=(
                "**/say**, **/presentarse**, **/talk**, **/testdm**, **/ayuda**\n"
                "**/tutorial_ia** - Aprende a conversar con Miki\n_ _"
            ),
            inline=False,
        )

        embed.set_footer(text="¡Diviértete usando Miki! (´▽`)")

        try:
            await interaction.user.send(embed=embed)
            await interaction.response.send_message(
                "(´▽`) ¡Te he enviado la lista de comandos por mensaje directo!", ephemeral=True
            )
        except discord.Forbidden:
            await interaction.response.send_message(
                "(´；ω；`) No puedo enviarte el menú de ayuda. Parece que tienes los Mensajes Directos desactivados en este servidor.",
                ephemeral=True,
            )


async def setup(bot):
    await bot.add_cog(Basic(bot))
