from __future__ import annotations

import logging
import re

import discord
from discord.ext import commands, tasks

from services.gemini_chat_service import GeminiChatService

WAKE_MESSAGE = "(≧▽≦)\n\n¡Ya desperté!\n¿Pasó algo interesante?"
MENTION_PATTERN = re.compile(r"<@!?\d+>")


class AIChat(commands.Cog):
    def __init__(self, bot: commands.Bot, service: GeminiChatService):
        self.bot = bot
        self.service = service
        self.last_channel_id: int | None = None
        self.wake_announcement.start()

    @commands.Cog.listener()
    async def on_message(self, message: discord.Message) -> None:
        if message.author.bot or self.bot.user is None:
            return
        if self.bot.user not in message.mentions:
            return

        prompt = MENTION_PATTERN.sub("", message.content).strip()
        if not prompt:
            prompt = "Saluda de forma casual."
        self.last_channel_id = message.channel.id

        result = await self.service.reply(message.author.id, prompt)

        if result["error"]:
            logging.warning("Gemini request failed: %s", result["error"])
        status = result["status"]
        filled = min(10, status["fatigue"] // 10)
        bar = f"{'■' * filled}{'□' * (10 - filled)}"
        embed = discord.Embed(
            title="Miki · Fatiga Mental",
            description=result["text"][:4000],
            color=discord.Color.from_rgb(143, 110, 214),
        )
        embed.add_field(
            name=f"{status['phase']} · {status['fatigue']}%",
            value=f"`{bar}`\n{status['lore']}\nSolicitudes: {status['requests_used']}/{status['monthly_limit']}",
            inline=False,
        )
        embed.set_footer(
            text="Memoria reciente: 4 mensajes por usuario; se reinicia al reiniciar Miki."
        )
        try:
            await message.reply(
                embed=embed,
                mention_author=False,
                allowed_mentions=discord.AllowedMentions.none(),
            )
        except (discord.Forbidden, discord.HTTPException):
            logging.exception("Could not send Miki's AI response in channel %s", message.channel.id)

    @tasks.loop(minutes=1)
    async def wake_announcement(self) -> None:
        now = self.service.local_now()
        if now.hour != self.service.wake_hour or now.minute != 0:
            return
        if self.last_channel_id is None:
            return
        channel = self.bot.get_channel(self.last_channel_id)
        if channel is None:
            try:
                channel = await self.bot.fetch_channel(self.last_channel_id)
            except (discord.NotFound, discord.Forbidden, discord.HTTPException):
                return
        try:
            await channel.send(
                WAKE_MESSAGE,
                allowed_mentions=discord.AllowedMentions.none(),
            )
        except (discord.Forbidden, discord.HTTPException):
            logging.exception("Could not send Miki's wake message")

    @wake_announcement.before_loop
    async def before_wake_announcement(self) -> None:
        await self.bot.wait_until_ready()

    def cog_unload(self) -> None:
        self.wake_announcement.cancel()


async def setup(bot: commands.Bot) -> None:
    services = bot.app.services
    if services.gemini_chat is None:
        logging.warning("AI chat is disabled: GEMINI_API_KEY is not configured")
        return
    await bot.add_cog(AIChat(bot, services.gemini_chat))
