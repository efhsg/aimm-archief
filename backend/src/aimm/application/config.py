"""Configuratie uit omgevingsvariabelen, gevalideerd bij start.

Een fout noemt de variabele en het probleem, nooit de waarde: `DATABASE_URL` bevat
een wachtwoord en `AIMM_API_KEY` is de toegangssleutel.
"""

import os
from collections.abc import Mapping
from typing import Literal
from urllib.parse import urlsplit

from pydantic import BaseModel, ConfigDict, Field, SecretStr, ValidationError, field_validator

# Het setupcommando maakt 256 bits als 64 hextekens; korter wordt geweigerd.
API_KEY_MIN_LENGTH = 64


class ConfigurationError(Exception):
    pass


class Settings(BaseModel):
    """Database en logging: nodig voor elk backendproces (API, seed, migratie)."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    database_url: str = Field(repr=False)
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR"] = "INFO"

    @field_validator("database_url")
    @classmethod
    def _require_psycopg_url(cls, value: str) -> str:
        if not value.startswith("postgresql+psycopg://"):
            raise ValueError("moet beginnen met postgresql+psycopg://")
        return value


class AuthSettings(BaseModel):
    """Single-user toegang; alleen de API heeft dit nodig."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    api_key: SecretStr = Field(min_length=API_KEY_MIN_LENGTH)
    web_origin: str
    session_days: int = Field(default=30, ge=1, le=365)

    @field_validator("web_origin")
    @classmethod
    def _require_origin(cls, value: str) -> str:
        parts = urlsplit(value)
        if parts.scheme not in {"http", "https"} or not parts.hostname:
            raise ValueError("moet een origin zijn, zoals http://aimm-dev.localhost:8504")
        if parts.path or parts.query or parts.fragment or parts.username or parts.password:
            raise ValueError("alleen schema, host en poort; geen pad of andere delen")
        return value

    @property
    def secure_cookie(self) -> bool:
        """`Secure` zodra de web-origin HTTPS gebruikt."""
        return self.web_origin.startswith("https://")


_SETTINGS_ENV = {"database_url": "DATABASE_URL", "log_level": "LOG_LEVEL"}
_AUTH_ENV = {
    "api_key": "AIMM_API_KEY",
    "web_origin": "AIMM_WEB_ORIGIN",
    "session_days": "AIMM_SESSION_DAYS",
}


def _load[T: BaseModel](model: type[T], names: Mapping[str, str], environ: Mapping[str, str]) -> T:
    raw = {key: environ[name] for key, name in names.items() if name in environ}
    try:
        return model.model_validate(raw)
    except ValidationError as error:
        problems = "; ".join(
            f"{names.get(str(detail['loc'][0]), detail['loc'][0])}: {detail['msg']}"
            for detail in error.errors(include_url=False, include_input=False)
        )
        # `from None`: de ValidationError zelf bevat de ingevoerde waarde.
        raise ConfigurationError(f"Ongeldige configuratie: {problems}") from None


def load_settings(environ: Mapping[str, str] = os.environ) -> Settings:
    return _load(Settings, _SETTINGS_ENV, environ)


def load_auth_settings(environ: Mapping[str, str] = os.environ) -> AuthSettings:
    return _load(AuthSettings, _AUTH_ENV, environ)
