"""Rapportinvoer uit het snapshot (spec 34): AIMM vult weggelaten velden vóór de invoerhash.

Een gevuld veld noemt onder `snapshotwaarden` de snapshotwaarden waaruit het komt, zodat het
rapport hun Evidence-herkomst toont. Agentwaarden en expliciet lege velden blijven staan; een
onderdeel zonder bronwaarde blijft weg, en de bestaande toetsen geven dan de reden.
"""

from decimal import Decimal
from typing import cast

from aimm.analytics.leesbehoefte import leest
from aimm.analytics.marktinvoer import markt_uit_snapshot
from aimm.analytics.run_contracts import Document, Json, SnapshotGetal, SnapshotInvoer

# De bronclassificatie die leasebetalingen buiten CFO plaatst: de financieringsregel van het
# kasstroomoverzicht (ESEF) of de aflossing van financieringsleases (SEC).
FINANCIERINGSTAGS = (
    "PaymentsOfLeaseLiabilitiesClassifiedAsFinancingActivities",
    "FinanceLeasePrincipalPayments",
)
INDEXLABEL = (
    "Impliciet langetermijnrendement van de index · beperkt vergelijkbaar met de scenario-IRR"
)


def _verwijzing(item: SnapshotGetal) -> Document:
    if item.periode is None:
        return {"snapshot": item.begrip, "datum": str(item.datum)}
    return {"snapshot": item.begrip, "periode": item.periode.get("label")}


def _bronnen(item: SnapshotGetal) -> list[Document]:
    bronnen = item.herkomst.get("bronnen")
    return [b for b in bronnen if isinstance(b, dict)] if isinstance(bronnen, list) else []


def _vindplaatsen(item: SnapshotGetal) -> str:
    return "; ".join(f"{b.get('bron')}: {b.get('vindplaats')}" for b in _bronnen(item))


def _boekjaren(snapshot: SnapshotInvoer, begrip: str) -> list[SnapshotGetal]:
    leest(begrip, "alle_boekjaren")
    return [
        v
        for v in snapshot.zoek(begrip)
        if v.periode is not None and v.periode.get("kind") == "boekjaar"
    ]


def dividend(snapshot: SnapshotInvoer) -> Document | None:
    """Betaald dividend van het laatste boekjaar per aandeel bij P0 (de deler van de
    beurswaarde), gerealiseerd; de kern dateert het op de bewezen beschikbaarheid van
    `betaald_dividend`."""
    einde = snapshot.laatste_boekjaareinde
    betaald = [
        v
        for v in _boekjaren(snapshot, "betaald_dividend")
        if einde is not None and v.periode is not None and v.periode.get("end") == str(einde)
    ]
    leest("aandelen_uitstaand", "peildatum")
    aandelen = [
        v
        for v in snapshot.zoek("aandelen_uitstaand", datum=str(snapshot.peildatum))
        if v.periode is None and v.eenheid == "aantal" and v.waarde > 0
    ]
    if len(betaald) != 1 or len(aandelen) != 1:
        return None
    post, deler = betaald[0], aandelen[0]
    label = str(cast(Document, post.periode).get("label"))
    return {
        "bedrag": post.waarde / deler.waarde,
        "valuta": str(post.herkomst.get("valuta") or ""),
        "periode": label,
        "grondslag": "gerealiseerd",
        "bron": (
            f"betaald_dividend boekjaar {label} ({_vindplaatsen(post)}) / "
            f"aandelen_uitstaand op {deler.datum} ({_vindplaatsen(deler)})"
        ),
        "snapshotwaarden": [_verwijzing(post), _verwijzing(deler)],
    }


def kasbasis(snapshot: SnapshotInvoer) -> Document:
    """Per boekjaar: leasebetalingen buiten CFO als hun bron de financieringsclassificatie
    draagt, met die vindplaats. Zonder classificatie (zoals bij EODHD) blijft het jaar open."""
    uitkomst: Document = {}
    for post in _boekjaren(snapshot, "leasebetalingen"):
        bron = next(
            (
                b
                for b in _bronnen(post)
                if any(tag in str(b.get("vindplaats")) for tag in FINANCIERINGSTAGS)
            ),
            None,
        )
        if bron is not None:
            uitkomst[str(cast(Document, post.periode).get("label"))] = {
                "leasebetalingen_buiten_cfo": True,
                "vindplaats": f"{bron.get('bron')}: {bron.get('vindplaats')}",
                "snapshotwaarden": [_verwijzing(post)],
            }
    return uitkomst


def indexrij(snapshot: SnapshotInvoer, horizon: Json) -> Document | None:
    """Beleggersvaluta en de rij uit `markt.indexrendement`, met de route van het snapshot;
    None als de marktinvoer ontbreekt of de rekenvaluta afwijkt van de noteringsvaluta."""
    leest("slotkoers", "peildatum")
    koers = snapshot.zoek("slotkoers", datum=str(snapshot.peildatum))
    if len(koers) != 1:
        return None
    rekenvaluta = koers[0].herkomst.get("valuta")
    noteringsvaluta = koers[0].herkomst.get("koersvaluta") or rekenvaluta
    if not isinstance(noteringsvaluta, str) or noteringsvaluta != rekenvaluta:
        return None
    try:
        markt, _ = markt_uit_snapshot(snapshot)
    except ValueError:
        return None
    index = markt.indexrendement
    route = snapshot.zoek("impliciet_indexrendement") or [
        *snapshot.zoek("risicovrije_rente"),
        *snapshot.zoek("erp"),
    ]
    vergelijking: Document = {"costs": "before", "tax": "before"}
    if isinstance(horizon, int) and not isinstance(horizon, bool):
        vergelijking["horizon_years"] = horizon
    return {
        "beleggersvaluta": noteringsvaluta,
        "rijen": [
            {
                "label": INDEXLABEL,
                "role": "index",
                "currency": noteringsvaluta,
                "as_of": f"{index.peildatum.jaar:04d}-{index.peildatum.maand:02d}-"
                f"{index.peildatum.dag:02d}",
                "source_refs": index.bron,
                "comparison": vergelijking,
                "return_kind": "cashflow_expected",
                "annual_return": Decimal(index.waarde),
                "snapshotwaarden": [_verwijzing(v) for v in route],
            }
        ],
    }


def aanvulling(aannames: Document, snapshot: SnapshotInvoer) -> Document:
    """De velden die AIMM aan `aannames` toevoegt: alleen weggelaten velden, nooit een
    agentwaarde of een expliciet leeg veld."""
    extra: Document = {}
    uitkeringen = aannames.get("uitkeringen", {})
    # Een omhulde agentwaarde ({"waarde", "reden"}) blijft in haar geheel staan.
    if (
        isinstance(uitkeringen, dict)
        and set(uitkeringen) != {"waarde", "reden"}
        and "dividend" not in uitkeringen
    ):
        gevuld = dividend(snapshot)
        if gevuld is not None:
            extra["uitkeringen"] = {**uitkeringen, "dividend": gevuld}
    if "historische_kasbasis" not in aannames and (basis := kasbasis(snapshot)):
        extra["historische_kasbasis"] = basis
    if "alternatieven" not in aannames:
        rij = indexrij(snapshot, aannames.get("h"))
        if rij is not None:
            extra["alternatieven"] = rij
    return extra


def van_ouder(ouder: Document, aannames: Document) -> Document:
    """Een variant die een door AIMM gevuld veld van haar ouder weglaat, erft dat veld; een
    agentwaarde of een veld van een oudere run erft niet."""
    return {
        veld: waarde
        for veld, waarde in ouder.items()
        if veld in ("uitkeringen", "historische_kasbasis", "alternatieven")
        and veld not in aannames
        and "snapshotwaarden" in str(waarde)
    }
