"""Jaarverhoudingen uit één afgesloten snapshotboekjaar, zonder analistenoordeel."""

from decimal import Context, Decimal, InvalidOperation, localcontext

from aimm.analytics.run_contracts import Document, Json, SnapshotInvoer

JAARVELDEN = (
    "afschrijvingsratio",
    "werkkapitaalratio",
    "belastingtarief",
    "schuldrentevoet",
    "cashrentevoet",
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
        if teller is None or (veld != "opening.werkkapitaal" and noemer is None):
            item["reden"] = "Benodigd begrip ontbreekt of is niet eenduidig in dit boekjaar."
            return
        if noemer is not None and noemer <= 0:
            item["reden"] = "De noemer is niet positief."
            return
        waarde = teller if noemer is None else teller / noemer
        if (
            not waarde.is_finite()
            or (veld == "afschrijvingsratio" and waarde < 0)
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
    return resultaat
