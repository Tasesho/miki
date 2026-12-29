# Miki Discord Bot

[![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![CI/CD](https://github.com/Tasesho/miki/actions/workflows/cicd.yml/badge.svg?branch=main)](https://github.com/Tasesho/miki/actions/workflows/cicd.yml)
[![Version 3.1.0](https://img.shields.io/badge/version-3.1.0-7f5fff)](docs/CHANGELOG.md)

## Overview

Miki is a modular Discord bot built with Python, `discord.py`, SQLite, and Docker
Compose. Its features include AI chat, community activity and Social Links, coffee
events, Worlds schedules, and a welcome-card dashboard.

Miki's intended user-facing language is Latin American Spanish (Chile). Documentation
and development are in American English. The AI prompt requests Spanish; it does not
mechanically enforce Chile-specific vocabulary.

## Current Milestone

**3.1.0 – CI/CD compatibility**

The latest entry in [CHANGELOG.md](docs/CHANGELOG.md).

## Images

Coming soon.

<!--
![Miki profile picture](docs/assets/miki-profile.png)
![Miki banner](docs/assets/banner.png)
![Miki bot screenshot](docs/assets/bot-screenshot.png)
-->

## Features

### Miki AI Chat

Mention Miki in Discord to start a conversation with Gemini 2.5 Flash. She replies
in an embed with her current fatigue phase and request usage. Conversation context
keeps the latest four individual messages per user in process memory and is cleared
when Miki restarts. Monthly usage is stored in SQLite. The default request limit is
15 per minute; at 90% of the default monthly budget of 14,900 requests, Miki stops
calling Gemini until the next month. Her default sleep window is 04:00–10:00 in
`America/Santiago`; mentions during that time receive a sleep reply without an API
call.

Miki's prompt allows casual conversation, technology, games, anime, music, studies,
and daily life. It asks her to avoid erotic roleplay, romance, partner simulation,
emotional dependency, extended roleplay, and D&D campaigns. Some common boundary
phrases receive fixed replies. Generated traditional Unicode emoji are filtered.
See [AI behavior](docs/AI_behavior.md) for implementation details and TODOs.

Example prompts:

```text
@Miki hi, how are you?
@Miki recommend an anime
@Miki what did I just ask you?
```

## Welcome Card Dashboard (´▽`)ノ

The dashboard is served by Miki's built-in `aiohttp` web server. It runs in the same
process as the Discord bot and, with Docker Compose, in the same `miki-bot` container;
there is no separate dashboard service. Its HTTP listener uses port `8090`, separate
from the bot's outbound Discord Gateway connection. By default, the host only accepts
connections from the local machine at `http://127.0.0.1:8090`.

To enable the dashboard locally:

1. In the Discord Developer Portal, open the bot's application and add this exact
   OAuth2 redirect URL: `http://localhost:8090/oauth/callback`.
2. Copy the application's OAuth2 Client ID and Client Secret into `.env`:

   ```env
   DASHBOARD_CLIENT_ID=your_application_client_id
   DASHBOARD_CLIENT_SECRET=your_application_client_secret
   DASHBOARD_REDIRECT_URI=http://localhost:8090/oauth/callback
   DASHBOARD_HOST=127.0.0.1
   DASHBOARD_PORT=8090
   DASHBOARD_HOST_PORT=8090
   ```

3. Restart Miki, open `http://localhost:8090`, and sign in with Discord.

The dashboard only lists servers where the signed-in user is an administrator and
Miki is already present. Enable **Server Members Intent** for the bot in the Developer
Portal. Miki also needs **View Channel**, **Send Messages**, and **Attach Files** in the
designated welcome channel.

Card settings are saved per server. Template variables are `{user}`, `{server}`,
`{member_count}`, and `{member_count:04d}`. Backgrounds accept PNG, JPEG, or WebP;
fonts accept TTF or OTF. Upload files from your computer, or import a direct HTTPS
asset URL. Google Fonts CSS and web-page URLs are not font files: download a font
family from Google Fonts, extract the archive, and upload a `.ttf` or `.otf` file.
Asset downloads are limited to 8 MiB and are stored under
`data/welcome_assets/<guild_id>/`. Preview renders without saving card settings;
**Save changes** applies them to future joins, and **Send test card** posts a preview
to the selected channel. (｡•̀ᴗ-)✧

### Public access for other servers

The dashboard can serve administrators of any server where Miki is installed, but it
is currently reachable only from the bot host. To let people access it from the
internet, run Miki on a publicly hosted server and give the dashboard a public HTTPS
hostname, such as `welcome.example.com`. You do not need to host the frontend
separately: Cloudflare Tunnel or an HTTPS reverse proxy can forward that hostname to
Miki's local dashboard listener on port `8090`. Cloudflare Tunnel can publish a
hostname to a local service without exposing that service's port directly.

For a public hostname, register the exact callback URL in the Discord Developer
Portal and update the environment:

```env
DASHBOARD_REDIRECT_URI=https://welcome.example.com/oauth/callback
```

The dashboard must remain reachable at that callback URL over HTTPS. Keep the
application's Discord OAuth checks enabled; the dashboard verifies server
administration and that Miki is in the server. The current implementation stores
login sessions and OAuth state in process memory, so public deployment should use a
single Miki dashboard instance. Running multiple replicas will require shared session
storage first. (ง'̀-'́)ง

## How to Use

### Chat with Miki

Mention Miki in a server channel to start an AI conversation. She ignores ordinary
messages that do not mention her. Enable **Message Content Intent** in the Discord
Developer Portal and give Miki permission to view the channel, send messages, and
embed links. Configure `GEMINI_API_KEY` to enable AI chat.

### Welcome Card Dashboard

The dashboard is part of Miki's bot process. Sign in with Discord as a server
administrator to configure welcome cards in servers where Miki is present. See the
[Welcome Card Dashboard](#welcome-card-dashboard) feature above for setup details.

## Requirements

### Runtime and Development Dependencies

- Python 3.11 or newer.
- Docker and Docker Compose for container deployment.
- A Discord bot application and `DISCORD_TOKEN` to run Miki.
- `GEMINI_API_KEY` to enable AI chat; the rest of the bot can load without it.
- Project dependencies from `pyproject.toml`:
  - `aiohttp==3.14.0`
  - `discord.py==2.5.2`
  - `Pillow==11.2.1`
  - `python-dotenv==1.1.0`
  - `tzdata>=2025.2`
- Development tools from the `dev` extra: `pytest==8.4.0`, `pytest-asyncio==1.0.0`,
  and `ruff==0.11.13`.

Weather, GIF search, and the welcome-card dashboard use optional API or OAuth
configuration. See `.env.example` for variable names. Keep real credentials in the
ignored local `.env` file or GitHub Actions secrets; do not commit them.

### Local Setup and Run

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -e '.[dev]'
cp .env.example .env
python src/bot.py
```

On Windows PowerShell, activate the environment with
`.\.venv\Scripts\Activate.ps1` before installing dependencies and running Miki.
Set a valid `DISCORD_TOKEN` in `.env` before starting the bot.

### Docker

```bash
docker compose up -d --build
docker compose logs -f miki-bot
docker compose down
```

### Quality Checks

GitHub Actions runs the project checks on Python 3.11:

```bash
ruff check .
ruff format --check .
pytest
```
