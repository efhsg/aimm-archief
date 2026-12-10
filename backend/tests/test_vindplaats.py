"""Vinden op tekst (documentketen 2b): een link opent de passage waarin de bewaarde tekst nu
staat, of geen passage. Risico: een link die stil naar andere tekst wijst."""

from aimm.evidence.api import find_quote

_PASSAGES = ("Extra vooraan", "€ million  2025\nNet sales   1,234", "Toelichting")


def test_een_verschoven_passage_wordt_gevonden_ongeacht_witruimte() -> None:
    assert find_quote("Net sales 1,234", 2, _PASSAGES[1], lambda: _PASSAGES) == 2
    assert find_quote("Net  sales 1,234", 1, _PASSAGES[0], lambda: _PASSAGES) == 2


def test_tekst_die_weg_is_of_dubbel_staat_geeft_geen_vindplaats() -> None:
    assert find_quote("Net sales 1,234", 2, "Anders", lambda: ("Extra", "Anders")) is None
    twice = ("Net sales 1,234", "Net sales 1,234")
    assert find_quote("Net sales 1,234", 3, None, lambda: twice) is None
