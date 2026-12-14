# Miki Discord Bot

Miki is a Python Discord bot built with `discord.py`, SQLite, and Docker. The project uses modular Cogs, a shared service layer, repositories for data access, and environment-based configuration for development, staging, and production.

Current milestone: **3.0.0 Miki AI chat**

> [!IMPORTANT]
> The Worlds schedule feature is temporary for the current tournament. After Worlds,
> it will be rebuilt to support schedules and announcements for any sports or esports
> competition. The current commands and data source are specific to League of Legends Worlds.

## Requirements

- Python 3.11+
- Docker and Docker Compose for container deployment
- A Discord bot token
- A Google AI Studio API key for Gemini chat

## Configuration

Copy the example file and fill in your values:

```bash
cp .env.example .env
```

Runtime environment variables:

```env
MIKI_ENV=development
DISCORD_TOKEN=your_discord_bot_token
DATABASE_PATH=data/miki-dev.db
COMMAND_PREFIX=!
LOG_LEVEL=INFO
SOCIAL_LINK_BASE_XP=100
SOCIAL_LINK_REACTION_XP=1
COFFEE_EVENT_DURATION_SECONDS=30
COFFEE_EVENT_MIN_WAIT_HOURS=1
COFFEE_EVENT_CHANCE_DENOMINATOR=5
WEATHER_API_KEY=
GIPHY_API_KEY=
GEMINI_API_KEY=your_google_ai_studio_api_key
GEMINI_MODEL=gemini-2.5-flash
GEMINI_MONTHLY_LIMIT=14900
GEMINI_RPM_LIMIT=15
MIKI_SLEEP_START_HOUR=6
MIKI_WAKE_HOUR=15
MIKI_TIMEZONE=America/Santiago
```

Mention Miki in a server channel to start an AI conversation. She answers with a
Discord embed and keeps a four-message in-memory window per user. Gemini usage is
counted in SQLite; Miki sleeps from 06:00 to 15:00 in the configured timezone and
stops calling the API at 90% monthly fatigue. `GEMINI_API_KEY` is obtained from
Google AI Studio and is required to enable the AI module.

### Miki AI chat (3.0.0)

The AI module is loaded with the other Discord modules. It ignores ordinary
messages and responds only when a user mentions Miki in a server channel. Enable
the **Message Content Intent** in the Discord Developer Portal and grant Miki
permission to view the channel, send messages, and embed links.

Run `/tutorial_ia` in Discord for an ephemeral quick guide to starting a chat,
the request and monthly limits, Miki's short memory, and her sleep schedule. The
command is also listed in `/ayuda`.

Example prompts:

```text
@Miki hi, how are you?
@Miki recommend an anime
@Miki what did I just ask you?
```

Miki uses Gemini 2.5 Flash with a per-user rolling window of four individual
messages. The window is volatile and is cleared on restart. Her system prompt
supports casual conversation, technology, games, anime, music, studies, and daily
life. It disallows erotic roleplay, romance, partner simulation, emotional
dependency, long roleplay, and D&D campaigns. Detected romantic advances and long
roleplay requests receive the predefined responses from `MIKIV2.md`. Generated
responses are filtered to remove traditional Unicode emoji and use kaomojis.

Usage is shared across the bot instance and persisted in SQLite at
`DATABASE_PATH`. The request limit is 15 per rolling minute. Monthly usage resets
when the bot first checks the counter in a new month. Fatigue phases are Fresh
(0–39%), Tired (40–69%), Critical (70–89%), and Coma (90–100%). At 90%, Miki
stops making Gemini requests until the next month. During the configured sleep
window, mentions receive the sleep message without an API request. At the wake
hour, she announces that she is awake in the last AI channel used since startup.

For Discord user ID `426917044223475713`, Miki addresses the user as **Padre** and
uses family-style, explicitly non-romantic context. This personalization is
specific to that ID; other users saying “daughter” do not receive the creator
relationship.

To test the integration, mention Miki with a casual question, follow up with a
question that depends on the previous message, then try a romantic advance and a
long D&D campaign request. Test the sleep behavior during the configured sleep
hours. The fatigue counter and phase appear in each response embed. Functional
and load testing are still required before this development milestone is treated
as stable.

`MIKI_ENV` supports `development`, `staging`, and `production`. The same codebase is used for all environments.

## Local Development

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -e '.[dev]'
python src/bot.py
```

On Windows PowerShell, activate the venv with `.\.venv\Scripts\Activate.ps1`.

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

## Docker

```bash
docker compose up -d --build
docker compose logs -f miki-bot
docker compose down
```

Docker stores runtime data in the local `./data` directory mounted at `/app/data`.
Welcome-card images and fonts are stored there as well.

## Quality Checks

```bash
ruff check .
ruff format --check .
pytest
```

## Architecture

```text
src/
├── app.py                     # Application container and dependency wiring
├── bot.py                     # Discord entrypoint
├── config.py                  # Environment configuration
├── database/                  # SQLite connection and migrations
├── modules/                   # Discord Cogs
├── repositories/              # Data access layer
├── services/                  # Reusable business logic
└── setup/                     # Future interactive setup foundations
```

Further documentation:

- [Architecture](docs/ARCHITECTURE.md)
- [Social Links](docs/SOCIAL_LINKS.md)
- [Development Workflow](docs/WORKFLOW.md)

## Current Commands

Miki currently provides slash commands for profile, weather, GIF search, leaderboard,
configuration, Social Links, information, moderation cleanup, word history, and
utility features. See [Social Links](docs/SOCIAL_LINKS.md) for the relationship rules
and commands.

### Worlds schedule

> [!IMPORTANT]
> This Worlds-only update is temporary. A future version will replace it with a
> configurable competition module for sports and esports beyond Worlds.

`/lol-schedule` shows every Worlds match scheduled for the current day in
`America/Santiago`, in an embed with local and Discord-adjusted start times.
Server administrators can use `/lol-schedule-setup` to choose a text channel and
enable or disable automatic announcements. Miki posts once per day with matches
between 12:00 and 13:59 Santiago time; days without matches are skipped.
The setting is disabled until a channel is selected and announcements are enabled.

Schedule data comes from the public LoL Esports website feed. This is an
undocumented interface, so Riot may change it. The bot reports temporary feed
errors in `/lol-schedule` and retries automatic delivery on the next minute.
An optional `LOL_ESPORTS_API_KEY` environment variable overrides the website's
public feed key if it changes.

Social Link commands:

```text
/social-link view
/social-link view user:@member
/social-link list
/info social-link
/config social-link experiencia:10   # Admin only
```

## Café de Miki

Miki incluye un sistema de cafés y eventos comunitarios llamado **Café de Miki**.
Los cafés se guardan por servidor y usuario, por lo que no se
mezclan entre servidores ni se pierden al reiniciar el bot.

### Café de Miki

El evento utiliza el canal general configurado mediante `/setup start`.

1. Miki espera el cooldown mínimo configurado, una hora por defecto.
2. Después realiza una sola tirada por minuto.
3. Con el valor predeterminado, la probabilidad es `1/5` por minuto.
4. Miki publica un mensaje con la reacción `☕` ya añadida.
5. El primer usuario que reaccione con `☕` gana un Café de Miki.
6. El mensaje se elimina automáticamente al terminar su duración.

La reacción de Miki no cuenta como participación y las reacciones con otros
emojis se ignoran. Un lock por servidor evita que dos usuarios ganen el mismo
evento.

### Inventario y comandos

```text
/coffe inventario
/coffe usar
/coffe regalar usuario:@usuario
```

- `/coffe inventario` muestra los cafés disponibles y la afinidad con Miki.
- `/coffe usar` consume un café y otorga `50 XP` globales.
- `/coffe regalar` entrega un café a otro usuario, otorga `+1` Social Link y
  entrega `100 XP` al usuario que hace el regalo.
- Regalarle un café a Miki aumenta la afinidad con Miki, pero no otorga XP global.
- No se permiten regalos a uno mismo ni a otros bots.

### Configuración desde Discord

Los administradores pueden ejecutar:

```text
/setup coffe
```

El panel permite configurar por servidor:

- Horas de espera mínima antes de volver a intentar un evento.
- Duración del mensaje del evento en segundos.
- Probabilidad `1/N` por minuto después del cooldown.
- XP otorgada por regalar un café a otro usuario.

Los valores iniciales del entorno son:

```env
COFFEE_EVENT_DURATION_SECONDS=30
COFFEE_EVENT_MIN_WAIT_HOURS=1
COFFEE_EVENT_CHANCE_DENOMINATOR=5
```

Para pruebas, el entorno local puede usar una duración menor, como `10` segundos.
