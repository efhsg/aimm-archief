"""Jaarverhoudingen uit één afgesloten snapshotboekjaar, zonder analistenoordeel."""

from collections.abc import Callable
from dataclasses import dataclass
from datetime import date, timedelta
from decimal import Context, Decimal, InvalidOperation, localcontext
from typing import Literal, cast

from aimm.analytics.kasbrug import leaserente_in_leasebetalingen
from aimm.analytics.leesbehoefte import Periode, leest
from aimm.analytics.run_contracts import Document, Json, SnapshotGetal, SnapshotInvoer

JAARVELDEN = (
    "afschrijvingsratio",
    "werkkapitaalratio",
    "belastingtarief",
    "schuldrentevoet",
    "cashrentevoet",
    "leaseaflossingsratio",
    "overige_nietkas",
)


# Spec 33: de balansposten van de opening en de regel van het werkkapitaal.
OPENINGSPOSTEN = (
    "liquide_middelen",
    "bruto_schuld_totaal",
    "voorraden",
    "handelsvorderingen",
    "schulden_aan_leveranciers",
)
WERKKAPITAALREGEL = "voorraden + handelsvorderingen - schulden_aan_leveranciers"


@dataclass(frozen=True, slots=True)
class Openingsdatum:
    """De datum waarop kas, schuld en werkkapitaal openen, met de snapshotwaarden daar."""

    datum: date | None
    soort: Literal["kwartaal", "boekjaareinde"]
    posten: dict[str, SnapshotGetal]
    reden: str | None  # bij elke opening op een bekend boekjaareinde

    def werkkapitaal(self) -> Decimal | None:
        voorraad, vorderingen, leveranciers = (self.posten.get(b) for b in OPENINGSPOSTEN[2:])
        if voorraad is None or vorderingen is None or leveranciers is None:
            return None
        with localcontext(Context(prec=34)):
            return voorraad.waarde + vorderingen.waarde - leveranciers.waarde


# Zoals Evidence: een kwartaalsleutel tot 31 dagen na het boekjaareinde beschrijft dat einde.
Q4_MARGE = timedelta(days=31)


def openingsdatum(snapshot: SnapshotInvoer) -> Openingsdatum:
    """De kwartaalbalans die Evidence op de peildatum zette (vijf posten met één
    kwartaaldatum in de bron), anders het laatste boekjaareinde met zijn eenduidige posten."""
    einde = snapshot.laatste_boekjaareinde

    def posten(dag: date, *, kwartaal: bool) -> dict[str, SnapshotGetal]:
        gevonden = {}
        for begrip in OPENINGSPOSTEN:
            leest(begrip, "peildatum" if kwartaal else "laatste_jaareinde")
            items = [
                v
                for v in snapshot.zoek(begrip, datum=dag.isoformat())
                if v.periode is None
                and v.eenheid == "bedrag"
                and (not kwartaal or v.handelsdatum is not None)
            ]
            if len(items) == 1:
                gevonden[begrip] = items[0]
        return gevonden

    # Elke opening op een bekend boekjaareinde draagt haar reden (spec 33, resultaat 3).
    reden = None
    if einde is not None and einde < snapshot.peildatum:
        reden = snapshot.opening_reden or "het snapshot heeft geen EODHD-kwartaalbalans"
        kwartaal = posten(snapshot.peildatum, kwartaal=True)
        datums = {v.handelsdatum for v in kwartaal.values()}
        if len(kwartaal) == len(OPENINGSPOSTEN) and len(datums) == 1:
            dag = cast(date, datums.pop())
            if dag > einde + Q4_MARGE:
                return Openingsdatum(dag, "kwartaal", kwartaal, None)
            # Een bestaand snapshot met de Q4-sleutel van een 52/53-weeks boekjaar.
            reden = f"de EODHD-kwartaalsleutel {dag} beschrijft het boekjaareinde {einde}"
    elif einde is not None:
        reden = "de peildatum is het boekjaareinde"
    jaar = {} if einde is None else posten(einde, kwartaal=False)
    return Openingsdatum(einde, "boekjaareinde", jaar, reden)


def _zoek(snapshot: SnapshotInvoer, begrip: str, periode: Periode) -> list[SnapshotGetal]:
    leest(begrip, periode)
    return snapshot.zoek(begrip)


def _getal(waarde: Json) -> Decimal | None:
    if isinstance(waarde, bool) or not isinstance(waarde, int | Decimal | str):
        return None
    try:
        getal = Decimal(waarde)
    except InvalidOperation:
        return None
    return getal if getal.is_finite() else None


def _ebt(vind: Callable[[str], Decimal | None]) -> tuple[Decimal | None, str]:
    rentelasten, rentebaten = vind("rentelasten_totaal"), vind("rentebaten")
    if rentelasten is None or rentebaten is None:
        return vind("resultaat_voor_belasting"), "ebt = resultaat_voor_belasting"
    ebit = vind("bedrijfsresultaat_ifrs")
    waarde = None if ebit is None else ebit - rentelasten + rentebaten
    return waarde, "ebt = bedrijfsresultaat_ifrs - rentelasten_totaal + rentebaten"


def basislijn(snapshot: SnapshotInvoer, opening: Document | None = None) -> Document:
    """Voor de prompt geldt de snapshotopening; bij oplossen geldt de eigen runopening.

    Een onbruikbaar veld houdt alleen een reden over: geen nul, terugval op een ouder
    boekjaar of weigering. De grenzen volgen de bestaande jaarvalidatie van de kern.
    """
    einde = snapshot.laatste_boekjaareinde
    label = next(
        (str(j["jaar"]) for j in snapshot.historie if j.get("einde") == str(einde)),
        str(einde.year) if einde else "onbekend",
    )
    begin = next((j.get("begin") for j in snapshot.historie if j.get("einde") == str(einde)), None)

    def vind(begrip: str, *, balans: bool = False) -> Decimal | None:
        gevonden = [
            v
            for v in _zoek(snapshot, begrip, "laatste_jaareinde" if balans else "laatste_boekjaar")
            if einde is not None
            and v.eenheid == "bedrag"
            and (
                v.datum == einde
                if balans and v.periode is None
                else v.periode is not None
                and v.periode.get("kind") == "boekjaar"
                and v.periode.get("end") == einde.isoformat()
                and (begin is None or v.periode.get("start") == begin)
            )
        ]
        return gevonden[0].waarde if len(gevonden) == 1 else None

    omzet = vind("netto_omzet")
    voorraad, vorderingen, leveranciers = (
        vind(k, balans=True)
        for k in ("voorraden", "handelsvorderingen", "schulden_aan_leveranciers")
    )
    # De opening en de rentevoeten volgen de openingsdatum (spec 33); verhoudingen het boekjaar.
    start = openingsdatum(snapshot)
    bij_opening = {begrip: item.waarde for begrip, item in start.posten.items()}
    schuld = (
        bij_opening.get("bruto_schuld_totaal")
        if opening is None
        else _getal(opening.get("bruto_schuld"))
    )
    cash = bij_opening.get("liquide_middelen") if opening is None else _getal(opening.get("cash"))
    resultaat: Document = {}

    def voeg_toe(
        veld: str, regel: str, teller: Decimal | None, noemer: Decimal | None = None
    ) -> None:
        item: Document = {"boekjaar": label, "regel": regel}
        if veld.startswith("opening."):
            item["openingsdatum"] = None if start.datum is None else start.datum.isoformat()
        resultaat[veld] = item
        if teller is None or (
            not veld.startswith("opening.") and veld != "overige_nietkas" and noemer is None
        ):
            item["reden"] = "Benodigd begrip ontbreekt of is niet eenduidig in dit boekjaar."
            return
        if noemer is not None and noemer <= 0:
            item["reden"] = "De noemer is niet positief."
            return
        waarde = teller if noemer is None else teller / noemer
        if (
            not waarde.is_finite()
            or (veld in ("afschrijvingsratio", "leaseaflossingsratio") and waarde < 0)
            or (veld == "belastingtarief" and not 0 <= waarde <= 1)
        ):
            item["reden"] = "De uitkomst valt buiten het domein van de rekenkern."
            return
        item["waarde"] = waarde

    with localcontext(Context(prec=34)):
        werkkapitaal = (
            voorraad + vorderingen - leveranciers
            if voorraad is not None and vorderingen is not None and leveranciers is not None
            else None
        )
        regel = WERKKAPITAALREGEL
        for veld, begrip in (("cash", "liquide_middelen"), ("bruto_schuld", "bruto_schuld_totaal")):
            voeg_toe(f"opening.{veld}", begrip, bij_opening.get(begrip))
        voeg_toe("opening.werkkapitaal", regel, start.werkkapitaal())
        voeg_toe("werkkapitaalratio", f"({regel}) / netto_omzet", werkkapitaal, omzet)
        voeg_toe(
            "afschrijvingsratio",
            "afschrijvingen_amortisatie / netto_omzet",
            vind("afschrijvingen_amortisatie"),
            omzet,
        )
        voeg_toe(
            "belastingtarief",
            "belastinglast / resultaat_voor_belasting",
            vind("belastinglast"),
            vind("resultaat_voor_belasting"),
        )
        voeg_toe(
            "schuldrentevoet",
            "rentelasten_totaal / opening.bruto_schuld",
            vind("rentelasten_totaal"),
            schuld,
        )
        voeg_toe("cashrentevoet", "rentebaten / opening.cash", vind("rentebaten"), cash)
        betalingen = vind("leasebetalingen")
        aflossingen = vind("leaseaflossingen")
        rentedeel = leaserente_in_leasebetalingen(aflossingen, betalingen, vind("leaserente"))
        voeg_toe(
            "leaseaflossingsratio",
            "leaseaflossingen / netto_omzet"
            if aflossingen is not None
            else "(leasebetalingen - leaserente) / netto_omzet"
            if vind("leaserente") is not None
            else "leasebetalingen / netto_omzet",
            aflossingen
            if aflossingen is not None
            else betalingen - rentedeel
            if betalingen is not None
            else None,
            omzet,
        )
        begrippen = (
            "operationele_kasstroom",
            "mutatie_werkkapitaal",
            "aandelengebaseerde_beloning",
            "afschrijvingen_amortisatie",
            "betaalde_rente_buiten_cfo",
        )
        posten = [vind(k) for k in begrippen]
        ebt, ebt_regel = _ebt(vind)
        tarief = resultaat["belastingtarief"]
        overige = None
        if (
            ebt is not None
            and all(v is not None for v in posten)
            and isinstance(tarief, dict)
            and "waarde" in tarief
        ):
            cfo, wc, sbc, da, rente = (v for v in posten if v is not None)
            ni = ebt - max(ebt, Decimal(0)) * Decimal(str(tarief["waarde"]))
            overige = cfo - wc - sbc - da - rente - rentedeel - ni
        voeg_toe(
            "overige_nietkas",
            "operationele_kasstroom - mutatie_werkkapitaal - aandelengebaseerde_beloning "
            "- afschrijvingen_amortisatie - betaalde_rente_buiten_cfo "
            "- leaserente in leasebetalingen - NI; NI = ebt - max(ebt, 0) * belastingtarief; "
            + ebt_regel,
            overige,
        )
    return resultaat
