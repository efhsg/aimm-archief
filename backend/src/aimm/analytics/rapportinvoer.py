"""Rapportinvoer uit het snapshot (spec 34): AIMM vult weggelaten velden vóór de invoerhash.

Een gevuld veld noemt onder `snapshotwaarden` de snapshotwaarden waaruit het komt, zodat het
rapport hun Evidence-herkomst toont. Agentwaarden en expliciet lege velden blijven staan; een
onderdeel zonder bronwaarde blijft weg, en de bestaande toetsen geven dan de reden.
"""

from decimal import Decimal
from typing import cast

from aimm.analytics.leesbehoefte import leest
from aimm.analytics.marktinvoer import markt_uit_snapshot
from aimm.analytics.run_contracts import (
    Document,
    Json,
    SnapshotGetal,
    SnapshotInvoer,
    omhulling,
)

# De bronclassificatie die leasebetalingen buiten CFO plaatst: de financieringsregel van het
# kasstroomoverzicht (ESEF) of de aflossing van financieringsleases (SEC).
FINANCIERINGSTAGS = (
    "PaymentsOfLeaseLiabilitiesClassifiedAsFinancingActivities",
    "FinanceLeasePrincipalPayments",
)
# De vindplaats van de SEC-nulpost voor `leasebetalingen` (Evidence, `_SEC_ZEROS`).
_SEC_GEEN_FINANCIELE_LEASES = "geen tag voor financiële leases in de 10-K"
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


def _slotkoers(snapshot: SnapshotInvoer) -> SnapshotGetal | None:
    leest("slotkoers", "peildatum")
    koers = snapshot.zoek("slotkoers", datum=str(snapshot.peildatum))
    return koers[0] if len(koers) == 1 else None


# Bewijs uit de verslaggevingsstandaard, na een getagde leasepost: onder IFRS staat de
# aflossing van leases altijd in de financieringskasstroom (IFRS 16.50(a)); een 10-K zonder
# financiële leases heeft alleen operationele leasebetalingen in CFO (ASC 842-20-45-5).
STANDAARDBEWIJS = (
    ("operationele_kasstroom", "esef", "ifrs-full:", True, "IFRS 16.50(a)"),
    ("leasebetalingen", "sec", _SEC_GEEN_FINANCIELE_LEASES, False, "ASC 842-20-45-5"),
)


def kasbasis(snapshot: SnapshotInvoer) -> Document:
    """Per boekjaar: of leasebetalingen buiten CFO staan, uit bewijs dat uiterlijk op de
    koersdatum van P0 beschikbaar was. Een leasepost met de financieringsclassificatie gaat
    voor; anders beslist de standaard (`STANDAARDBEWIJS`). Zonder tijdig bewijs (zoals bij
    alleen EODHD) blijft het jaar open."""
    koers = _slotkoers(snapshot)
    koersdatum = None if koers is None else str(koers.handelsdatum or koers.datum)

    def tijdig(b: Document) -> bool:
        dag = b.get("beschikbaar")
        return isinstance(dag, str) and koersdatum is not None and dag <= koersdatum

    regels = (
        *(("leasebetalingen", None, tag, True, None) for tag in FINANCIERINGSTAGS),
        *STANDAARDBEWIJS,
    )
    uitkomst: Document = {}
    for begrip, bronnaam, kenmerk, buiten_cfo, standaard in regels:
        for post in _boekjaren(snapshot, begrip):
            label = str(cast(Document, post.periode).get("label"))
            bron = next(
                (
                    b
                    for b in _bronnen(post)
                    if bronnaam in (None, b.get("bron"))
                    and kenmerk in str(b.get("vindplaats"))
                    and tijdig(b)
                ),
                None,
            )
            if bron is not None and label not in uitkomst:
                vindplaats = f"{bron.get('bron')}: {bron.get('vindplaats')}"
                uitkomst[label] = {
                    "leasebetalingen_buiten_cfo": buiten_cfo,
                    "vindplaats": vindplaats
                    if standaard is None
                    else f"{standaard} · {vindplaats}",
                    "snapshotwaarden": [_verwijzing(post)],
                }
    return uitkomst


def valutaverschil(snapshot: SnapshotInvoer) -> str | None:
    """Waarom AIMM de indexrij niet vult als de rekenvaluta afwijkt van de noteringsvaluta."""
    koers = _slotkoers(snapshot)
    if koers is None:
        return None
    rekenvaluta = koers.herkomst.get("valuta")
    # Een omgerekende P0 bewaart de noteringsvaluta in `omrekening.koersvaluta`.
    omrekening = koers.herkomst.get("omrekening")
    noteringsvaluta = omrekening.get("koersvaluta") if isinstance(omrekening, dict) else rekenvaluta
    if noteringsvaluta == rekenvaluta:
        return None
    return (
        f"Indexrij ontbreekt: de rekenvaluta {rekenvaluta} wijkt af van de noteringsvaluta "
        f"{noteringsvaluta}, waarin het impliciete indexrendement geldt."
    )


def indexrij(snapshot: SnapshotInvoer, horizon: Json) -> Document | None:
    """Beleggersvaluta en de rij uit `markt.indexrendement`, met de route van het snapshot;
    None als de marktinvoer ontbreekt of de rekenvaluta afwijkt van de noteringsvaluta."""
    koers = _slotkoers(snapshot)
    valuta = None if koers is None else koers.herkomst.get("valuta")
    if not isinstance(valuta, str) or valutaverschil(snapshot) is not None:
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
        "beleggersvaluta": valuta,
        "rijen": [
            {
                "label": INDEXLABEL,
                "role": "index",
                "currency": valuta,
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


def _omhuld(waarde: Json) -> bool:
    return isinstance(waarde, dict) and omhulling(waarde, set(waarde))


def _uitkeringen(aannames: Document) -> Json:
    """De uitkeringen zonder een eventuele omhulling ({"waarde", "reden"})."""
    uitkeringen = aannames.get("uitkeringen", {})
    return cast(Document, uitkeringen)["waarde"] if _omhuld(uitkeringen) else uitkeringen


def _met_uitkeringen(aannames: Document, inhoud: Document) -> Json:
    """`uitkeringen` met nieuwe inhoud; een omhulling houdt haar reden."""
    uitkeringen = aannames.get("uitkeringen")
    if _omhuld(uitkeringen):
        return {**cast(Document, uitkeringen), "waarde": inhoud}
    return inhoud


def aanvulling(aannames: Document, snapshot: SnapshotInvoer) -> Document:
    """De velden die AIMM aan `aannames` toevoegt: alleen weggelaten velden, nooit een
    agentwaarde of een expliciet leeg veld."""
    extra: Document = {}
    uitkeringen = _uitkeringen(aannames)
    if isinstance(uitkeringen, dict) and "dividend" not in uitkeringen:
        gevuld = dividend(snapshot)
        if gevuld is not None:
            extra["uitkeringen"] = _met_uitkeringen(aannames, {**uitkeringen, "dividend": gevuld})
    if "historische_kasbasis" not in aannames and (basis := kasbasis(snapshot)):
        extra["historische_kasbasis"] = basis
    if "alternatieven" not in aannames:
        rij = indexrij(snapshot, aannames.get("h"))
        if rij is not None:
            extra["alternatieven"] = rij
    return extra


def aangevuld(aannames: Document) -> list[str]:
    """De paden in `aannames` die AIMM uit een snapshot vulde: ze dragen `snapshotwaarden`."""
    uitkeringen = _uitkeringen(aannames)
    velden: list[tuple[str, Json]] = [
        ("historische_kasbasis", aannames.get("historische_kasbasis")),
        ("alternatieven", aannames.get("alternatieven")),
        (
            "uitkeringen.dividend",
            uitkeringen.get("dividend") if isinstance(uitkeringen, dict) else None,
        ),
    ]
    return [pad for pad, waarde in velden if "snapshotwaarden" in str(waarde)]


def zonder_aanvulling(aannames: Document) -> Document:
    """De aannames zonder wat AIMM uit een (ander) snapshot vulde."""
    zonder = dict(aannames)
    for pad in aangevuld(aannames):
        if pad == "uitkeringen.dividend":
            inhoud = cast(Document, _uitkeringen(aannames))
            zonder["uitkeringen"] = _met_uitkeringen(
                aannames, {k: v for k, v in inhoud.items() if k != "dividend"}
            )
        else:
            zonder.pop(pad)
    return zonder
