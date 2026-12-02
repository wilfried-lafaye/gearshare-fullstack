from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Configuration lue dans l'environnement (et dans `.env` en local)."""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # Pas de valeur par défaut : l'application refuse de démarrer sans URL de base.
    database_url: str
    sql_echo: bool = False
    # Base dédiée aux tests : jamais la base de développement (cf. tests/conftest.py).
    test_database_url: str | None = None


settings = Settings()
