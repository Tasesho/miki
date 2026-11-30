from __future__ import annotations

import asyncio
import io
import json
import re
from dataclasses import asdict, dataclass
from pathlib import Path

import aiohttp
from PIL import Image, ImageDraw, ImageFilter, ImageFont

CARD_SIZE = (800, 300)
AVATAR_SIZE = 180
ASSETS_DIR = Path(__file__).resolve().parents[2] / "assets"
AVATAR_LIMIT = 8 * 1024 * 1024
COLOR_PATTERN = re.compile(r"^#[0-9a-fA-F]{6}$")
TEMPLATE_PATTERN = re.compile(r"\{(user|server|member_count)(:04d)?\}")
DEFAULTS = {
    "enabled": True,
    "tag": "// BIENVENIDO A {server}",
    "title": "¡Bienvenido, {user}!",
    "subtitle": "MIEMBRO #{member_count:04d}",
    "channel_id": None,
    "accent_color": "#A78BFA",
    "text_color": "#F8FAFC",
    "muted_color": "#CBD5E1",
    "background_color": "#141726",
}


@dataclass(frozen=True)
class WelcomeCardConfig:
    enabled: bool = True
    tag: str = DEFAULTS["tag"]
    title: str = DEFAULTS["title"]
    subtitle: str = DEFAULTS["subtitle"]
    channel_id: str | None = None
    accent_color: str = DEFAULTS["accent_color"]
    text_color: str = DEFAULTS["text_color"]
    muted_color: str = DEFAULTS["muted_color"]
    background_color: str = DEFAULTS["background_color"]

    @classmethod
    def from_json(cls, raw: str | None) -> WelcomeCardConfig:
        if not raw:
            return cls()
        try:
            return cls.from_payload(json.loads(raw))
        except (json.JSONDecodeError, TypeError, ValueError):
            return cls()

    @classmethod
    def from_payload(cls, payload: dict) -> WelcomeCardConfig:
        if not isinstance(payload, dict):
            raise ValueError("La configuración debe ser un objeto JSON.")
        unknown = set(payload) - set(DEFAULTS)
        if unknown:
            raise ValueError(f"Campo desconocido: {sorted(unknown)[0]}")
        values = DEFAULTS | payload
        if not isinstance(values["enabled"], bool):
            raise ValueError("La opción enabled debe ser verdadera o falsa.")
        for field in ("tag", "title", "subtitle"):
            value = values[field]
            if not isinstance(value, str) or not value.strip() or len(value) > 200:
                raise ValueError(f"{field} debe tener entre 1 y 200 caracteres.")
            if re.sub(TEMPLATE_PATTERN, "", value).find("{") != -1:
                raise ValueError("Las variables permitidas son {user}, {server} y {member_count}.")
        channel_id = values["channel_id"]
        if channel_id is not None and (
            not isinstance(channel_id, str) or not channel_id.isdigit() or int(channel_id) <= 0
        ):
            raise ValueError("channel_id debe ser un ID de canal numérico o null.")
        for field in ("accent_color", "text_color", "muted_color", "background_color"):
            if not isinstance(values[field], str) or not COLOR_PATTERN.fullmatch(values[field]):
                raise ValueError(f"{field} debe ser un color hexadecimal de seis dígitos.")
        return cls(**values)

    def to_json(self) -> str:
        return json.dumps(asdict(self), ensure_ascii=False)

    def render_text(self, template: str, *, user: str, server: str, member_count: int) -> str:
        values = {"user": user, "server": server, "member_count": member_count}

        def replace(match: re.Match) -> str:
            value = values[match.group(1)]
            return f"{value:04d}" if match.group(2) else str(value)

        return TEMPLATE_PATTERN.sub(replace, template)


async def download_image(url: str) -> bytes:
    timeout = aiohttp.ClientTimeout(total=10)
    async with aiohttp.ClientSession(timeout=timeout) as session:
        async with session.get(url) as response:
            response.raise_for_status()
            data = bytearray()
            async for chunk in response.content.iter_chunked(64 * 1024):
                data.extend(chunk)
                if len(data) > AVATAR_LIMIT:
                    raise ValueError("La imagen supera el límite de 8 MiB.")
            return bytes(data)


async def generate_welcome_card(
    member,
    config: WelcomeCardConfig | None = None,
    asset_directory: Path | None = None,
) -> io.BytesIO:
    config = config or WelcomeCardConfig()
    asset_directory = asset_directory or ASSETS_DIR
    avatar_url = member.display_avatar.with_size(256).with_static_format("png").url
    avatar_data = await download_image(avatar_url)
    png_data = await asyncio.to_thread(
        render_welcome_card,
        avatar_data,
        member.display_name,
        member.guild.name,
        member.guild.member_count or 1,
        config,
        asset_directory,
    )
    return io.BytesIO(png_data)


def guild_asset_directory(database_path: str, guild_id: int) -> Path:
    return Path(database_path).resolve().parent / "welcome_assets" / str(guild_id)


def render_welcome_card(
    avatar_data: bytes,
    display_name: str,
    server_name: str,
    member_count: int,
    config: WelcomeCardConfig | None = None,
    asset_directory: Path | None = None,
) -> bytes:
    config = config or WelcomeCardConfig()
    asset_directory = asset_directory or ASSETS_DIR
    image = _load_background(asset_directory / "background.png", config.background_color)
    margin = 24
    panel_box = (margin, margin, CARD_SIZE[0] - margin, CARD_SIZE[1] - margin)
    softened = image.crop(panel_box).filter(ImageFilter.GaussianBlur(radius=12))
    glass = Image.new("RGBA", softened.size, (*_rgb(config.background_color), 195))
    panel = Image.alpha_composite(softened, glass)
    panel_mask = Image.new("L", panel.size, 0)
    ImageDraw.Draw(panel_mask).rounded_rectangle(
        (0, 0, panel.size[0], panel.size[1]), radius=20, fill=255
    )
    image.paste(panel, (margin, margin), panel_mask)
    draw = ImageDraw.Draw(image)
    draw.rounded_rectangle(panel_box, radius=20, outline=(*_rgb(config.accent_color), 95), width=2)
    font_path = asset_directory / "font.ttf"
    tag_font = _load_font(font_path, 18)
    subtitle_font = _load_font(font_path, 16)

    avatar = Image.open(io.BytesIO(avatar_data)).convert("RGBA")
    avatar = _center_crop(avatar, (AVATAR_SIZE, AVATAR_SIZE))
    mask = Image.new("L", (AVATAR_SIZE, AVATAR_SIZE), 0)
    ImageDraw.Draw(mask).ellipse((0, 0, AVATAR_SIZE - 1, AVATAR_SIZE - 1), fill=255)
    avatar_x, avatar_y = 59, 60
    draw.ellipse(
        (avatar_x - 6, avatar_y - 6, avatar_x + 186, avatar_y + 186),
        outline=config.accent_color,
        width=3,
    )
    image.paste(avatar, (avatar_x, avatar_y), mask)

    text_x = 285
    text_width = 465
    tag = config.render_text(
        config.tag, user=display_name, server=server_name, member_count=member_count
    )
    if tag_font.getlength(tag) > text_width:
        tag = _ellipsize(tag, tag_font, text_width)
    draw.text((text_x, 69), tag, font=tag_font, fill=config.accent_color)

    title = config.render_text(
        config.title, user=display_name, server=server_name, member_count=member_count
    )
    title_font = _fit_font(title, font_path, 42, text_width)
    if title_font.getlength(title) > text_width:
        title = _ellipsize(title, title_font, text_width)
    draw.text((text_x, 112), title, font=title_font, fill=config.text_color)
    draw.line((text_x, 169, 750, 169), fill=(*_rgb(config.muted_color), 100), width=1)

    subtitle = config.render_text(
        config.subtitle, user=display_name, server=server_name, member_count=member_count
    )
    if subtitle_font.getlength(subtitle) > text_width:
        subtitle = _ellipsize(subtitle, subtitle_font, text_width)
    draw.rounded_rectangle(
        (text_x, 192, 750, 232), radius=10, fill=(*_rgb(config.accent_color), 45)
    )
    draw.text((text_x + 13, 202), subtitle, font=subtitle_font, fill=config.text_color)

    output = io.BytesIO()
    image.save(output, format="PNG", optimize=True)
    return output.getvalue()


def _load_background(path: Path, color: str) -> Image.Image:
    try:
        with Image.open(path) as source:
            return _center_crop(source.convert("RGB"), CARD_SIZE).convert("RGBA")
    except (FileNotFoundError, OSError):
        return Image.new("RGBA", CARD_SIZE, color)


def _load_font(path: Path, size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    try:
        return ImageFont.truetype(str(path), size)
    except OSError:
        return ImageFont.load_default(size=size)


def _fit_font(
    text: str, path: Path, max_size: int, max_width: int
) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    try:
        for size in range(max_size, 15, -1):
            font = ImageFont.truetype(str(path), size)
            if font.getlength(text) <= max_width:
                return font
    except OSError:
        pass
    return ImageFont.load_default(size=24)


def _ellipsize(text: str, font, max_width: int) -> str:
    while text and font.getlength(text + "…") > max_width:
        text = text[:-1]
    return text + "…"


def _rgb(value: str) -> tuple[int, int, int]:
    return tuple(int(value[index : index + 2], 16) for index in (1, 3, 5))


def _center_crop(image: Image.Image, size: tuple[int, int]) -> Image.Image:
    target_width, target_height = size
    width, height = image.size
    scale = max(target_width / width, target_height / height)
    resized = image.resize((round(width * scale), round(height * scale)), Image.Resampling.LANCZOS)
    left = (resized.width - target_width) // 2
    top = (resized.height - target_height) // 2
    return resized.crop((left, top, left + target_width, top + target_height))
