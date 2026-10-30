import pytest

from aimm.application.config import ConfigurationError, load_settings


def test_invalid_configuration_does_not_reveal_database_password() -> None:
    environ = {"DATABASE_URL": "postgresql://aimm:geheim-wachtwoord@db/aimm", "LOG_LEVEL": "LOUD"}

    with pytest.raises(ConfigurationError) as raised:
        load_settings(environ)

    message = str(raised.value)
    assert "DATABASE_URL" in message
    assert "LOG_LEVEL" in message
    assert "geheim-wachtwoord" not in message
    assert raised.value.__suppress_context__
