"""Jaarverhoudingen uit één afgesloten snapshotboekjaar, zonder analistenoordeel."""

from dataclasses import dataclass
from datetime import date
from decimal import Context, Decimal, InvalidOperation, localcontext
from statistics import median
from typing import Literal, cast

from aimm.analytics.kasbrug import leaserente_in_leasebetalingen
from aimm.analytics.leesbehoefte import Periode, leest
from aimm.analytics.run_contracts import Document, Json, SnapshotGetal, SnapshotInvoer, opzoeking
from aimm.snapshot import legacy_opening

JAARVELDEN = (
    "ebitmarge",
    "capexratio",
    "sbc_ratio",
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
# Operationeel werkkapitaal omvat kortlopende contractverplichtingen (McKinsey, Valuation, H. 9;
# Damodaran, Investment Valuation, H. 10). Of ze in de schulden aan leveranciers zitten, is
# onbeslist: de aftrek is dan het grootste van beide, een ondergrens van de correctie.
CONTRACTREGEL = (
    "voorraden + handelsvorderingen - max(schulden_aan_leveranciers, contractverplichtingen)"
)
OVERLAP = "overlap onbekend, correctie is een ondergrens"
ALLEEN_PER_BOEKJAAR = "contractverplichtingen alleen per boekjaar"
RATIO_ONBRUIKBAAR = (
    "werkkapitaalratio onbruikbaar (jaarpost ontbreekt of omzet niet positief); "
    "stand uit de posten van het kwartaal"
)


@dataclass(frozen=True, slots=True)
class Openingsdatum:
    """De datum waarop kas, schuld en werkkapitaal openen, met de snapshotwaarden daar."""

    datum: date | None
    soort: Literal["kwartaal", "boekjaareinde"]
    posten: dict[str, SnapshotGetal]
    reden: str | None  # bij elke opening op een bekend boekjaareinde

    kwartaal: dict[str, SnapshotGetal]
    jaarposten: dict[str, date]

    def werkkapitaal(self) -> Decimal | None:
        voorraad, vorderingen, leveranciers = (self.posten.get(b) for b in OPENINGSPOSTEN[2:])
        if voorraad is None or vorderingen is None or leveranciers is None:
            return None
        with localcontext(Context(prec=34)):
            return voorraad.waarde + vorderingen.waarde - leveranciers.waarde


def openingsdatum(snapshot: SnapshotInvoer) -> Openingsdatum:
    keuze = snapshot.openingskeuze
    bedragen = [v for v in snapshot.waarden if v.periode is None and v.eenheid == "bedrag"]
    if keuze is None:
        dag, soort, reden, verwijzingen = legacy_opening(
            snapshot.peildatum,
            snapshot.laatste_boekjaareinde,
            snapshot.opening_reden,
            [(v.begrip, v.datum, v.handelsdatum) for v in bedragen],
        )
        moment = snapshot.peildatum if soort == "kwartaal" else dag
        datums = dict.fromkeys(OPENINGSPOSTEN, moment)
    else:
        dag, soort, reden = keuze.end, keuze.kind, keuze.reason
        datums = {k: keuze.posts[k].on_date for k in OPENINGSPOSTEN}
        verwijzingen = {k: f.ttm_on for k, f in keuze.flows.items() if f.ttm_on}
        beleggingen = keuze.posts["kortlopende_beleggingen"]
        if soort == "kwartaal" and beleggingen.on_date and not beleggingen.reason:
            verwijzingen["kortlopende_beleggingen"] = beleggingen.on_date

    def bedrag(begrip: str, datum: date | None) -> SnapshotGetal | None:
        items = [v for v in bedragen if v.begrip == begrip and datum and v.datum == datum]
        return items[0] if len(items) == 1 else None

    posten = {}
    jaarposten = {}
    for begrip, datum in datums.items():
        leest(begrip, "peildatum" if soort == "kwartaal" else "laatste_jaareinde")
        item = bedrag(begrip, datum)
        if item is None and soort == "boekjaareinde":
            item = next(
                (
                    v
                    for v in bedragen
                    if v.begrip == begrip and v.herkomst.get("oorsprong") == "aanname"
                ),
                None,
            )
        if item:
            posten[begrip] = item
            bron = keuze.posts[begrip].source_date if keuze else item.handelsdatum
            jaarpost = keuze.posts[begrip].reason is not None if keuze else bron != dag
            if soort == "kwartaal" and bron and jaarpost:
                jaarposten[begrip] = bron
    kwartaal = {k: v for k, d in verwijzingen.items() if (v := bedrag(k, d))}
    return Openingsdatum(dag, soort, posten, reden, kwartaal, jaarposten)


def _zoek(snapshot: SnapshotInvoer, begrip: str, periode: Periode) -> list[SnapshotGetal]:
    leest(begrip, periode)
    return snapshot.zoek(begrip)


def _jaareinde(snapshot: SnapshotInvoer, begrip: str) -> Decimal | None:
    einde = snapshot.laatste_boekjaareinde
    items = [
        v
        for v in _zoek(snapshot, begrip, "laatste_jaareinde")
        if einde is not None and v.eenheid == "bedrag" and v.periode is None and v.datum == einde
    ]
    return items[0].waarde if len(items) == 1 else None


def contractpost(snapshot: SnapshotInvoer) -> SnapshotGetal | None:
    """De kortlopende contractverplichtingen op het laatste boekjaareinde, als die eenduidig
    zijn."""
    einde = snapshot.laatste_boekjaareinde
    items = [
        v
        for v in _zoek(snapshot, "contractverplichtingen", "laatste_jaareinde")
        if einde is not None and v.eenheid == "bedrag" and v.periode is None and v.datum == einde
    ]
    return items[0] if len(items) == 1 else None


def extra_aftrek(snapshot: SnapshotInvoer) -> Decimal:
    """Het deel van de contractverplichtingen boven de schulden aan leveranciers op het laatste
    boekjaareinde: wat bij onbesliste overlap aantoonbaar afzonderlijk is; anders nul."""
    contract = contractpost(snapshot)
    leveranciers = _jaareinde(snapshot, "schulden_aan_leveranciers")
    if contract is None or leveranciers is None or contract.waarde <= leveranciers:
        return Decimal(0)
    with localcontext(Context(prec=34)):
        return contract.waarde - leveranciers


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


def op_kwartaalopening(start: Openingsdatum, begrip: str) -> SnapshotGetal | None:
    if start.soort != "kwartaal":
        return None
    leest(begrip, "peildatum")
    return start.kwartaal.get(begrip)


def ttm_periode(start: Openingsdatum) -> Document:
    return {"kind": "ttm", "end": str(start.datum)}


def jaarstroom(snapshot: SnapshotInvoer, begrip: str) -> SnapshotGetal | None:
    leest(begrip, "laatste_boekjaar")
    if snapshot.openingskeuze:
        jaar = snapshot.openingskeuze.flows[begrip].annual
        if jaar is None:
            return next(
                (v for v in snapshot.zoek(begrip) if v.herkomst.get("oorsprong") == "aanname"), None
            )
        periode: Document = {
            "kind": jaar.kind,
            "label": jaar.label,
            "start": str(jaar.start),
            "end": str(jaar.end),
        }
        return next(iter(snapshot.zoek(begrip, periode=periode)), None)
    items = [
        v
        for v in snapshot.zoek(begrip)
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
    stromen = {begrip: op_kwartaalopening(start, begrip) for begrip in TTM_STROMEN}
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
    "resultaat_voor_belasting",
    "belastinglast",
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
    if any(k not in jaar for k in _OVERIGE_POSTEN):
        return None
    omzet, cfo, wc, sbc, da, rente_buiten, ebt, belasting = (
        jaar[k].waarde for k in _OVERIGE_POSTEN
    )
    if omzet <= 0:
        return None
    aflossingen, betalingen, leaserente = (
        jaar[k].waarde if k in jaar else None
        for k in ("leaseaflossingen", "leasebetalingen", "leaserente")
    )
    rentedeel = _rentedeel_leasebetalingen(aflossingen, betalingen, leaserente)
    if rentedeel is None:
        return None
    ni = ebt - belasting
    return (cfo - wc - sbc - da - rente_buiten - rentedeel - ni) / omzet


def _overige_nietkas(snapshot: SnapshotInvoer, omzet: Decimal | None, label: str) -> Document:
    item: Document = {
        "boekjaar": label,
        "regel": "mediaan(r) * opening.omzet; r = (operationele_kasstroom - mutatie_werkkapitaal "
        "- aandelengebaseerde_beloning - afschrijvingen_amortisatie - betaalde_rente_buiten_cfo "
        "- leaserente in leasebetalingen - NI) / netto_omzet; "
        "NI = resultaat_voor_belasting - belastinglast",
    }
    jaren: dict[tuple[str, str, str], list[SnapshotGetal]] = {}
    for begrip in (
        *_OVERIGE_POSTEN,
        "leasebetalingen",
        "leaseaflossingen",
        "leaserente",
    ):
        for waarde in _zoek(snapshot, begrip, "alle_boekjaren"):
            periode = waarde.periode
            if periode is None or periode.get("kind") != "boekjaar" or waarde.eenheid != "bedrag":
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
        item.update(waarde=Decimal(0), reden="Geen bruikbaar boekjaar met alle residuposten.")
    elif omzet is None or omzet <= 0:
        item.update(waarde=Decimal(0), reden="Een positieve openingsomzet ontbreekt.")
    else:
        midden = median(ratios.values())
        item.update(waarde=midden * omzet, mediaan=midden, bronjaren=list(ratios))
    return item


def basislijn(  # noqa: PLR0915 — de regels volgen de invoervelden van één basislijn
    snapshot: SnapshotInvoer, opening: Document | None = None
) -> Document:
    """Voor de prompt geldt de snapshotopening; bij oplossen geldt de eigen runopening.

    Een onbruikbaar veld houdt alleen een reden over: geen nul, terugval op een ouder
    boekjaar of weigering. Overige niet-kasposten vallen terug op nul met een reden.
    De grenzen volgen de bestaande jaarvalidatie van de kern.
    """
    einde = snapshot.laatste_boekjaareinde
    label = next(
        (str(j["jaar"]) for j in snapshot.historie if j.get("einde") == str(einde)),
        str(einde.year) if einde else "onbekend",
    )
    begin = next((j.get("begin") for j in snapshot.historie if j.get("einde") == str(einde)), None)

    def jaarpost(begrip: str, *, balans: bool = False) -> SnapshotGetal | None:
        leest(begrip, "laatste_jaareinde" if balans else "laatste_boekjaar")
        item, aantal = opzoeking(
            snapshot,
            begrip,
            filter_=lambda v: (
                einde is not None
                and v.eenheid == "bedrag"
                and (
                    v.datum == einde
                    if balans and v.periode is None
                    else v.periode is not None
                    and v.periode.get("kind") == "boekjaar"
                    and v.periode.get("end") == einde.isoformat()
                    and (begin is None or v.periode.get("start") == begin)
                )
            ),
        )
        return item if aantal == 1 else None

    def vind(begrip: str, *, balans: bool = False) -> Decimal | None:
        post = jaarpost(begrip, balans=balans)
        return post.waarde if post else None

    jaaromzetpost = jaarstroom(snapshot, "netto_omzet")
    omzet = jaaromzetpost.waarde if jaaromzetpost else None
    voorraad, vorderingen, leveranciers = (
        vind(k, balans=True)
        for k in ("voorraden", "handelsvorderingen", "schulden_aan_leveranciers")
    )
    start = openingsdatum(snapshot)
    bij_opening = {begrip: item.waarde for begrip, item in start.posten.items()}
    resultaat: Document = {}
    ttm_omzet = op_kwartaalopening(start, "netto_omzet")
    openingsomzet = ttm_omzet.waarde if ttm_omzet else omzet
    periode = (
        ttm_periode(start) if ttm_omzet else (jaaromzetpost.periode if jaaromzetpost else None)
    )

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

    contract = vind("contractverplichtingen", balans=True)
    extra = extra_aftrek(snapshot)
    with localcontext(Context(prec=34)):
        werkkapitaal = (
            voorraad + vorderingen - leveranciers
            if voorraad is not None and vorderingen is not None and leveranciers is not None
            else None
        )
        if werkkapitaal is not None and extra:
            werkkapitaal -= extra
        regel = WERKKAPITAALREGEL if contract is None else CONTRACTREGEL
        for veld, begrip in (("cash", "liquide_middelen"), ("bruto_schuld", "bruto_schuld_totaal")):
            voeg_toe(f"opening.{veld}", begrip, bij_opening.get(begrip))
        opening_werkkapitaal = start.werkkapitaal()
        if opening_werkkapitaal is not None and extra:
            opening_werkkapitaal -= extra
        stand = CONTRACTREGEL if extra else WERKKAPITAALREGEL
        omzet_bij_opening = openingsomzet if opening is None else _getal(opening.get("omzet"))
        if start.soort == "boekjaareinde":
            voeg_toe("opening.werkkapitaal", stand, opening_werkkapitaal)
        elif (
            werkkapitaal is not None
            and omzet is not None
            and omzet > 0
            and omzet_bij_opening is not None
        ):
            # Kwartaalopening: stand en ratio op hetzelfde balansmoment, zodat de mutatie in
            # jaar 1 alleen de omzetgroei volgt (Damodaran, H. 10; McKinsey, H. 9).
            voeg_toe(
                "opening.werkkapitaal",
                "werkkapitaalratio * opening.omzet",
                werkkapitaal / omzet * omzet_bij_opening,
            )
            cast(Document, resultaat["opening.werkkapitaal"])["voorbehoud"] = "; ".join(
                [f"werkkapitaalratio per boekjaareinde {einde}"]
                + ([ALLEEN_PER_BOEKJAAR] if extra else [])
            )
        else:
            voeg_toe("opening.werkkapitaal", stand, opening_werkkapitaal)
            if opening_werkkapitaal is not None:
                cast(Document, resultaat["opening.werkkapitaal"])["voorbehoud"] = RATIO_ONBRUIKBAAR
        voeg_toe("werkkapitaalratio", f"({regel}) / netto_omzet", werkkapitaal, omzet)
        voorbehoud = OVERLAP if contract is not None else snapshot.contract_melding
        if voorbehoud is not None:
            cast(Document, resultaat["werkkapitaalratio"])["voorbehoud"] = voorbehoud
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
            ttm = op_kwartaalopening(start, teller)
            boven, onder = (
                (ttm, ttm_omzet)
                if ttm and ttm_omzet
                else (jaarstroom(snapshot, teller), jaaromzetpost)
            )
            voeg_toe(
                veld,
                f"{teller} / netto_omzet",
                boven.waarde if boven else None,
                onder.waarde if onder else None,
            )
            ratio = cast(Document, resultaat[veld])
            if ttm and ttm_omzet:
                ratio["periode"] = ttm_periode(start)
            if boven and onder and "waarde" in ratio:
                ratio["bronnen"] = [
                    {"snapshot": post.begrip, "waarde": post.waarde, **post.herkomst}
                    for post in (boven, onder)
                ]
        voeg_toe(
            "belastingtarief",
            "belastinglast / resultaat_voor_belasting",
            vind("belastinglast"),
            vind("resultaat_voor_belasting"),
        )
        # AF-08: jaarstroom en balansstand van hetzelfde boekjaar(einde).
        voeg_toe(
            "schuldrentevoet",
            "rentelasten_totaal / bruto_schuld_totaal",
            vind("rentelasten_totaal"),
            vind("bruto_schuld_totaal", balans=True),
        )
        voeg_toe(
            "cashrentevoet",
            "rentebaten / liquide_middelen",
            vind("rentebaten"),
            vind("liquide_middelen", balans=True),
        )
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
