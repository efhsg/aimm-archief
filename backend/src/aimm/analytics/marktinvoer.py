# ruff: noqa: RUF001 — financiële formule met maal- en mintekens
"""Stel de bestaande Markt-vorm samen uit uitsluitend de waarden van één snapshot."""

from datetime import date

from aimm.analytics.api import herlever_beta
from aimm.analytics.contracts import Bronwaarde, Datum, Markt
from aimm.analytics.run_contracts import Document, SnapshotGetal, SnapshotInvoer


def _datum(item: SnapshotGetal) -> date:
    if item.handelsdatum is not None:
        return item.handelsdatum
    if item.datum is not None:
        return item.datum
    assert item.periode is not None  # noqa: S101 — geselecteerd op boekjaareinde
    return date.fromisoformat(str(item.periode["end"]))


def _bron(item: SnapshotGetal) -> str:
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


def markt_uit_snapshot(snapshot: SnapshotInvoer) -> tuple[Markt, Document]:
    """Weiger ontbrekende of ongeschikte invoer vóór het bewaren van een run."""
    einde = snapshot.laatste_boekjaareinde
    boekjaar = next(
        (str(j["jaar"]) for j in snapshot.historie if j.get("einde") == str(einde)),
        str(einde.year) if einde is not None else "onbekend",
    )

    def weiger(reden: str) -> ValueError:
        return ValueError(f"Marktinvoer boekjaar {boekjaar}: {reden}")

    def vind(begrip: str) -> SnapshotGetal:
        gevonden = [v for v in snapshot.waarden if v.begrip == begrip]
        if begrip == "bruto_schuld_totaal":
            gevonden = [
                v
                for v in gevonden
                if einde is not None
                and (
                    v.datum == einde
                    if v.periode is None
                    else v.periode.get("kind") == "boekjaar"
                    and v.periode.get("end") == einde.isoformat()
                )
            ]
        elif begrip in ("slotkoers", "aandelen_uitstaand"):
            gevonden = [v for v in gevonden if v.datum == snapshot.peildatum]
        if len(gevonden) != 1:
            raise weiger(
                f"{begrip} ontbreekt of is niet eenduidig voor het laatste afgesloten boekjaar"
            )
        item = gevonden[0]
        if item.datum is None and item.periode is None:
            raise weiger(f"{begrip}: datum ontbreekt")
        if begrip == "bruto_schuld_totaal":
            bronnen = item.herkomst.get("bronnen")
            if any(
                isinstance(b, dict)
                and isinstance(b.get("datum"), str)
                and str(b["datum"]) < str(einde)
                for b in (bronnen if isinstance(bronnen, list) else [])
            ):
                raise weiger(f"{begrip}: schuldstand van vóór het laatste afgesloten boekjaar")
        return item

    rf, beta, erp, index, tarief, schuld, koers, aandelen = (
        vind(begrip)
        for begrip in (
            "risicovrije_rente",
            "ongeleverde_sectorbeta",
            "erp",
            "impliciet_indexrendement",
            "wettelijk_belastingtarief",
            "bruto_schuld_totaal",
            "slotkoers",
            "aandelen_uitstaand",
        )
    )
    if schuld.herkomst.get("valuta") != koers.herkomst.get("valuta"):
        raise weiger("bruto_schuld_totaal en slotkoers × aandelen_uitstaand: verschillende valuta")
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
        "Bruto schuld totaal",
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
    )
    dag = max(_datum(v) for v in invoer)
    markt = Markt(
        rf=_bronwaarde(rf),
        beta=Bronwaarde(
            waarde=waarde, bron=reden, peildatum=Datum(jaar=dag.year, maand=dag.month, dag=dag.day)
        ),
        erp=_bronwaarde(erp),
        indexrendement=_bronwaarde(index),
    )
    return markt, {
        "markt.rf": rf.herkomst,
        "markt.erp": erp.herkomst,
        "markt.indexrendement": index.herkomst,
        "markt.beta": {"reden": reden},
    }
