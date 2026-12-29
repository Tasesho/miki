# Repository Guidance

## Project Overview

Miki is a modular Discord bot built with Python 3.11+, `discord.py`, SQLite,
Docker Compose, and an optional Gemini AI chat integration. It also includes a
welcome-card dashboard served by the bot process.

## Language

- Documentation and development are in American English.
- The bot itself speaks Latin American Spanish (Chile).
- Keep the `Current milestone` in `README.md` synchronized with the latest
  `docs/CHANGELOG.md` entry for every major, minor, and patch release.
- See [AI behavior](docs/AI_behavior.md) for the implemented chat behavior and
  any items marked TODO.

## Repository Layout

- `src/bot.py`: Discord application entry point.
- `src/app.py`: application wiring for settings, database, services, and repositories.
- `src/modules/`: Discord cogs and event handlers.
- `src/services/`: business logic and integrations.
- `src/repositories/`: SQLite data access.
- `src/database/migrations/sqlite/`: ordered SQLite migrations.
- `src/dashboard/`: welcome-card dashboard server and static frontend.
- `src/setup/`: interactive setup flow components.
- `tests/`: pytest tests.
- `docs/`: project documentation and assets used by documentation.
- `.github/workflows/`: CI and production deployment workflows.

## Setup and Run

Use Python 3.11 or newer. Create a local environment and install the project with
its development tools:

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -e '.[dev]'
cp .env.example .env
```

Set local credentials in `.env`; never commit, print, or copy real secret values
into documentation, issues, or test output. Start the bot with:

```bash
python src/bot.py
```

For a local Docker run, use `docker compose up -d --build`.

## Test and Lint

Run the same checks used by GitHub Actions:

```bash
ruff check .
ruff format --check .
pytest
```

## Coding Conventions

- Keep Discord-specific input and output in cogs; put reusable behavior in services.
- Keep SQL and persistence logic in repositories and migrations.
- Follow the Ruff configuration in `pyproject.toml`: Python 3.11 target, 100-character
  line length, double quotes, and the configured lint rules.
- Keep external API calls asynchronous and cover behavior with isolated tests where
  practical.
- Do not require production credentials for unit tests; mock external services.

## Documentation Rules

- Write documentation in American English and describe only behavior verified in
  code or existing project documentation.
- Mark unverified behavior as TODO instead of presenting it as implemented.
- Keep setup commands and dependency versions aligned with `pyproject.toml` and the
  actual CI workflows.
- Update links when documentation files move.
- Keep the README milestone version and title aligned with the newest
  `docs/CHANGELOG.md` entry.
