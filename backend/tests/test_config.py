"""Geheimen: een configuratiefout noemt de variabele, nooit het wachtwoord of de sleutel."""

import pytest

from aimm.application.config import (
    ConfigurationError,
    load_auth_settings,
    load_contact,
    load_settings,
)


def test_invalid_configuration_does_not_reveal_database_password() -> None:
    environ = {"DATABASE_URL": "postgresql://aimm:geheim-wachtwoord@db/aimm", "LOG_LEVEL": "LOUD"}

    with pytest.raises(ConfigurationError) as raised:
        load_settings(environ)

    message = str(raised.value)
    assert "DATABASE_URL" in message
    assert "LOG_LEVEL" in message
    assert "geheim-wachtwoord" not in message
    assert raised.value.__suppress_context__


def test_short_api_key_is_refused_without_revealing_it() -> None:
    environ = {
        "AIMM_API_KEY": "te-kort-geheim",
        "AIMM_WEB_ORIGIN": "http://aimm-dev.localhost:8504",
    }

    with pytest.raises(ConfigurationError) as raised:
        load_auth_settings(environ)

    assert "AIMM_API_KEY" in str(raised.value)
    assert "te-kort-geheim" not in str(raised.value)


def test_local_trust_requires_a_local_http_origin() -> None:
    environ = {"AIMM_API_KEY": "a" * 64, "AIMM_LOCAL_TRUST": "1"}
    for origin in ("https://aimm.example.com", "https://localhost", "http://aimm.example.com"):
        with pytest.raises(ConfigurationError, match=r"AIMM_LOCAL_TRUST.*AIMM_WEB_ORIGIN"):
            load_auth_settings(environ | {"AIMM_WEB_ORIGIN": origin})

    for origin in ("http://aimm-dev.localhost:8504", "http://localhost", "http://127.0.0.1:8504"):
        assert load_auth_settings(environ | {"AIMM_WEB_ORIGIN": origin}).local_trust

    assert not load_auth_settings(
        environ | {"AIMM_LOCAL_TRUST": "", "AIMM_WEB_ORIGIN": "https://aimm.example.com"}
    ).local_trust


def test_private_origin_requires_https() -> None:
    environ = {"AIMM_API_KEY": "a" * 64, "AIMM_WEB_ORIGIN": "http://aimm-dev.localhost:8504"}
    for refused in ("http://aimm.example.com", "https://aimm.example.com:84444"):
        with pytest.raises(ConfigurationError, match="AIMM_PRIVATE_ORIGIN"):
            load_auth_settings(environ | {"AIMM_PRIVATE_ORIGIN": refused})

    origin = "https://aimm.example.com:8444"
    assert load_auth_settings(environ | {"AIMM_PRIVATE_ORIGIN": origin}).private_origin == origin
    assert load_auth_settings(environ | {"AIMM_PRIVATE_ORIGIN": ""}).private_origin is None
    # De browser laat de standaardpoort weg uit de Origin-header.
    default_port = {"AIMM_PRIVATE_ORIGIN": "https://aimm.example.com:443"}
    assert load_auth_settings(environ | default_port).private_origin == "https://aimm.example.com"


def test_contact_with_header_injection_is_refused_without_revealing_it() -> None:
    assert load_contact({"AIMM_CONTACT": "admin@example.org"}) == "admin@example.org"

    with pytest.raises(ConfigurationError) as raised:
        load_contact({"AIMM_CONTACT": "admin@example.org\r\nX: y"})

    assert "AIMM_CONTACT" in str(raised.value)
    assert "example.org" not in str(raised.value)
