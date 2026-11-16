"""Toegangsgrens: een sessietoken verloopt en geldt alleen bij de sleutel die het uitgaf."""

from aimm.application.auth import issue_session_token, session_token_valid

_KEY = "a" * 64


def test_session_token_expires_and_is_bound_to_the_key() -> None:
    token = issue_session_token(_KEY, now=1_000, lifetime_seconds=60)

    assert session_token_valid(_KEY, token, now=1_059)
    assert not session_token_valid(_KEY, token, now=1_060)
    assert not session_token_valid("b" * 64, token, now=1_000)
    expires, _, signature = token.partition(".")
    assert not session_token_valid(_KEY, f"{int(expires) + 3600}.{signature}", now=1_000)
    assert not session_token_valid(_KEY, "geen-token", now=1_000)
