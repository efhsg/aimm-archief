"""Jaarverhoudingen uit één afgesloten snapshotboekjaar, zonder analistenoordeel."""

from decimal import Context, Decimal, InvalidOperation, localcontext

from aimm.analytics.kasbrug import leaserente_in_leasebetalingen
from aimm.analytics.run_contracts import Document, Json, SnapshotInvoer

JAARVELDEN = (
    "afschrijvingsratio",
    "werkkapitaalratio",
    "belastingtarief",
    "schuldrentevoet",
    "cashrentevoet",
    "leaseaflossingsratio",
    "overige_nietkas",
)


def _getal(waarde: Json) -> Decimal | None:
    if isinstance(waarde, bool) or not isinstance(waarde, int | Decimal | str):
        return None
    try:
        getal = Decimal(waarde)
    except InvalidOperation:
        return None
    return getal if getal.is_finite() else None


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
            for v in snapshot.zoek(begrip)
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
    schuld = (
        vind("bruto_schuld_totaal", balans=True)
        if opening is None
        else _getal(opening.get("bruto_schuld"))
    )
    cash = vind("liquide_middelen", balans=True) if opening is None else _getal(opening.get("cash"))
    resultaat: Document = {}

    def voeg_toe(
        veld: str, regel: str, teller: Decimal | None, noemer: Decimal | None = None
    ) -> None:
        item: Document = {"boekjaar": label, "regel": regel}
        resultaat[veld] = item
        if teller is None or (
            veld not in ("opening.werkkapitaal", "overige_nietkas") and noemer is None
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
        regel = "voorraden + handelsvorderingen - schulden_aan_leveranciers"
        voeg_toe("opening.werkkapitaal", regel, werkkapitaal)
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
            "bedrijfsresultaat_ifrs",
            "rentelasten_totaal",
            "rentebaten",
        )
        posten = [vind(k) for k in begrippen]
        tarief = resultaat["belastingtarief"]
        overige = None
        if all(v is not None for v in posten) and isinstance(tarief, dict) and "waarde" in tarief:
            cfo, wc, sbc, da, rente, ebit, rentelasten, rentebaten = (
                Decimal(v) for v in posten if v is not None
            )
            ebt = ebit - rentelasten + rentebaten
            ni = ebt - max(ebt, Decimal(0)) * Decimal(str(tarief["waarde"]))
            overige = cfo - wc - sbc - da - rente - rentedeel - ni
        voeg_toe(
            "overige_nietkas",
            "operationele_kasstroom - mutatie_werkkapitaal - aandelengebaseerde_beloning "
            "- afschrijvingen_amortisatie - betaalde_rente_buiten_cfo "
            "- leaserente in leasebetalingen - NI; NI = ebt - max(ebt, 0) * belastingtarief; "
            "ebt = bedrijfsresultaat_ifrs - rentelasten_totaal + rentebaten",
            overige,
        )
    return resultaat
