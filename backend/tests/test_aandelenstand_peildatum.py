"""Aandelenstand op de peildatum: ouderdom volgt het rapportageritme; een splitsing blokkeert."""

from datetime import date
from decimal import Decimal

from aimm.evidence.contracts import CapitalAction
from aimm.normalization.api import blocking_split, shares_max_age

_HALFJAAR = (date(2026, 6, 30), date(2025, 12, 31), date(2025, 6, 30))
_PEILDATUM = date(2026, 12, 7)


def _split(day: date) -> CapitalAction:
    return CapitalAction("split", day, numerator=Decimal(11), denominator=Decimal(10))


def test_halfjaarstand_telt_binnen_cyclus_plus_120_dagen() -> None:
    limit = shares_max_age(_HALFJAAR)
    assert limit == 184 + 120  # grootste afstand: 30 juni 2025 tot 31 december 2025
    assert (_PEILDATUM - _HALFJAAR[0]).days <= limit  # 160 dagen oud: telt
    assert (date(2027, 4, 30) - _HALFJAAR[0]).days == limit  # op de grens: telt nog
    assert (date(2027, 5, 1) - _HALFJAAR[0]).days > limit  # ouder dan cyclus + 120: telt niet
    assert shares_max_age(_HALFJAAR[:1]) == 120


def test_splitsing_na_de_stand_blokkeert_haar() -> None:
    stand, peildatum = date(2025, 12, 31), date(2026, 6, 15)
    assert blocking_split(stand, peildatum, [_split(date(2026, 6, 8))]) is not None
    assert blocking_split(stand, peildatum, [_split(stand), _split(date(2024, 6, 10))]) is None
