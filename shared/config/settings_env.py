from pydantic_settings import BaseSettings, SettingsConfigDict

from shared.config.settings_folders import ENV_FILE


class Settings(BaseSettings):
    """
    Класс для хранения настроек приложения.
    Содержит настройки для подключения к базе данных, настройки для парсера и другие общие настройки.
    """

    model_config = SettingsConfigDict(env_file=ENV_FILE, env_file_encoding="utf-8")

    POSTGRES_DB: str
    POSTGRES_USER: str
    POSTGRES_PASSWORD: str
    POSTGRES_HOST: str
    POSTGRES_PORT: int

    REDIS_HOST: str
    REDIS_PORT: int
    REDIS_PASSWORD: str

    # JWT токены
    SECRET_KEY: str
    REFRESH_SECRET_KEY: str
    ALGORITHM: str

    DEFAULT_PASSWORD: str

    # SCLadmin
    ADMIN_EMAIL: str
    ADMIN_PASSWORD: str
    ADMIN_URL: str

    def get_async_db_url(self):
        """Асинхронное подключение используется во всем приложении"""
        return (
            f"postgresql+asyncpg://{self.POSTGRES_USER}:{self.POSTGRES_PASSWORD}@"
            f"{self.POSTGRES_HOST}:{self.POSTGRES_PORT}/{self.POSTGRES_DB}"
        )

    def get_sync_db_url(self):
        """Синхронное подключение используется для alembic, для миграций"""
        return (
            f"postgresql://{self.POSTGRES_USER}:{self.POSTGRES_PASSWORD}@"
            f"{self.POSTGRES_HOST}:{self.POSTGRES_PORT}/{self.POSTGRES_DB}"
        )


settings = Settings()  # type: ignore
print("Settings loaded successfully", settings.POSTGRES_HOST)
