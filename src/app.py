from __future__ import annotations

from dataclasses import dataclass

from config import Settings
from database.connection import Database
from database.migrator import MigrationRunner
from repositories.bot_status_repository import BotStatusRepository
from repositories.guild_repository import GuildRepository
from repositories.inventory_repository import InventoryRepository
from repositories.profile_repository import ProfileRepository
from repositories.setup_state_repository import SetupStateRepository
from repositories.social_link_repository import SocialLinkRepository
from repositories.user_repository import UserRepository
from services.activity_service import ActivityService
from services.external_clients import GifClient, WeatherClient
from services.gemini_chat_service import GeminiChatService
from services.guild_module_service import GuildModuleService
from services.guild_settings import GuildSettingsService
from services.inventory_service import InventoryService
from services.leaderboard_service import LeaderboardService
from services.profile_service import ProfileService
from services.social_link_service import SocialLinkService
from services.trigger_service import TriggerService
from setup.base import SetupManager
from setup.service import SetupStateService
from setup.ui import ChannelSetupView


@dataclass
class Repositories:
    bot_status: BotStatusRepository
    guilds: GuildRepository
    inventory: InventoryRepository
    profiles: ProfileRepository
    setup_state: SetupStateRepository
    social_links: SocialLinkRepository
    users: UserRepository


@dataclass
class Services:
    gemini_chat: GeminiChatService | None
    activity: ActivityService
    guild_modules: GuildModuleService
    guild_settings: GuildSettingsService
    leaderboard: LeaderboardService
    inventory: InventoryService
    profiles: ProfileService
    setup_state: SetupStateService
    setup_manager: SetupManager
    social_links: SocialLinkService
    triggers: TriggerService
    weather: WeatherClient
    gifs: GifClient


class Application:
    def __init__(self, settings: Settings):
        self.settings = settings
        self.database = Database(settings.database_path)
        self.migrations = MigrationRunner(self.database)
        self.repositories = Repositories(
            bot_status=BotStatusRepository(
                self.database, monthly_limit=settings.gemini_monthly_limit
            ),
            guilds=GuildRepository(self.database),
            inventory=InventoryRepository(self.database),
            profiles=ProfileRepository(self.database),
            setup_state=SetupStateRepository(self.database),
            social_links=SocialLinkRepository(
                self.database,
                base_level_xp=settings.social_link_base_xp,
                reaction_xp=settings.social_link_reaction_xp,
            ),
            users=UserRepository(self.database),
        )

        guild_settings = GuildSettingsService(self.repositories.guilds)
        social_links = SocialLinkService(
            self.repositories.social_links,
            guild_settings,
            base_level_xp=settings.social_link_base_xp,
        )

        setup_manager = SetupManager()
        setup_manager.register_module(
            "Canales Básicos",
            lambda guild_id, user_id: ChannelSetupView(guild_id, user_id, guild_settings),
        )

        self.services = Services(
            gemini_chat=(
                GeminiChatService(
                    api_key=settings.gemini_api_key,
                    model=settings.gemini_model,
                    repository=self.repositories.bot_status,
                    monthly_limit=settings.gemini_monthly_limit,
                    rpm_limit=settings.gemini_rpm_limit,
                    timezone=settings.miki_timezone,
                    sleep_start_hour=settings.miki_sleep_start_hour,
                    wake_hour=settings.miki_wake_hour,
                )
                if settings.gemini_api_key
                else None
            ),
            activity=ActivityService(self.repositories.users, guild_settings),
            guild_modules=GuildModuleService(self.repositories.guilds),
            guild_settings=guild_settings,
            leaderboard=LeaderboardService(self.repositories.users),
            inventory=InventoryService(
                self.repositories.inventory,
                self.repositories.users,
                social_links,
                coffe_event_min_minutes=settings.coffe_event_min_minutes,
                coffe_event_max_minutes=settings.coffe_event_max_minutes,
                coffe_event_duration_seconds=settings.coffe_event_duration_seconds,
                coffe_event_min_wait_hours=settings.coffe_event_min_wait_hours,
                coffe_event_chance_denominator=settings.coffe_event_chance_denominator,
                coffe_gift_xp=100,
            ),
            profiles=ProfileService(self.repositories.users, self.repositories.profiles),
            setup_state=SetupStateService(self.repositories.setup_state),
            setup_manager=setup_manager,
            social_links=social_links,
            triggers=TriggerService(self.repositories.guilds),
            weather=WeatherClient(settings.weather_api_key),
            gifs=GifClient(settings.giphy_api_key),
        )

    async def startup(self) -> None:
        await self.migrations.run()
