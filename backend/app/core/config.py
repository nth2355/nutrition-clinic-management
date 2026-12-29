from functools import lru_cache
from urllib.parse import urlparse
from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore", hide_input_in_errors=True)
    app_name: str = "NurtureCare"
    app_env: str = "development"
    api_v1_prefix: str = "/api/v1"
    database_url: str = Field(default="postgresql+psycopg://nurturecare_app@127.0.0.1:5432/nurturecare", repr=False)
    cors_origins: str = "http://127.0.0.1:8443,http://localhost:8443"
    public_api_origin: str = "http://127.0.0.1:8100"
    session_hours: int = 8
    session_idle_minutes: int = 30
    login_window_seconds: int = 900
    login_account_limit: int = 10
    login_ip_limit: int = 60

    @property
    def cors_origin_list(self) -> list[str]:
        return [item.strip() for item in self.cors_origins.split(",") if item.strip()]

    @property
    def secure_cookie(self) -> bool:
        return self.app_env != "development"

    @property
    def cookie_name(self) -> str:
        return "__Host-nurturecare_session" if self.secure_cookie else "nurturecare_session"

    @model_validator(mode="after")
    def validate_security(self):
        if self.app_env not in {"development", "production", "test"}:
            raise ValueError("Unsupported application environment")
        origins = [*self.cors_origin_list, self.public_api_origin]
        if not self.cors_origin_list or any(urlparse(o).path not in {"", "/"} or
                urlparse(o).query or urlparse(o).fragment or urlparse(o).username or
                not urlparse(o).hostname or "*" in o for o in origins):
            raise ValueError("Explicit HTTP origins are required")
        for origin in origins:
            parsed = urlparse(origin)
            if self.secure_cookie and parsed.scheme != "https":
                raise ValueError("HTTPS origins are required outside development")
            if not self.secure_cookie and (parsed.scheme not in {"http", "https"} or
                    parsed.hostname not in {"localhost", "127.0.0.1", "::1"}):
                raise ValueError("Development HTTP is restricted to loopback origins")
        if min(self.session_hours, self.session_idle_minutes, self.login_window_seconds,
               self.login_account_limit, self.login_ip_limit) <= 0:
            raise ValueError("Security timeouts and limits must be positive")
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()
