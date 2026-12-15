# ruff: noqa: RUF001 — financiële formule met maal- en mintekens
"""Stel de bestaande Markt-vorm samen uit uitsluitend de waarden van één snapshot."""

from datetime import date

from aimm.analytics.api import herlever_beta
from aimm.analytics.basislijn import openingsdatum
from aimm.analytics.contracts import Bronwaarde, Datum, Markt
from aimm.analytics.leesbehoefte import leest
from aimm.analytics.run_contracts import Document, SnapshotGetal, SnapshotInvoer, opzoeking

# De invoer van de eigenvermogenskosten: CAPM met een herleverde sectorbèta.
KOSTENINVOER = (
    "risicovrije_rente",
    "ongeleverde_sectorbeta",
    "erp",
    "wettelijk_belastingtarief",
    "bruto_schuld_totaal",
    "slotkoers",
    "aandelen_uitstaand",
)


def _datum(item: SnapshotGetal) -> date:
    if item.handelsdatum is not None:
        return item.handelsdatum
    if item.datum is not None:
        return item.datum
    assert item.periode is not None  # noqa: S101 — geselecteerd op boekjaareinde
    return date.fromisoformat(str(item.periode["end"]))


def _bron(item: SnapshotGetal) -> str:
    if item.herkomst.get("oorsprong") == "aanname":
        return f"Aanname uit {item.herkomst['bron']} ({item.herkomst['reden']})"
    bronnen = item.herkomst.get("bronnen")
    return "; ".join(
        f"{b.get('bron')}: {b.get('vindplaats')} (datum {b.get('datum') or _datum(item)})"
        for b in (bronnen if isinstance(bronnen, list) else [])
        if isinstance(b, dict)
    )


def _bronwaarde(item: SnapshotGetal) -> Bronwaarde:
    dag = _datum(item)
    return Bronwaarde(
        waarde=item.waarde,
        bron=_bron(item),
        peildatum=Datum(jaar=dag.year, maand=dag.month, dag=dag.day),
    )


class OntbrekendeMarktinvoerError(ValueError):
    """Een ontbrekende marktpost, onderscheiden van ongeldige invoer."""

    def __init__(self, begrip: str, reden: str) -> None:
        super().__init__(reden)
        self.begrip = begrip


def markt_uit_snapshot(snapshot: SnapshotInvoer) -> tuple[Markt, Document]:
    """Weiger alleen ontbrekende invoer; een afwijking wordt een opmerking in de bèta-reden."""
    einde = snapshot.laatste_boekjaareinde
    boekjaar = next(
        (str(j["jaar"]) for j in snapshot.historie if j.get("einde") == str(einde)),
        str(einde.year) if einde is not None else "onbekend",
    )

    def weiger(reden: str) -> ValueError:
        return ValueError(f"Marktinvoer boekjaar {boekjaar}: {reden}")

    opmerkingen: list[str] = []

    def op_jaareinde(v: SnapshotGetal) -> bool:
        return einde is not None and (
            v.datum == einde
            if v.periode is None
            else v.periode.get("kind") == "boekjaar" and v.periode.get("end") == einde.isoformat()
        )

    def vind(begrip: str) -> SnapshotGetal:
        datum = None
        if begrip in ("slotkoers", "aandelen_uitstaand"):
            leest(begrip, "peildatum")
            datum = snapshot.peildatum.isoformat()
        item: SnapshotGetal | None
        if begrip == "bruto_schuld_totaal" and (
            (start := openingsdatum(snapshot)).soort == "kwartaal" or snapshot.openingskeuze
        ):
            # AF-08: de schuld van de kwartaalbalans naast de beurswaarde op de peildatum.
            item = start.posten.get(begrip)
        else:
            if begrip == "bruto_schuld_totaal":
                leest(begrip, "laatste_jaareinde")
            item, _ = opzoeking(
                snapshot,
                begrip,
                datum=datum,
                filter_=op_jaareinde if begrip == "bruto_schuld_totaal" else None,
            )
        if item is None or (item.datum is None and item.periode is None):
            if begrip == "aandelen_uitstaand":
                reden = (
                    snapshot.peildatum_aandelen_reden
                    or f"{begrip} ontbreekt op de peildatum {snapshot.peildatum}"
                )
                raise OntbrekendeMarktinvoerError(begrip, str(weiger(reden)))
            if begrip == "slotkoers":
                raise weiger(f"{begrip} ontbreekt op de peildatum {snapshot.peildatum}")
            raise OntbrekendeMarktinvoerError(
                begrip, str(weiger(f"{begrip} ontbreekt voor het laatste afgesloten boekjaar"))
            )
        return item

    rf, beta, erp, tarief, schuld, koers, aandelen = (vind(begrip) for begrip in KOSTENINVOER)
    if snapshot.zoek("impliciet_indexrendement"):
        index = vind("impliciet_indexrendement")
        indexrendement = _bronwaarde(index)
        indexherkomst = index.herkomst
    else:
        indexreden = "verwacht marktrendement = risicovrije rente + impliciete aandelenrisicopremie"
        indexdag = max(_datum(rf), _datum(erp))
        indexrendement = Bronwaarde(
            waarde=rf.waarde + erp.waarde,
            bron="; ".join((indexreden, _bron(rf), _bron(erp))),
            peildatum=Datum(jaar=indexdag.year, maand=indexdag.month, dag=indexdag.day),
        )
        indexherkomst = {
            "oorsprong": "afgeleid",
            "regel": indexreden,
            "reden": indexreden,
            "bronnen": [
                bron
                for invoerbron in (rf, erp)
                if isinstance(bronnenlijst := invoerbron.herkomst.get("bronnen"), list)
                for bron in bronnenlijst
            ],
        }
    if schuld.herkomst.get("valuta") != koers.herkomst.get("valuta"):
        opmerkingen.append("bruto schuld en beurswaarde hebben verschillende valuta")
    bronnen = schuld.herkomst.get("bronnen")
    if einde is not None and any(
        isinstance(b, dict) and isinstance(b.get("datum"), str) and str(b["datum"]) < str(einde)
        for b in (bronnen if isinstance(bronnen, list) else [])
    ):
        opmerkingen.append(
            "bruto schuld komt uit een bron van vóór het laatste afgesloten boekjaar"
        )
    try:
        waarde = herlever_beta(
            beta.waarde, tarief.waarde, schuld.waarde, koers.waarde, aandelen.waarde
        )
    except ValueError as fout:
        raise weiger(str(fout)) from None
    invoer = (beta, tarief, schuld, koers, aandelen)
    namen = (
        "Ongeleverde sectorbèta",
        "Wettelijk belastingtarief",
        f"Bruto schuld totaal op de balansdatum {_datum(schuld)}",
        "Slotkoers",
        "Uitstaande aandelen",
    )
    reden = (
        "Herleverde bèta = ongeleverde sectorbèta × (1 + (1 − wettelijk belastingtarief) × "
        "bruto schuld totaal / (slotkoers × uitstaande aandelen)) = "
        f"{beta.waarde} × (1 + (1 − {tarief.waarde}) × {schuld.waarde} / "
        f"({koers.waarde} × {aandelen.waarde})) = {waarde}. "
        + "; ".join(
            f"{naam} = {v.waarde}: {_bron(v)}" for naam, v in zip(namen, invoer, strict=True)
        )
        + "".join(f" Let op: {opmerking}." for opmerking in opmerkingen)
    )
    dag = max(_datum(v) for v in invoer)
    markt = Markt(
        rf=_bronwaarde(rf),
        beta=Bronwaarde(
            waarde=waarde, bron=reden, peildatum=Datum(jaar=dag.year, maand=dag.month, dag=dag.day)
        ),
        erp=_bronwaarde(erp),
        indexrendement=indexrendement,
    )
    return markt, {
        "markt.rf": rf.herkomst,
        "markt.erp": erp.herkomst,
        "markt.indexrendement": indexherkomst,
        "markt.beta": {"oorsprong": "afgeleid", "regel": reden, "reden": reden},
    }
