"""Configuratie uit omgevingsvariabelen, gevalideerd bij start.

Een fout noemt de variabele en het probleem, nooit de waarde: `DATABASE_URL` bevat
een wachtwoord, `AIMM_API_KEY` is de toegangssleutel, `EODHD_API_KEY` de
leverancierssleutel en `CLAUDE_CODE_OAUTH_TOKEN` de Claude-login.
"""

import os
from collections.abc import Mapping
from pathlib import Path
from typing import Literal
from urllib.parse import urlsplit

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    SecretStr,
    ValidationError,
    ValidationInfo,
    field_validator,
)

from aimm.evidence.contracts import FigureProvider

# Het setupcommando maakt 256 bits als 64 hextekens; korter wordt geweigerd.
API_KEY_MIN_LENGTH = 64


class ConfigurationError(Exception):
    pass


class Settings(BaseModel):
    """Database en logging: nodig voor elk backendproces (API, seed, migratie)."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    database_url: str = Field(repr=False)
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR"] = "INFO"
    # Documentmap van Evidence in de container: het named volume `documents` (compose.yaml);
    # alleen tests geven een andere map.
    documents_dir: Path = Path("/data/documents")
    # Loginmap van de Codex CLI (documentcijfers): het externe volume `aimm-codex` (README);
    # zonder koppeling een lege map, dan mislukt een figure-run met die reden.
    codex_home: Path = Path("/data/codex")

    @field_validator("database_url")
    @classmethod
    def _require_psycopg_url(cls, value: str) -> str:
        if not value.startswith("postgresql+psycopg://"):
            raise ValueError("moet beginnen met postgresql+psycopg://")
        return value


def _origin(value: str) -> str:
    parts = urlsplit(value)
    if parts.scheme not in {"http", "https"} or not parts.hostname:
        raise ValueError("moet een origin zijn, zoals http://aimm-dev.localhost:8504")
    if parts.path or parts.query or parts.fragment or parts.username or parts.password:
        raise ValueError("alleen schema, host en poort; geen pad of andere delen")
    return value


class AuthSettings(BaseModel):
    """Single-user toegang; alleen de API heeft dit nodig."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    api_key: SecretStr = Field(min_length=API_KEY_MIN_LENGTH)
    web_origin: str
    # Tweede, HTTPS-origin voor andere apparaten via een ingang (README: Toegang vanaf een
    # ander apparaat); leeg of afwezig is geen.
    private_origin: str | None = None
    session_days: int = Field(default=30, ge=1, le=365)
    local_trust: bool = False

    @field_validator("web_origin")
    @classmethod
    def _require_origin(cls, value: str) -> str:
        return _origin(value)

    @field_validator("private_origin")
    @classmethod
    def _require_https_origin(cls, value: str | None) -> str | None:
        if not value:
            return None
        parts = urlsplit(_origin(value))
        if parts.scheme != "https":
            raise ValueError("moet een https-origin zijn")
        try:
            port = parts.port
        except ValueError:
            raise ValueError("vereist een geldige poort") from None
        # Zoals de browser de Origin-header schrijft: host in kleine letters, zonder 443.
        host = f"[{parts.hostname}]" if ":" in (parts.hostname or "") else parts.hostname
        return f"https://{host}" + ("" if port in {None, 443} else f":{port}")

    @field_validator("local_trust", mode="before")
    @classmethod
    def _require_local_origin(cls, value: object, info: ValidationInfo) -> bool:
        if value is not True and value != "1":
            return False
        origin = urlsplit(info.data.get("web_origin", ""))
        host = origin.hostname or ""
        if origin.scheme != "http" or (
            host not in {"localhost", "127.0.0.1"} and not host.endswith(".localhost")
        ):
            raise ValueError("vereist een lokale http-origin in AIMM_WEB_ORIGIN")
        try:
            _ = origin.port
        except ValueError:
            raise ValueError("vereist een geldige poort in AIMM_WEB_ORIGIN") from None
        return True

    @property
    def secure_cookie(self) -> bool:
        """`Secure` zodra de web-origin HTTPS gebruikt."""
        return self.web_origin.startswith("https://")


class EodhdSettings(BaseModel):
    """Leverancierssleutel. Het importpad (`aimm import eodhd`) vereist hem; de API laadt hem
    voor zoeken bij het aanmaken en expliciete dossierimports (`load_search_settings`).
    Lezen en analyseren gebruiken hem nooit."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    api_key: SecretStr = Field(min_length=1)
    # Alleen anders voor de verificatie met een nepleverancier (scripts/verify-f2.6.sh).
    base_url: str = "https://eodhd.com/api"

    @field_validator("base_url")
    @classmethod
    def _require_http_url(cls, value: str) -> str:
        parts = urlsplit(value)
        if parts.scheme not in {"http", "https"} or not parts.hostname:
            raise ValueError("moet een http(s)-URL zijn, zoals https://eodhd.com/api")
        if parts.query or parts.fragment or parts.username or parts.password:
            raise ValueError("alleen schema, host, poort en pad")
        return value


class AiSettings(BaseModel):
    """De provider die cijfers uit documenten leest (`AIMM_AI_PROVIDER`, standaard `codex`),
    met het model en de login van Claude. Alleen de API laadt dit; een andere provider laat
    de API niet starten. Een leeg token geldt als geen token. `anthropic_env` noemt de
    variabelen van een API-sleutelroute die in de omgeving van de API staan; de
    Claude-adapter weigert dan elke run (ai-providers)."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    provider: FigureProvider = "codex"
    claude_model: str = Field(default="claude-sonnet-5-5", min_length=1)
    claude_token: SecretStr | None = Field(default=None, repr=False)
    anthropic_env: tuple[str, ...] = ()


# Een API-sleutelroute naar Anthropic; de omgeving van de API mag geen van deze bevatten.
ANTHROPIC_ENV = ("ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN", "ANTHROPIC_BASE_URL")

_SETTINGS_ENV = {"database_url": "DATABASE_URL", "log_level": "LOG_LEVEL"}
_AUTH_ENV = {
    "api_key": "AIMM_API_KEY",
    "web_origin": "AIMM_WEB_ORIGIN",
    "private_origin": "AIMM_PRIVATE_ORIGIN",
    "session_days": "AIMM_SESSION_DAYS",
    "local_trust": "AIMM_LOCAL_TRUST",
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


_EODHD_ENV = {"api_key": "EODHD_API_KEY", "base_url": "EODHD_BASE_URL"}
_AI_ENV = {
    "provider": "AIMM_AI_PROVIDER",
    "claude_model": "AIMM_CLAUDE_MODEL",
    "claude_token": "CLAUDE_CODE_OAUTH_TOKEN",
}


def load_settings(environ: Mapping[str, str] = os.environ) -> Settings:
    return _load(Settings, _SETTINGS_ENV, environ)


def load_auth_settings(environ: Mapping[str, str] = os.environ) -> AuthSettings:
    return _load(AuthSettings, _AUTH_ENV, environ)


def load_eodhd_settings(environ: Mapping[str, str] = os.environ) -> EodhdSettings:
    """Een lege `EODHD_BASE_URL` (zoals docker/eodhd-search.env die doorgeeft) betekent de
    standaard; de sleutel blijft verplicht."""
    names = _EODHD_ENV if environ.get("EODHD_BASE_URL") else {"api_key": "EODHD_API_KEY"}
    return _load(EodhdSettings, names, environ)


def load_ai_settings(environ: Mapping[str, str] = os.environ) -> AiSettings:
    """Provider, model en token; lege waarden gelden als niet gezet."""
    present = {name: value for name, value in environ.items() if value}
    settings = _load(AiSettings, _AI_ENV, present)
    found = tuple(name for name in ANTHROPIC_ENV if name in environ)
    return settings.model_copy(update={"anthropic_env": found})


def load_search_settings(environ: Mapping[str, str] = os.environ) -> EodhdSettings | None:
    """Voor zoeken in de API: zonder (of met lege) sleutel None; dan blijft alleen handmatige
    invoer."""
    if not environ.get("EODHD_API_KEY"):
        return None
    return load_eodhd_settings(environ)


# Contactadres in de User-Agent van de webbron (`AIMM_CONTACT`); alleen de API laadt het.
_CONTACT_REFUSED = set("()[]{}<>,;")


def load_contact(environ: Mapping[str, str] = os.environ) -> str:
    """Het contactadres, of leeg zonder adres. Alleen zichtbare ASCII, precies één `@` en
    geen haakje, komma of puntkomma; de fout noemt de variabele, nooit de waarde."""
    contact = environ.get("AIMM_CONTACT", "")
    if contact and (
        contact.count("@") != 1
        or any(not "!" <= ch <= "~" for ch in contact)
        or _CONTACT_REFUSED.intersection(contact)
    ):
        raise ConfigurationError(
            "Ongeldige configuratie: AIMM_CONTACT: alleen zichtbare ASCII, precies één @ en "
            "geen haakje, komma of puntkomma"
        )
    return contact


# De bronnen van documenten in volgorde (`AIMM_REPORT_SOURCES`); `model` is de zoekvraag met
# de provider van `AIMM_AI_PROVIDER`. Alleen de API laadt het.
REPORT_SOURCES = ("sec", "model")


def load_report_sources(environ: Mapping[str, str] = os.environ) -> tuple[str, ...]:
    """De bronnen in volgorde, standaard `sec,model`; een onbekende of dubbele naam of een
    lege lijst is een ongeldige configuratie."""
    raw = environ.get("AIMM_REPORT_SOURCES", ",".join(REPORT_SOURCES))
    names = tuple(name.strip() for name in raw.split(","))
    if not raw.strip() or len(set(names)) != len(names) or not set(names) <= set(REPORT_SOURCES):
        raise ConfigurationError(
            "Ongeldige configuratie: AIMM_REPORT_SOURCES: een of meer van sec en model, "
            "door komma's gescheiden, elk hooguit één keer"
        )
    return names
