"""Voortgang van de eerste analyse: stappen vastleggen en eindtijden schatten uit gemeten duren."""

import logging
from dataclasses import replace
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from typing import Literal, cast

from aimm.analytics.kasbrug import afwijking
from aimm.analytics.run_contracts import Document, Run
from aimm.application.eerste_analyse_contracts import (
    Duursoort,
    EersteAnalyseOpdracht,
    EersteAnalyseStap,
    Kasbrugreden,
    Overigereden,
    Stapsoort,
    Verwachting,
)
from aimm.application.use_cases import OpenDossier

_logger = logging.getLogger(__name__)
# Het aantal laatste afgeronde stappen per soort waarover de mediaan loopt.
METINGEN = 20
_GRENS = 1.5


class Stappen:
    """Legt elke stap in een eigen korte transactie vast; een fout breekt de analyse niet af."""

    def __init__(self, open_dossier: OpenDossier, opdracht: EersteAnalyseOpdracht) -> None:
        self._open = open_dossier
        self._opdracht = opdracht
        self._huidig: EersteAnalyseStap | None = None

    def _schrijf(self, stap: EersteAnalyseStap) -> None:
        try:
            with self._open() as dossier:
                if dossier.eerste_analyses is not None:
                    dossier.eerste_analyses.bewaar_stap(stap)
        except Exception as error:
            _logger.warning("Analysestap niet vastgelegd: %s", type(error).__name__)

    def begin(self, soort: Stapsoort, poging: int, begin: datetime | None = None) -> None:
        nummer = 1 if self._huidig is None else self._huidig.nummer + 1
        self._huidig = EersteAnalyseStap(
            self._opdracht.id,
            nummer,
            self._opdracht.effect_id,
            soort,
            poging,
            begin or datetime.now(UTC),
        )
        self._schrijf(self._huidig)

    def einde(
        self,
        uitkomst: Literal["klaar", "bijstellen", "mislukt"],
        reden: Kasbrugreden | Overigereden | None = None,
    ) -> datetime:
        nu = datetime.now(UTC)
        if self._huidig is not None and self._huidig.einde is None:
            self._huidig = replace(self._huidig, einde=nu, uitkomst=uitkomst, reden=reden)
            self._schrijf(self._huidig)
        return nu

    def volgende(
        self,
        uitkomst: Literal["klaar", "bijstellen"],
        soort: Stapsoort,
        poging: int,
        reden: Kasbrugreden | Overigereden | None = None,
    ) -> None:
        """Sluit de lopende stap af en begin de volgende op hetzelfde tijdstip."""
        self.begin(soort, poging, self.einde(uitkomst, reden))


def kasbrugreden(run: Run) -> Kasbrugreden | None:
    """De cijfers van de kasbrugtoets die een herstel vraagt, met haar eigen afwijkingsmaat."""
    toets = run.uitvoer.get("kasbrugtoets")
    if not isinstance(toets, dict) or toets.get("status") != "afwijkend":
        return None
    if toets.get("duiding") == "verklaard":
        return None
    echt = Decimal(cast(Decimal, cast(Document, toets["gerealiseerd"])["waarde"]))
    model = Decimal(cast(Decimal, toets["basis_j1"]))
    return Kasbrugreden(
        "kasbrug",
        str(toets["boekjaar"]),
        echt,
        model,
        afwijking(model - echt, echt),
        "hoger" if model > echt else "lager",
    )


def _mediaan(waarden: tuple[timedelta, ...]) -> timedelta:
    rij = sorted(waarden)
    midden = len(rij) // 2
    return rij[midden] if len(rij) % 2 else (rij[midden - 1] + rij[midden]) / 2


def medianen(duren: dict[Duursoort, tuple[timedelta, ...]]) -> dict[Duursoort, timedelta]:
    return {soort: _mediaan(waarden) for soort, waarden in duren.items() if waarden}


def verwachting(
    stappen: tuple[EersteAnalyseStap, ...], mediaan: dict[Duursoort, timedelta], nu: datetime
) -> Verwachting:
    """Begin van de lopende stap plus haar mediaan en, als die nog volgt, de controlemediaan.

    Het snapshot heeft geen eigen meting: daarna volgen aannames en controle. Boven 1,5 maal
    de mediaan van de lopende stap of zonder meting vervallen beide tijden; een verstreken
    tijd vervalt alleen zelf.
    """
    lopend = next((s for s in reversed(stappen) if s.einde is None), None)
    if lopend is None:
        return Verwachting(None, None, "geen_meting")
    volgorde: dict[Stapsoort, list[Duursoort]] = {
        "snapshot": ["aannames", "controle"],
        "aannames": ["aannames", "controle"],
        "bijstellen": ["bijstellen", "controle"],
        "controle": ["controle"],
    }
    soorten = volgorde[lopend.soort]
    if any(s not in mediaan for s in [*soorten, "advies"]):
        return Verwachting(None, None, "geen_meting")
    if lopend.soort != "snapshot" and nu - lopend.begin > mediaan[soorten[0]] * _GRENS:
        return Verwachting(None, None, "langer")
    analyse = lopend.begin + sum((mediaan[s] for s in soorten), timedelta())
    advies = analyse + mediaan["advies"]
    return Verwachting(analyse if analyse > nu else None, advies if advies > nu else None, None)
