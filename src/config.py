from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

VALID_ENVIRONMENTS = {"development", "staging", "production"}


@dataclass(frozen=True)
class Settings:
    environment: str
    discord_token: str
    database_path: str
    command_prefix: str
    weather_api_key: str | None
    giphy_api_key: str | None
    gemini_api_key: str | None
    gemini_model: str
    gemini_monthly_limit: int
    gemini_rpm_limit: int
    miki_sleep_start_hour: int
    miki_wake_hour: int
    miki_timezone: str
    log_level: str
    social_link_base_xp: int
    social_link_reaction_xp: int
    coffe_event_min_minutes: float
    coffe_event_max_minutes: float
    coffe_event_duration_seconds: float
    coffe_event_min_wait_hours: float
    coffe_event_chance_denominator: int
    dashboard_client_id: str | None
    dashboard_client_secret: str | None
    dashboard_redirect_uri: str | None
    dashboard_host: str
    dashboard_port: int

    @classmethod
    def from_env(cls, *, require_token: bool = False) -> Settings:
        load_dotenv()

        environment = os.getenv("MIKI_ENV", "development").lower()
        if environment not in VALID_ENVIRONMENTS:
            valid = ", ".join(sorted(VALID_ENVIRONMENTS))
            raise ValueError(f"MIKI_ENV must be one of: {valid}")

        token = os.getenv("DISCORD_TOKEN") or os.getenv("TOKEN") or ""
        if require_token and not token:
            raise ValueError("DISCORD_TOKEN is not configured.")

        database_path = os.getenv("DATABASE_PATH", "data/miki.db")
        Path(database_path).parent.mkdir(parents=True, exist_ok=True)

        default_social_link_base_xp = "100"
        social_link_base_xp = int(os.getenv("SOCIAL_LINK_BASE_XP", default_social_link_base_xp))
        social_link_reaction_xp = int(os.getenv("SOCIAL_LINK_REACTION_XP", "1"))
        if social_link_base_xp <= 0 or social_link_reaction_xp <= 0:
            raise ValueError("Social Link XP settings must be positive integers.")

        coffe_event_min_minutes = float(os.getenv("COFFEE_EVENT_MIN_MINUTES", "240"))
        coffe_event_max_minutes = float(os.getenv("COFFEE_EVENT_MAX_MINUTES", "300"))
        if coffe_event_min_minutes <= 0 or coffe_event_max_minutes < coffe_event_min_minutes:
            raise ValueError("Coffe event interval settings are invalid.")
        coffe_event_duration_seconds = float(os.getenv("COFFEE_EVENT_DURATION_SECONDS", "30"))
        if coffe_event_duration_seconds <= 0:
            raise ValueError("Coffe event duration must be positive.")
        coffe_event_min_wait_hours = float(os.getenv("COFFEE_EVENT_MIN_WAIT_HOURS", "1"))
        coffe_event_chance_denominator = int(os.getenv("COFFEE_EVENT_CHANCE_DENOMINATOR", "5"))
        if coffe_event_min_wait_hours <= 0 or coffe_event_chance_denominator <= 0:
            raise ValueError("Coffe event probability settings are invalid.")

        dashboard_client_id = os.getenv("DASHBOARD_CLIENT_ID") or None
        dashboard_client_secret = os.getenv("DASHBOARD_CLIENT_SECRET") or None
        dashboard_redirect_uri = os.getenv("DASHBOARD_REDIRECT_URI") or None
        dashboard_values = (dashboard_client_id, dashboard_client_secret, dashboard_redirect_uri)
        if any(dashboard_values) and not all(dashboard_values):
            raise ValueError(
                "Set DASHBOARD_CLIENT_ID, DASHBOARD_CLIENT_SECRET, and "
                "DASHBOARD_REDIRECT_URI together to enable the dashboard."
            )

        gemini_monthly_limit = int(os.getenv("GEMINI_MONTHLY_LIMIT", "14900"))
        gemini_rpm_limit = int(os.getenv("GEMINI_RPM_LIMIT", "15"))
        sleep_start_hour = int(os.getenv("MIKI_SLEEP_START_HOUR", "6"))
        wake_hour = int(os.getenv("MIKI_WAKE_HOUR", "15"))
        if gemini_monthly_limit <= 0 or gemini_rpm_limit <= 0:
            raise ValueError("Gemini request limits must be positive integers.")
        if not 0 <= sleep_start_hour <= 23 or not 0 <= wake_hour <= 23:
            raise ValueError("Miki sleep and wake hours must be between 0 and 23.")

        return cls(
            environment=environment,
            discord_token=token,
            database_path=database_path,
            command_prefix=os.getenv("COMMAND_PREFIX", "!"),
            weather_api_key=os.getenv("WEATHER_API_KEY"),
            giphy_api_key=os.getenv("GIPHY_API_KEY"),
            gemini_api_key=os.getenv("GEMINI_API_KEY") or None,
            gemini_model=os.getenv("GEMINI_MODEL", "gemini-2.5-flash"),
            gemini_monthly_limit=gemini_monthly_limit,
            gemini_rpm_limit=gemini_rpm_limit,
            miki_sleep_start_hour=sleep_start_hour,
            miki_wake_hour=wake_hour,
            miki_timezone=os.getenv("MIKI_TIMEZONE", "America/Santiago"),
            log_level=os.getenv("LOG_LEVEL", "INFO").upper(),
            social_link_base_xp=social_link_base_xp,
            social_link_reaction_xp=social_link_reaction_xp,
            coffe_event_min_minutes=coffe_event_min_minutes,
            coffe_event_max_minutes=coffe_event_max_minutes,
            coffe_event_duration_seconds=coffe_event_duration_seconds,
            coffe_event_min_wait_hours=coffe_event_min_wait_hours,
            coffe_event_chance_denominator=coffe_event_chance_denominator,
            dashboard_client_id=dashboard_client_id,
            dashboard_client_secret=dashboard_client_secret,
            dashboard_redirect_uri=dashboard_redirect_uri,
            dashboard_host=os.getenv("DASHBOARD_HOST", "127.0.0.1"),
            dashboard_port=int(os.getenv("DASHBOARD_PORT", "8090")),
        )


settings = Settings.from_env()

# Backwards-compatible import for older modules and local scripts.
TOKEN = settings.discord_token
