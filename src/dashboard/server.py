from __future__ import annotations

import asyncio
import hmac
import ipaddress
import json
import logging
import secrets
import socket
import time
from dataclasses import asdict
from io import BytesIO
from pathlib import Path
from urllib.parse import urlencode, urlparse

import aiohttp
import discord
from aiohttp import web
from PIL import Image, ImageFont

from services.welcome_card import (
    WelcomeCardConfig,
    download_image,
    guild_asset_directory,
    render_welcome_card,
)

DISCORD_API = "https://discord.com/api/v10"
ADMIN_PERMISSION = 1 << 3
ASSET_LIMIT = 8 * 1024 * 1024
SESSION_TTL = 8 * 60 * 60


class _PublicAddressResolver(aiohttp.abc.AbstractResolver):
    def __init__(self, hostname: str, records: list[tuple]):
        self.hostname = hostname
        self.records = records

    async def resolve(self, host: str, port: int = 0, family: int = socket.AF_INET) -> list[dict]:
        if host != self.hostname:
            raise OSError("Unexpected hostname lookup")
        return [
            {
                "hostname": host,
                "host": record[4][0],
                "port": port,
                "family": record[0],
                "proto": record[2],
                "flags": record[3],
            }
            for record in self.records
            if family in (socket.AF_UNSPEC, record[0])
        ]

    async def close(self) -> None:
        return None


class WelcomeDashboard:
    def __init__(self, bot, settings):
        self.bot = bot
        self.settings = settings
        self.sessions: dict[str, dict] = {}
        self.pending_states: dict[str, float] = {}
        self.runner: web.AppRunner | None = None
        self.secure_cookie = settings.dashboard_redirect_uri.startswith("https://")

    async def start(self) -> None:
        app = web.Application(client_max_size=ASSET_LIMIT + 1024 * 1024)
        app.router.add_get("/", self.index)
        app.router.add_get("/static/{name}", self.static_file)
        app.router.add_get("/login", self.login)
        app.router.add_get("/oauth/callback", self.oauth_callback)
        app.router.add_post("/logout", self.logout)
        app.router.add_get("/api/session", self.get_session)
        app.router.add_get("/api/guilds/{guild_id:\\d+}/settings", self.get_settings)
        app.router.add_put("/api/guilds/{guild_id:\\d+}/settings", self.put_settings)
        app.router.add_post("/api/guilds/{guild_id:\\d+}/assets/{kind}", self.put_asset)
        app.router.add_delete("/api/guilds/{guild_id:\\d+}/assets/{kind}", self.delete_asset)
        app.router.add_post("/api/guilds/{guild_id:\\d+}/preview", self.preview)
        app.router.add_post("/api/guilds/{guild_id:\\d+}/test", self.send_test)
        self.runner = web.AppRunner(app, access_log=None)
        await self.runner.setup()
        site = web.TCPSite(self.runner, self.settings.dashboard_host, self.settings.dashboard_port)
        await site.start()
        logging.info(
            "Welcome-card dashboard listening at http://127.0.0.1:%s", self.settings.dashboard_port
        )

    async def close(self) -> None:
        if self.runner:
            await self.runner.cleanup()

    async def index(self, request: web.Request) -> web.StreamResponse:
        return web.FileResponse(Path(__file__).parent / "static" / "index.html")

    async def static_file(self, request: web.Request) -> web.StreamResponse:
        name = request.match_info["name"]
        if name not in {"app.js", "styles.css"}:
            raise web.HTTPNotFound()
        return web.FileResponse(Path(__file__).parent / "static" / name)

    async def login(self, request: web.Request) -> web.StreamResponse:
        state = secrets.token_urlsafe(32)
        now = time.time()
        self.pending_states = {
            pending: expiry for pending, expiry in self.pending_states.items() if expiry > now
        }
        self.pending_states[state] = now + 600
        params = {
            "client_id": self.settings.dashboard_client_id,
            "redirect_uri": self.settings.dashboard_redirect_uri,
            "response_type": "code",
            "scope": "identify guilds",
            "state": state,
        }
        location = f"https://discord.com/oauth2/authorize?{urlencode(params)}"
        response = web.HTTPFound(location)
        response.set_cookie(
            "miki_oauth_state",
            state,
            httponly=True,
            secure=self.secure_cookie,
            samesite="Lax",
            max_age=600,
            path="/",
        )
        raise response

    async def oauth_callback(self, request: web.Request) -> web.StreamResponse:
        state = request.query.get("state", "")
        cookie_state = request.cookies.get("miki_oauth_state", "")
        if (
            not state
            or not state.isascii()
            or not hmac.compare_digest(state, cookie_state)
            or self.pending_states.get(state, 0) < time.time()
        ):
            raise web.HTTPBadRequest(text="OAuth state is invalid. Start again from the dashboard.")
        self.pending_states.pop(state, None)
        if request.query.get("error"):
            raise web.HTTPForbidden(text="Discord sign-in was cancelled.")
        code = request.query.get("code")
        if not code:
            raise web.HTTPBadRequest(text="Discord did not return an authorization code.")

        timeout = aiohttp.ClientTimeout(total=15)
        async with aiohttp.ClientSession(timeout=timeout) as session:
            async with session.post(
                "https://discord.com/api/oauth2/token",
                data={
                    "client_id": self.settings.dashboard_client_id,
                    "client_secret": self.settings.dashboard_client_secret,
                    "grant_type": "authorization_code",
                    "code": code,
                    "redirect_uri": self.settings.dashboard_redirect_uri,
                },
            ) as response:
                if response.status != 200:
                    try:
                        error_data = await response.json(content_type=None)
                    except (aiohttp.ContentTypeError, ValueError):
                        error_data = {}
                    error_code = str(error_data.get("error", ""))[:80]
                    error_description = str(error_data.get("error_description", ""))[:240]
                    logging.error(
                        "Discord OAuth token exchange failed (HTTP %s): error=%r description=%r",
                        response.status,
                        error_code,
                        error_description,
                    )
                    detail = f" Discord error: {error_code}." if error_code else ""
                    if error_description:
                        detail += f" {error_description}"
                    raise web.HTTPBadGateway(
                        text="Discord rejected the sign-in token exchange." + detail
                    )
                token_data = await response.json()

            access_token = token_data.get("access_token")
            if not access_token:
                raise web.HTTPBadGateway(text="Discord did not return an access token.")
            async with session.get(
                f"{DISCORD_API}/users/@me",
                headers={"Authorization": f"Bearer {access_token}"},
            ) as response:
                response.raise_for_status()
                user = await response.json()

        session_id = secrets.token_urlsafe(32)
        now = time.time()
        self.sessions = {
            key: value for key, value in self.sessions.items() if value["expires"] > now
        }
        self.sessions[session_id] = {
            "access_token": access_token,
            "user": user,
            "csrf": secrets.token_urlsafe(24),
            "expires": now + SESSION_TTL,
            "guilds": None,
            "guilds_at": 0,
        }
        result = web.HTTPFound("/")
        result.set_cookie(
            "miki_session",
            session_id,
            httponly=True,
            secure=self.secure_cookie,
            samesite="Lax",
            max_age=SESSION_TTL,
            path="/",
        )
        result.del_cookie("miki_oauth_state", path="/")
        raise result

    def _session(self, request: web.Request) -> dict:
        session_id = request.cookies.get("miki_session", "")
        session = self.sessions.get(session_id)
        if not session or session["expires"] < time.time():
            if session_id:
                self.sessions.pop(session_id, None)
            raise web.HTTPUnauthorized(text="Sign in with Discord to continue.")
        return session

    def _check_csrf(self, request: web.Request, session: dict) -> None:
        supplied = request.headers.get("X-CSRF-Token", "")
        if (
            not supplied
            or not supplied.isascii()
            or not hmac.compare_digest(supplied, session["csrf"])
        ):
            raise web.HTTPForbidden(text="Invalid request token.")

    async def _discord_guilds(self, session: dict) -> list[dict]:
        if session["guilds"] is not None and time.time() - session["guilds_at"] < 60:
            return session["guilds"]
        async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=15)) as http:
            async with http.get(
                f"{DISCORD_API}/users/@me/guilds",
                headers={"Authorization": f"Bearer {session['access_token']}"},
            ) as response:
                if response.status == 401:
                    raise web.HTTPUnauthorized(text="Discord session expired. Sign in again.")
                response.raise_for_status()
                guilds = await response.json()
        session["guilds"] = guilds
        session["guilds_at"] = time.time()
        return guilds

    async def _authorized_guild(self, request: web.Request) -> tuple[dict, discord.Guild]:
        session = self._session(request)
        guild_id = int(request.match_info["guild_id"])
        guild = self.bot.get_guild(guild_id)
        if guild is None:
            raise web.HTTPNotFound(text="Miki is not in this server.")
        is_admin = False
        for user_guild in await self._discord_guilds(session):
            if int(user_guild["id"]) == guild_id:
                is_admin = user_guild.get("owner", False) or bool(
                    int(user_guild.get("permissions", "0")) & ADMIN_PERMISSION
                )
                break
        if not is_admin:
            raise web.HTTPForbidden(text="You must be a server administrator.")
        return session, guild

    async def get_session(self, request: web.Request) -> web.Response:
        session = self._session(request)
        guilds = await self._discord_guilds(session)
        manageable = []
        for item in guilds:
            try:
                is_admin = item.get("owner", False) or bool(
                    int(item.get("permissions", "0")) & ADMIN_PERMISSION
                )
            except (TypeError, ValueError):
                is_admin = False
            guild_id = int(item["id"])
            guild = self.bot.get_guild(guild_id)
            if is_admin and guild:
                manageable.append({"id": str(guild_id), "name": guild.name})
        user = session["user"]
        return web.json_response(
            {
                "user": user.get("global_name") or user.get("username"),
                "csrf": session["csrf"],
                "guilds": manageable,
            }
        )

    async def logout(self, request: web.Request) -> web.Response:
        session = self._session(request)
        self._check_csrf(request, session)
        self.sessions.pop(request.cookies.get("miki_session", ""), None)
        response = web.json_response({"ok": True})
        response.del_cookie("miki_session", path="/")
        return response

    async def get_settings(self, request: web.Request) -> web.Response:
        _, guild = await self._authorized_guild(request)
        raw = await self.bot.app.repositories.guilds.get_setting(guild.id, "welcome_card_config")
        config = WelcomeCardConfig.from_json(raw)
        result = asdict(config)
        directory = self._asset_dir(guild.id)
        result["background_asset"] = (directory / "background.png").is_file()
        result["font_asset"] = (directory / "font.ttf").is_file()
        channels = [
            {"id": str(channel.id), "name": channel.name}
            for channel in guild.text_channels
            if guild.me
            and channel.permissions_for(guild.me).send_messages
            and channel.permissions_for(guild.me).attach_files
        ]
        return web.json_response({"settings": result, "channels": channels})

    async def put_settings(self, request: web.Request) -> web.Response:
        session, guild = await self._authorized_guild(request)
        self._check_csrf(request, session)
        try:
            config = WelcomeCardConfig.from_payload(await request.json())
        except (ValueError, TypeError, json.JSONDecodeError) as error:
            raise web.HTTPBadRequest(text=str(error)) from error
        if config.channel_id:
            channel = guild.get_channel(int(config.channel_id))
            if not isinstance(channel, discord.TextChannel):
                raise web.HTTPBadRequest(text="Elige un canal de texto de este servidor.")
            if guild.me is None:
                raise web.HTTPServiceUnavailable(text="Miki todavía no está listo en ese servidor.")
            permissions = channel.permissions_for(guild.me)
            if not permissions.send_messages or not permissions.attach_files:
                raise web.HTTPBadRequest(
                    text="Miki necesita permisos para enviar mensajes y adjuntos en ese canal."
                )
        await self.bot.app.repositories.guilds.set_setting(
            guild.id, "welcome_card_config", config.to_json()
        )
        return web.json_response(asdict(config))

    async def put_asset(self, request: web.Request) -> web.Response:
        session, guild = await self._authorized_guild(request)
        self._check_csrf(request, session)
        kind = request.match_info["kind"]
        if kind not in {"background", "font"}:
            raise web.HTTPNotFound()
        if request.content_type == "application/json":
            payload = await request.json()
            data = await self._download_external(payload.get("url", ""))
        else:
            reader = await request.multipart()
            field = await reader.next()
            if field is None or field.name != "file":
                raise web.HTTPBadRequest(text="Choose a file to upload.")
            data = bytearray()
            while chunk := await field.read_chunk(64 * 1024):
                data.extend(chunk)
                if len(data) > ASSET_LIMIT:
                    raise web.HTTPRequestEntityTooLarge(max_size=ASSET_LIMIT, actual_size=len(data))
            data = bytes(data)
        directory = self._asset_dir(guild.id)
        directory.mkdir(parents=True, exist_ok=True)
        if kind == "background":
            await asyncio.to_thread(self._save_background, data, directory / "background.png")
        else:
            await asyncio.to_thread(self._save_font, data, directory / "font.ttf")
        return web.json_response({"ok": True, "kind": kind})

    async def delete_asset(self, request: web.Request) -> web.Response:
        session, guild = await self._authorized_guild(request)
        self._check_csrf(request, session)
        kind = request.match_info["kind"]
        if kind not in {"background", "font"}:
            raise web.HTTPNotFound()
        path = self._asset_dir(guild.id) / (
            "background.png" if kind == "background" else "font.ttf"
        )
        path.unlink(missing_ok=True)
        return web.json_response({"ok": True})

    async def _download_external(self, url: str) -> bytes:
        parsed = urlparse(url)
        if parsed.scheme != "https" or not parsed.hostname or parsed.username or parsed.password:
            raise web.HTTPBadRequest(text="Use a direct HTTPS link to a public asset.")
        try:
            port = parsed.port
        except ValueError as error:
            raise web.HTTPBadRequest(text="The asset URL has an invalid port.") from error
        if port not in (None, 443):
            raise web.HTTPBadRequest(text="Only HTTPS links on port 443 are allowed.")
        try:
            addresses = await asyncio.get_running_loop().getaddrinfo(
                parsed.hostname, 443, type=socket.SOCK_STREAM
            )
        except OSError as error:
            raise web.HTTPBadRequest(text="Could not resolve the asset URL.") from error
        if not addresses or any(
            not ipaddress.ip_address(address[4][0]).is_global for address in addresses
        ):
            raise web.HTTPBadRequest(text="The asset URL must resolve to a public address.")
        try:
            async with aiohttp.ClientSession(
                timeout=aiohttp.ClientTimeout(total=20),
                connector=aiohttp.TCPConnector(
                    resolver=_PublicAddressResolver(parsed.hostname, addresses)
                ),
            ) as session:
                async with session.get(url, allow_redirects=False) as response:
                    if response.status != 200:
                        raise web.HTTPBadRequest(
                            text="The asset link must return HTTP 200 directly."
                        )
                    data = bytearray()
                    async for chunk in response.content.iter_chunked(64 * 1024):
                        data.extend(chunk)
                        if len(data) > ASSET_LIMIT:
                            raise web.HTTPRequestEntityTooLarge(
                                max_size=ASSET_LIMIT, actual_size=len(data)
                            )
                    return bytes(data)
        except aiohttp.ClientError as error:
            raise web.HTTPBadRequest(text="Could not download the asset from that URL.") from error

    @staticmethod
    def _save_background(data: bytes, path: Path) -> None:
        try:
            with Image.open(BytesIO(data)) as image:
                if image.width * image.height > 16_000_000:
                    raise ValueError("Image dimensions are too large.")
                image.load()
                image.convert("RGB").save(path, format="PNG", optimize=True)
        except (OSError, ValueError, Image.DecompressionBombError) as error:
            raise web.HTTPBadRequest(
                text="Use a valid PNG, JPEG, or WebP image under 8 MiB."
            ) from error

    @staticmethod
    def _save_font(data: bytes, path: Path) -> None:
        try:
            ImageFont.truetype(BytesIO(data), 24)
            path.write_bytes(data)
        except (OSError, ValueError) as error:
            raise web.HTTPBadRequest(
                text="Use a valid TTF or OTF font file under 8 MiB."
            ) from error

    async def preview(self, request: web.Request) -> web.Response:
        session, guild = await self._authorized_guild(request)
        self._check_csrf(request, session)
        try:
            config = WelcomeCardConfig.from_payload(await request.json())
        except (ValueError, TypeError, json.JSONDecodeError) as error:
            raise web.HTTPBadRequest(text=str(error)) from error
        return await self._render_preview(session, guild, config)

    async def send_test(self, request: web.Request) -> web.Response:
        session, guild = await self._authorized_guild(request)
        self._check_csrf(request, session)
        try:
            body = await request.json()
            channel_id = int(body["channel_id"])
            config = WelcomeCardConfig.from_payload(body["settings"])
        except (KeyError, TypeError, ValueError, json.JSONDecodeError) as error:
            raise web.HTTPBadRequest(text="Choose a valid channel and card settings.") from error
        channel = guild.get_channel(channel_id)
        if not isinstance(channel, discord.TextChannel):
            raise web.HTTPBadRequest(text="El canal elegido no es un canal de texto.")
        if guild.me is None:
            raise web.HTTPServiceUnavailable(text="Miki aún no está listo en ese servidor.")
        permissions = channel.permissions_for(guild.me)
        if not permissions.send_messages or not permissions.attach_files:
            raise web.HTTPForbidden(
                text="Miki necesita permiso para enviar mensajes y adjuntos en ese canal."
            )
        image_response = await self._render_preview(session, guild, config)
        image_data = image_response.body
        await channel.send(file=discord.File(BytesIO(image_data), filename="welcome-preview.png"))
        return web.json_response({"ok": True})

    async def _render_preview(self, session: dict, guild: discord.Guild, config: WelcomeCardConfig):
        bot_member = guild.me
        if bot_member is None:
            raise web.HTTPNotFound(text="Miki is not available in this server.")
        avatar_url = bot_member.display_avatar.with_size(256).with_static_format("png").url
        try:
            avatar_data = await download_image(avatar_url)
        except (aiohttp.ClientError, ValueError) as error:
            raise web.HTTPBadGateway(text="Could not download the preview avatar.") from error
        user = session["user"]
        name = user.get("global_name") or user.get("username") or "Usuario"
        png = await asyncio.to_thread(
            render_welcome_card,
            avatar_data,
            name,
            guild.name,
            guild.member_count or 1,
            config,
            self._asset_dir(guild.id),
        )
        return web.Response(body=png, content_type="image/png")

    def _asset_dir(self, guild_id: int) -> Path:
        return guild_asset_directory(self.settings.database_path, guild_id)
