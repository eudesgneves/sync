"""Configuração do pipeline via pydantic-settings e variáveis de ambiente."""

from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Configurações carregadas de .env."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # Bling API
    bling_base_url: str = "https://api.bling.com.br"
    bling_client_id: str = ""
    bling_client_secret: str = ""
    bling_access_token: str = ""
    bling_refresh_token: str = ""
    # OAuth (authorize + token); use o mesmo que no cadastro do app no Bling
    bling_oauth_base: str = "https://www.bling.com.br"
    bling_redirect_uri: str = "http://localhost:8765/callback"
    bling_tokens_file: str = "data/tokens.json"

    # MySQL
    mysql_host: str = "localhost"
    mysql_port: int = 3306
    mysql_user: str = ""
    mysql_password: str = ""
    mysql_database: str = "bling_sync"

    # Pipeline
    landing_base_path: str = "data/landing"
    log_dir: str = "data/logs"

    def _project_root(self) -> Path:
        """Raiz do projeto (pasta que contém config/)."""
        return Path(__file__).resolve().parents[1]

    @property
    def landing_path(self) -> Path:
        p = Path(self.landing_base_path)
        return (self._project_root() / p) if not p.is_absolute() else p

    @property
    def log_path(self) -> Path:
        p = Path(self.log_dir)
        return (self._project_root() / p) if not p.is_absolute() else p

    def mysql_connect_kwargs(self) -> dict:
        return {
            "host": self.mysql_host,
            "port": self.mysql_port,
            "user": self.mysql_user,
            "password": self.mysql_password,
            "database": self.mysql_database,
            "charset": "utf8mb4",
        }


def get_settings() -> Settings:
    return Settings()
