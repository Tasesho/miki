# Development Workflow

## Branches

Recommended flow:

1. `feature/*`: isolated changes.
2. `dev`: tested with the development bot and private test server.
3. `staging`: release candidate using staging environment variables.
4. `main`: production.

Keep `main` deployable. Merge forward through `dev -> staging -> main`.

## Environments

Use one codebase and separate `.env` files or host-level secrets.

Development example:

```env
MIKI_ENV=development
DISCORD_TOKEN=development_bot_token
DATABASE_PATH=data/miki-dev.db
```

Staging example:

```env
MIKI_ENV=staging
DISCORD_TOKEN=staging_bot_token
DATABASE_PATH=data/miki-staging.db
```

Production example:

```env
MIKI_ENV=production
DISCORD_TOKEN=production_bot_token
DATABASE_PATH=/app/data/miki.db
```

## Local Development

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m pip install pytest==8.4.0 pytest-asyncio==1.0.0 ruff==0.11.13
cp .env.example .env
python src/bot.py
```

## Checks

Run before opening or merging a PR:

```bash
ruff check .
ruff format --check .
pytest
```

Use `ruff format .` when formatting changes are needed.

## Docker

Production-style local run:

```bash
docker compose up -d --build
docker compose logs -f miki-bot
docker compose down
```

The container stores SQLite data in the `miki-data` volume at `/app/data/miki.db`.

## Deployment

### Automatic production deployment

Pull requests to `main` run Ruff linting, formatting checks, and pytest. A push to
`main` runs those checks, builds the Docker image, publishes it to GHCR, then uses a
self-hosted GitHub Actions runner on the production host to restart the Compose
service. The image is tagged as both `latest` and the commit SHA.

Configure these repository Actions secrets under **Settings → Secrets and variables
→ Actions**:

| Secret | Value |
| --- | --- |
| `DEPLOY_PATH` | Absolute directory on the host containing `docker-compose.yml` and `.env` |

Install and register a GitHub Actions self-hosted runner on the production host, and
make sure its service runs as a user with permission to use Docker. The host must have
Docker Compose and the production `.env` in `DEPLOY_PATH`. Make the
`ghcr.io/tasesho/miki` package public in GitHub Packages so the host can pull it
without storing registry credentials. The compose file in that directory must use
the version committed here. The workflow runs locally on the runner:

```bash
git pull --ff-only origin main
docker compose pull miki-bot
docker compose up -d --no-build miki-bot
```

The database and uploaded dashboard assets remain in the host's `./data` directory.
For local development, `docker compose up -d --build` still builds from the checkout.
Check deployment output in the GitHub Actions run and inspect server logs with
`docker compose logs -f miki-bot`.
