"""Configuratie uit omgevingsvariabelen, gevalideerd bij start.

Een fout noemt de variabele en het probleem, nooit de waarde: `DATABASE_URL` bevat
een wachtwoord.
"""

import os
from collections.abc import Mapping
from typing import Literal

from pydantic import BaseModel, ConfigDict, ValidationError, field_validator

_ENV_NAMES = {"database_url": "DATABASE_URL", "log_level": "LOG_LEVEL"}


class Settings(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")

    database_url: str
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR"] = "INFO"

    @field_validator("database_url")
    @classmethod
    def _require_psycopg_url(cls, value: str) -> str:
        if not value.startswith("postgresql+psycopg://"):
            raise ValueError("moet beginnen met postgresql+psycopg://")
        return value


class ConfigurationError(Exception):
    pass


def load_settings(environ: Mapping[str, str] = os.environ) -> Settings:
    raw = {key: environ[name] for key, name in _ENV_NAMES.items() if name in environ}
    try:
        return Settings.model_validate(raw)
    except ValidationError as error:
        problems = "; ".join(
            f"{_ENV_NAMES.get(str(detail['loc'][0]), detail['loc'][0])}: {detail['msg']}"
            for detail in error.errors(include_url=False, include_input=False)
        )
        # `from None`: de ValidationError zelf bevat de ingevoerde waarde.
        raise ConfigurationError(f"Ongeldige configuratie: {problems}") from None
