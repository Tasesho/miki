# Miki Bot Changelog

This document records releases of **Miki** and their changes.

## [3.1.0] - CI/CD and Miki AI behavior updates (2026-12-29)

- **CI/CD**: Added GitHub Actions checks, GHCR image publishing, and automatic deployment to the homelab through a self-hosted runner.
- **Miki AI**: Removed the automatic parental form of address for the creator and instructed Miki not to use it as a term of address.

## [3.0.0] - Miki AI chat (2026-12-14)

- **AI conversations:** Added a dynamically loaded Discord module that responds only when a user mentions Miki. Responses are delivered as embeds.
- **Gemini integration:** Connected Google AI Studio's Gemini 2.5 Flash model through asynchronous HTTP requests. `GEMINI_API_KEY` is required to enable the module; the model and limits are configurable through environment variables.
- **Conversation memory:** Added a rolling, in-memory window of four messages per user. Memory is not shared between users and is cleared when the bot restarts.
- **Usage controls:** Added a persisted SQLite monthly request counter, a 15 requests-per-minute rolling limiter, monthly rollover, and a 90% fatigue cutoff that disables Gemini requests until the next month.
- **Mental fatigue embeds:** Added ten-block fatigue bars, usage totals, and Fresh, Tired, Critical, and Coma phases. Responses become shorter as fatigue rises.
- **Sleep cycle:** AI mentions between 04:00 and 10:00 in `MIKI_TIMEZONE` receive Miki's sleep response without an API call. At 10:00, Miki announces that she is awake in the last channel used for an AI conversation during the current process.
- **Personality and boundaries:** Added Miki's system prompt, kaomoji-only output filtering, and predefined responses for detected romantic advances and long roleplay requests.
- **Creator ID privacy:** Miki does not volunteer the creator's Discord ID. When explicitly asked who created or programmed her, she returns the configured ID `426917044223475713`.
- **Database and configuration:** Added SQLite migration `005_ai_chat.sql`, Gemini and sleep settings, `.env.example` entries, and usage documentation.
- **AI tutorial:** Added the `/tutorial_ia` slash command with mention instructions, request limits, fatigue cutoff, short-memory behavior, and sleep hours; also listed it in `/ayuda`.
- **Validation status:** The bot was started and connected to Discord during development. Automated functional and load validation remain part of the pre-release review required by the project workflow.

## [2.5.0] - Welcome Card Dashboard (2026-11-30)

- **Dashboard**: Added a web editor served by the bot process on HTTP port `8090`; Docker runs it in the existing `miki-bot` container (´▽`)ノ
- **Access control**: Added Discord OAuth sign-in and server-admin checks. Users can edit cards only in servers where Miki is installed.
- **Card editor**: Added per-server welcome channels, message templates, colors, background uploads, font uploads, previews, and test sends.
- **Fonts and assets**: Added direct HTTPS asset imports and local uploads. Google Fonts families can be downloaded and uploaded as TTF or OTF files; CSS URLs and WOFF2 files are not accepted.
- **Deployment**: Documented local-only access and public HTTPS hosting through a hostname and reverse proxy or Cloudflare Tunnel. OAuth sessions currently live in process memory, so the dashboard runs as a single instance. (｡•̀ᴗ-)✧

## [2.4.2] - Café de Miki rename (2026-10-15)

- Renamed the event text from "Café Suelto" to "Café de Miki" and the command groups to `/coffe` and `/setup coffe`.
- Removed "Pancito" and "Daigo" from the inventory display; it now shows a single Café de Miki count.
- Kept rewards, timing, stored inventory, and existing environment and server setting keys unchanged.

## [2.4.1] - Worlds Schedule (temporary) (2026-10-15)

> [!IMPORTANT]
> This release is scoped to League of Legends Worlds while the tournament runs.
> It will be redesigned as a configurable schedule and announcement module for
> any sports or esports competition after Worlds.

- **Schedule command:** Added `/lol-schedule` with today's Worlds matches in a Miki-style embed, Santiago start times, and kaomojis.
- **Automatic announcements:** Added one post per server per match day between 12:00 and 13:59 `America/Santiago`; days without matches are skipped.
- **Server setup:** Added admin-only `/lol-schedule-setup` to select the announcement channel and enable or disable automatic posts. Announcements start disabled.
- **Data source:** Reads the LoL Esports website schedule feed, with an optional `LOL_ESPORTS_API_KEY` override. This feed is undocumented and may change.
- **Development and checks:** Added a Python venv setup, schedule and delivery tests, timezone data for Windows, and repository-wide Ruff formatting fixes so CI quality checks pass.

## [2.4.0] - Coffee Update (2026-09-27)
- **Coffee Suelto**: Added automatic community coffee events with a one-hour minimum cooldown and configurable `1/N` probability rolls once per minute.
- **Reactions**: Coffee messages now include Miki's `☕` reaction automatically; only the first user reaction with that emoji can win.
- **Expiration**: Active coffee messages are deleted automatically after their configured duration.
- **Concurrency**: Added per-guild locking so simultaneous reactions cannot produce duplicate winners.
- **Inventory**: Added guild- and user-scoped consumable inventories with SQLite migration `004_inventory_and_coffee.sql`.
- **Commands**: Added `/cafe inventario`, `/cafe usar`, and `/cafe regalar`.
- **Rewards**: Consuming an item grants 50 global XP; gifting another user grants +1 Social Link and 100 global XP to the giver; gifting Miki increases Miki affinity.
- **Configuration**: Added `/setup cafe` for per-guild cooldown, probability, event duration, and gift XP configuration.
- **Persistence**: Added Miki affinity storage and inventory persistence across bot restarts.
- **Bugfix**: Social Link ranks are now derived from current affinity XP, preventing stale persisted ranks from appearing to downgrade after configuration changes.

## [2.3.0] - Social Links Update
- **Social Links**: Added directed, guild-scoped relationships between members.
- **Progression**: Added levels 1–10 with cumulative XP thresholds that double per level.
- **Interactions**: Reactions, replies, direct mentions, and consumable gifts can award XP.
- **Protection**: Added self-relation prevention, bot exclusion, idempotent message rewards,
  and daily per-target and global limits.
- **Commands**: Added `/social-link view`, `/social-link list`, `/info social-link`, and
  admin configuration through `/config social-link`.
- **UX**: Added pink Social Link information embeds and level-up notifications using
  Miki's kaomoji style.
- **Database**: Added dedicated Social Link tables, interaction history, and migrations.
- **Compatibility**: Replaced the incompatible runtime SQLite adapter with an async-facing
  `sqlite3` adapter for the current Python runtime.

## [2.2.0] - Interactive Setup & UX Polish
- **Feature**: Implemented `/setup start` interactive onboarding menu using native Discord UI dropdowns for quick channel configuration.
- **Feature**: Added an automatic welcome message upon joining a new guild, prompting administrators to run the setup command.
- **UX**: The `/ayuda` command now delivers the help menu directly via DM, with a graceful ephemeral fallback if the user's DMs are closed.
- **Fix**: Added missing `fortune_channel_id` and `general_channel_id` keys to the configuration whitelist to ensure database persistence.
- **Fix**: The bot now correctly ignores messages outside the designated general channel, preventing unintended XP accumulation and trigger spam.

## [2.1.0] - Foundations Update
- **Major Refactor**: The whole repository was updated to be a better foundation for future changes (Preparing for Miki V2.0 Phase 1).
- **Commands**: Migrated all prefix commands to native Discord Slash Commands (`/`).
- **Architecture**: Implemented Dependency Injection with Services and Repositories. Business logic is now decoupled from Discord UI.
- **Infrastructure**: Added GitHub Actions CI/CD pipeline for automated testing and linting (Ruff + Pytest).
- **Docker**: Hardened Docker image to run rootless, optimizing caching and security.
- **Configuration**: Replaced `requirements.txt` completely with a modern `pyproject.toml` setup.
- **Security**: Updated `aiohttp` to resolve a known Zip Bomb DoS vulnerability.
- **UX/QoL**: Added specific `/config leaderboard` and `/config fortune` slash commands with military time and channel selection.
- **Enhancement**: Refactored `tasks.loop` in events to support dynamic, per-server configurable execution times.
- **Setup**: Established foundational architecture for a future Interactive Setup UI using Views and Select Menus.

## [2.0.0] - 2026-05-31
- **Major Release**: Miki now treats each Discord server as its own little world (´▽`)ノ
- **Architecture**: Refactored the data model around `guild_id` so profiles, XP, levels, leaderboard, settings, and future social systems can live independently per server.
- **Database**: Added the new guild-scoped tables `users`, `guild_members`, `guild_profiles`, `profile_fields`, `guild_settings`, and `guild_triggers`.
- **Database**: Added composite keys for server-specific data, including `(guild_id, user_id)`, `(guild_id, user_id, field_key)`, and `(guild_id, setting_key)`.
- **Database**: Added indexes for leaderboard lookups, profile fields, and guild triggers so Miki does not trip over herself when the server grows (ง'̀-'́)ง
- **Migration Note**: This release is intended to start with a clean database in production. Old global profile/XP data is not automatically migrated because it did not have `guild_id`.
- **New Command**: `!profile` / `!perfil` now focuses on showing a user's profile inside the current server.
- **New Command**: `!profile edit` shows editable profile fields with friendly examples.
- **New Command**: `!profile set <field> <value>` lets users update one profile field at a time, such as GitHub, Steam, Instagram, Twitter, or Website.
- **Profile System**: Social links are no longer hardcoded as fixed user columns. They now use extensible profile fields, making future networks easier to add.
- **XP System**: XP cooldown and XP per message are now read per server instead of being hardcoded globally.
- **Leaderboard**: `!leaderboard` / `!top` now ranks users only inside the current server.
- **Configuration**: Added `!config` and `!config set <key> <value>` for server admins with `Manage Guild` permission.
- **Configuration**: Added server settings for leaderboard channel, logs channel, welcome channel, XP per message, and XP cooldown.
- **Permissions**: Admin configuration now depends on Discord permissions, not role names. Much cleaner, much less cursed (´・ω・`)
- **UX**: Improved feedback messages for profile and configuration commands so users get examples instead of cryptic technical hints.
- **Fix**: `weather.py` now has a valid extension `setup()` function so the automatic module loader does not complain during startup.
- **Docs**: Updated `!ayuda` to explain the new profile, XP, and configuration behavior.

## [1.6.0] - 2026-04-29
- **Refactor**: `fortune_loop` now uses a synonym list (`general`, `chat`, `lobby`) for smarter channel detection.
- **Fix**: The bot no longer sends fortune messages to incorrect channels if a "general" channel is not found.
- **Fix**: Corrected silent syntax errors in the `events.py` module that could prevent loops from running.
- **Docs**: Updated `README.md` and `!ayuda` command to reflect all current features and commands.
- **Docs**: Added a note in `README.md` about the future migration to Slash Commands.

## [1.5.0] - 2026-04-28
- **New Command**: `!tiempo <city>` - Alternative weather command for better accessibility
- **New Command**: `!clear <numero>` - Admin-only moderation tool to bulk delete messages (max: 100)
- **New Feature**: `fortune_loop` - Random wisdom/fortunes sent to #general every 6 hours
- **Enhancement**: Fixed bot self-response issues - now correctly ignores its own messages
- **Enhancement**: Daily leaderboard now sends only to #general channel at 12 AM
- **Enhancement**: Improved message tracking and user activity detection
- **Moderation**: Added proper permission checks for admin commands
- **Documentation**: Updated README and help command with new features

## [1.4.0] - 2026-04-26
- **New Feature**: Periodic activity triggers - Bot sends engagement alerts every 30 minutes of channel inactivity
- **New Feature**: Daily leaderboard - Automatic Top 10 ranking display at midnight (12 AM) with user levels and XP
- **Enhancement**: Activity tracking system to monitor last message in each channel
- **Enhancement**: Smart trigger logic - Bot won't send alerts if it was the last one to message
- **Enhancement**: Customizable alert messages with bot personality emojis
- **Database**: New method `get_leaderboard()` to fetch ranked user data efficiently

## [1.3.0] - 2026-04-25
- **New Feature**: User profile system with XP levels and rank progression
- **New Command**: `!perfil` - View and configure user profiles with social media links
- **Database**: Fixed database persistence issue - SQLite database now correctly stored in Docker volume
- **Enhancement**: User data now persists across bot restarts
- **Social Links**: Added support for Twitter, GitHub, Instagram, and personal websites in user profiles
- **XP System**: Automatic XP accumulation with level progression (100 XP per level)

## [1.2.0] - 2026-04-22
- Deep update of documentation with detailed Docker installation.
- Improvement in README structure with navigable table of contents.
- Refactoring of development and configuration documentation.

## [1.1.1] - 2025-02-28
- Bugfix: now !gif command works as intended
## [1.1.0] - 2025-02-28
- Added `!clima` command to display current weather of a city using WeatherAPI.
- Added `!gif` command to search and display GIFs using Giphy API, with attractive **embed** results.
## [1.0.0] - 2025-02-28
- First stable version of **BOT_MIKI**.

---

## 📌 GitHub
You can find the code at:
[My GitHub](https://github.com/Tasesho)  
