"""De leesbehoefte van de rekenkern (spec 41): alleen gedeclareerde combinaties."""

import pytest

from aimm.analytics.leesbehoefte import leest


def test_gedeclareerde_combinatie_slaagt_en_een_andere_periode_weigert() -> None:
    leest("betaalde_rente_buiten_cfo", "laatste_boekjaar")

    with pytest.raises(ValueError, match="pensioenverplichtingen niet voor laatste_jaareinde"):
        leest("pensioenverplichtingen", "laatste_jaareinde")
