from zoneinfo import ZoneInfo

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # extra="ignore": в .env могут лежать посторонние переменные (например, POSTGRES_PASSWORD для Docker)
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    # Обязательные настройки
    bot_token: str
    admin_id: int
    database_url: str

    # Необязательные настройки (значения по умолчанию подходят большинству)
    timezone: str = "Europe/Moscow"                 # TIMEZONE
    notify_hour: int = Field(default=9, ge=0, le=23)    # NOTIFY_HOUR
    notify_minute: int = Field(default=0, ge=0, le=59)  # NOTIFY_MINUTE
    max_items_per_user: int = Field(default=50, ge=1)   # MAX_ITEMS_PER_USER (у администратора лимита нет)


config = Settings()  # pyright: ignore[reportCallIssue]

# Единый часовой пояс для всего бота
TZ = ZoneInfo(config.timezone)
