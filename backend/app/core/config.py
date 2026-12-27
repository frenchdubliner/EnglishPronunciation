from functools import lru_cache
from pathlib import Path
from typing import Literal, Self
from urllib.parse import urlsplit

from pydantic import EmailStr, SecretStr, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

# The repository root. In a container there is no such file and the environment is used.
ENV_FILE = Path(__file__).resolve().parents[3] / ".env"


class Settings(BaseSettings):
    """Every difference between deployments is an APP_* variable; see .env.example."""

    model_config = SettingsConfigDict(
        env_prefix="APP_", env_file=ENV_FILE, env_ignore_empty=True, extra="ignore"
    )

    environment: Literal["development", "production"] = "development"
    # Where users open the site. Used in emailed links and to decide on secure cookies.
    public_url: str = "http://localhost:3000"

    database_url: str = "sqlite:///./data/app.db"
    media_dir: Path = Path("./data/media")

    session_cookie: str = "session"
    session_ttl_days: int = 30
    password_reset_ttl_minutes: int = 30
    registration_ttl_hours: int = 24

    # Any SMTP provider works. Without credentials, emails are written to the log instead.
    smtp_host: str = "smtp.gmail.com"
    smtp_port: int = 587
    smtp_username: str | None = None
    smtp_password: SecretStr | None = None
    mail_from: EmailStr | None = None  # defaults to smtp_username

    max_upload_bytes: int = 2_000_000  # ~60 s of 16 kHz mono 16-bit WAV
    keep_recordings: bool = False

    acoustic_model: str = "facebook/wav2vec2-lv-60-espeak-cv-ft"
    torch_device: str = "cpu"
    # Load the model at startup, so the first learner does not wait for it.
    preload_model: bool = False

    @property
    def cookie_secure(self) -> bool:
        return self.public_url.startswith("https://")

    @property
    def mail_enabled(self) -> bool:
        return bool(self.smtp_username and self.smtp_password)

    @model_validator(mode="after")
    def check(self) -> Self:
        self.public_url = self.public_url.rstrip("/")
        url = urlsplit(self.public_url)
        if url.scheme not in ("http", "https") or not url.hostname:
            raise ValueError("APP_PUBLIC_URL must be a full http(s) URL")
        if self.environment == "production":
            if url.scheme != "https" and url.hostname not in ("localhost", "127.0.0.1"):
                raise ValueError(
                    "APP_PUBLIC_URL must use https (browsers block the mic without it)"
                )
            if not self.mail_enabled:
                raise ValueError("APP_SMTP_USERNAME and APP_SMTP_PASSWORD are required")
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()
