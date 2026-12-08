"""De leesbehoefte van de rekenkern (spec 41): alleen gedeclareerde combinaties."""

import pytest

from aimm.analytics.leesbehoefte import Leesregel, leest
from aimm.application.bootstrap import VERPLICHTING, _verplichting


def test_gedeclareerde_combinatie_slaagt_en_een_andere_periode_weigert() -> None:
    leest("betaalde_rente_buiten_cfo", "laatste_boekjaar")
    for begrip in ("rentelasten_totaal", "rentebaten"):
        leest(begrip, "laatste_boekjaar")
        assert begrip not in VERPLICHTING

    with pytest.raises(ValueError, match="pensioenverplichtingen niet voor laatste_jaareinde"):
        leest("pensioenverplichtingen", "laatste_jaareinde")


def test_leesbehoefte_weigert_onbekend_catalogusbegrip() -> None:
    regel = Leesregel("netto_omzett", "laatste_boekjaar", verplicht=False)

    with pytest.raises(ValueError, match="netto_omzett"):
        _verplichting((regel,))
