"""Jaarverhoudingen uit één afgesloten snapshotboekjaar, zonder analistenoordeel."""

from dataclasses import dataclass
from datetime import date, timedelta
from decimal import Context, Decimal, InvalidOperation, localcontext
from statistics import median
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


TTM_STROMEN = (
    "netto_omzet",
    "bedrijfsresultaat_ifrs",
    "afschrijvingen_amortisatie",
    "capex_totaal",
    "aandelengebaseerde_beloning",
)


def op_kwartaalopening(
    snapshot: SnapshotInvoer, start: Openingsdatum, begrip: str
) -> SnapshotGetal | None:
    if start.soort != "kwartaal":
        return None
    leest(begrip, "peildatum")
    items = [
        v
        for v in snapshot.zoek(begrip, datum=snapshot.peildatum.isoformat())
        if v.periode is None and v.eenheid == "bedrag" and v.handelsdatum == start.datum
    ]
    return items[0] if len(items) == 1 else None


def ttm_periode(start: Openingsdatum) -> Document:
    return {"kind": "ttm", "end": str(start.datum)}


def jaaromzet(snapshot: SnapshotInvoer) -> SnapshotGetal | None:
    leest("netto_omzet", "laatste_boekjaar")
    items = [
        v
        for v in snapshot.zoek("netto_omzet")
        if v.eenheid == "bedrag"
        and v.periode is not None
        and v.periode.get("kind") == "boekjaar"
        and v.periode.get("end") == str(snapshot.laatste_boekjaareinde)
    ]
    return items[0] if len(items) == 1 else None


def ttm_kolom(snapshot: SnapshotInvoer) -> Document:
    """De promptkolom met snapshotwaarden en verhoudingen op gelijke periodegrondslag."""
    start = openingsdatum(snapshot)
    if start.soort != "kwartaal":
        return {}
    stromen = {begrip: op_kwartaalopening(snapshot, start, begrip) for begrip in TTM_STROMEN}
    omzet = stromen["netto_omzet"]
    with localcontext(Context(prec=34)):
        return {
            f"twaalf maanden t/m {start.datum}": {
                begrip: {
                    "waarde": item.waarde,
                    "omzetratio": item.waarde / omzet.waarde
                    if omzet and omzet.waarde > 0
                    else None,
                }
                if item is not None
                else {"voorbehoud": snapshot.ttm_redenen.get(begrip, "TTM ontbreekt.")}
                for begrip, item in stromen.items()
            }
        }


_OVERIGE_POSTEN = (
    "netto_omzet",
    "operationele_kasstroom",
    "mutatie_werkkapitaal",
    "aandelengebaseerde_beloning",
    "afschrijvingen_amortisatie",
    "betaalde_rente_buiten_cfo",
    "bedrijfsresultaat_ifrs",
    "rentelasten_totaal",
    "resultaat_voor_belasting",
    "belastinglast",
)
_RENTE_CFO = "ontvangen_rente_in_cfo"
_BELASTINGBEWIJS = "belastinggrondslag_cfo_bevestigd"


def _heeft_documentbewijs(post: SnapshotGetal) -> bool:
    return any(
        isinstance(bron, dict) and bron.get("bron") == "document" and bron.get("vindplaats")
        for bron in cast(list[Json], post.herkomst.get("bronnen") or [])
    )


def _rentedeel_leasebetalingen(
    aflossingen: Decimal | None, betalingen: Decimal | None, leaserente: Decimal | None
) -> Decimal | None:
    if aflossingen is not None and betalingen is not None:
        # Twee kasstroomposten bewijzen het rentedeel, ook als het nul is.
        return betalingen - aflossingen if betalingen >= aflossingen else None
    if aflossingen is not None or betalingen == 0:
        return Decimal(0)
    if betalingen is not None and leaserente is not None and 0 <= leaserente <= betalingen:
        return leaserente
    return None


def _overige_ratio(jaar: dict[str, SnapshotGetal]) -> Decimal | None:
    rente, belastingbewijs = jaar.get(_RENTE_CFO), jaar.get(_BELASTINGBEWIJS)
    if (
        rente is None
        or not _heeft_documentbewijs(rente)
        or belastingbewijs is None
        or belastingbewijs.waarde != 1
        or not _heeft_documentbewijs(belastingbewijs)
    ):
        return None
    if any(k not in jaar for k in _OVERIGE_POSTEN):
        return None
    omzet, cfo, wc, sbc, da, rente_buiten, ebit, rentelasten, jaar_ebt, belasting = (
        jaar[k].waarde for k in _OVERIGE_POSTEN
    )
    if omzet <= 0 or jaar_ebt <= 0 or not 0 <= belasting <= jaar_ebt:
        return None
    aflossingen, betalingen, leaserente = (
        jaar[k].waarde if k in jaar else None
        for k in ("leaseaflossingen", "leasebetalingen", "leaserente")
    )
    rentedeel = _rentedeel_leasebetalingen(aflossingen, betalingen, leaserente)
    if rentedeel is None:
        return None
    ebt = ebit - rentelasten + rente.waarde
    ni = ebt - max(ebt, Decimal(0)) * (belasting / jaar_ebt)
    return (cfo - wc - sbc - da - rente_buiten - rentedeel - ni) / omzet


def _overige_nietkas(snapshot: SnapshotInvoer, omzet: Decimal | None, label: str) -> Document:
    item: Document = {
        "boekjaar": label,
        "regel": "mediaan(r) * opening.omzet; r = (operationele_kasstroom - mutatie_werkkapitaal "
        "- aandelengebaseerde_beloning - afschrijvingen_amortisatie - betaalde_rente_buiten_cfo "
        "- leaserente in leasebetalingen - NI) / netto_omzet; "
        "NI = EBT - max(EBT, 0) * jaarbelastingtarief; "
        "EBT = bedrijfsresultaat_ifrs - rentelasten_totaal + ontvangen_rente_in_cfo",
    }
    jaren: dict[tuple[str, str, str], list[SnapshotGetal]] = {}
    for begrip in (
        *_OVERIGE_POSTEN,
        _RENTE_CFO,
        _BELASTINGBEWIJS,
        "leasebetalingen",
        "leaseaflossingen",
        "leaserente",
    ):
        for waarde in _zoek(snapshot, begrip, "alle_boekjaren"):
            periode = waarde.periode
            eenheid = "aantal" if begrip == _BELASTINGBEWIJS else "bedrag"
            if periode is None or periode.get("kind") != "boekjaar" or waarde.eenheid != eenheid:
                continue
            einde = str(periode.get("end"))
            if snapshot.laatste_boekjaareinde is None or not "0001-01-01" <= einde <= str(
                snapshot.laatste_boekjaareinde
            ):
                continue
            sleutel = (einde, str(periode.get("start")), str(periode.get("label")))
            jaren.setdefault(sleutel, []).append(waarde)
    ratios = {}
    for (_, _, jaar), waarden in sorted(jaren.items()):
        posten = {v.begrip: v for v in waarden}
        if len(posten) == len(waarden) and (ratio := _overige_ratio(posten)) is not None:
            ratios[jaar] = ratio
    if not ratios:
        item["reden"] = (
            "Geen bruikbaar boekjaar met alle posten en snapshotbewijs voor gelijke rente- "
            "en belastinggrondslag in CFO en modelwinst."
        )
    elif omzet is None or omzet <= 0:
        item["reden"] = "Een positieve openingsomzet ontbreekt."
    else:
        midden = median(ratios.values())
        item.update(waarde=midden * omzet, mediaan=midden, bronjaren=list(ratios))
    return item


def basislijn(  # noqa: PLR0915 — de regels volgen de invoervelden van één basislijn
    snapshot: SnapshotInvoer, opening: Document | None = None
) -> Document:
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
    start = openingsdatum(snapshot)
    bij_opening = {begrip: item.waarde for begrip, item in start.posten.items()}
    schuld = (
        bij_opening.get("bruto_schuld_totaal")
        if opening is None
        else _getal(opening.get("bruto_schuld"))
    )
    cash = bij_opening.get("liquide_middelen") if opening is None else _getal(opening.get("cash"))
    resultaat: Document = {}
    ttm_omzet = op_kwartaalopening(snapshot, start, "netto_omzet")
    openingsomzet = ttm_omzet.waarde if ttm_omzet else omzet
    jaar = jaaromzet(snapshot)
    periode = ttm_periode(start) if ttm_omzet else (jaar.periode if jaar else None)

    def voeg_toe(
        veld: str, regel: str, teller: Decimal | None, noemer: Decimal | None = None
    ) -> None:
        item: Document = {"boekjaar": label, "regel": regel}
        if veld.startswith("opening."):
            item["openingsdatum"] = None if start.datum is None else start.datum.isoformat()
        resultaat[veld] = item
        if teller is None or (not veld.startswith("opening.") and noemer is None):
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
        voeg_toe("opening.omzet", "netto_omzet", openingsomzet)
        resultaat["opening.omzet"] = {
            **cast(Document, resultaat["opening.omzet"]),
            "periode": periode,
            **(
                {"voorbehoud": snapshot.ttm_redenen["netto_omzet"]}
                if "netto_omzet" in snapshot.ttm_redenen
                else {}
            ),
        }
        for veld, teller in (
            ("afschrijvingsratio", "afschrijvingen_amortisatie"),
            ("ebitmarge", "bedrijfsresultaat_ifrs"),
            ("capexratio", "capex_totaal"),
            ("sbc_ratio", "aandelengebaseerde_beloning"),
        ):
            ttm = op_kwartaalopening(snapshot, start, teller)
            gebruik_ttm = ttm is not None and ttm_omzet is not None
            voeg_toe(
                veld,
                f"{teller} / netto_omzet",
                ttm.waarde if gebruik_ttm and ttm else vind(teller),
                ttm_omzet.waarde if gebruik_ttm and ttm_omzet else omzet,
            )
            if gebruik_ttm:
                cast(Document, resultaat[veld])["periode"] = ttm_periode(start)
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
        resultaat["overige_nietkas"] = _overige_nietkas(
            snapshot, openingsomzet if opening is None else _getal(opening.get("omzet")), label
        )
    return resultaat
