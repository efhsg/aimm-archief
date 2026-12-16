"""Spec 34: AIMM vult de rapportinvoer uit het snapshot, vóór de invoerhash."""

from dataclasses import replace
from datetime import date
from decimal import Decimal
from hashlib import sha256
from typing import cast
from unittest.mock import MagicMock
from uuid import uuid4

import pytest
from test_marktinvoer import EINDE, PROFIEL, P, aannames
from test_marktinvoer import snapshot as markt_snapshot

from aimm.analytics.kasbrug import gerealiseerd
from aimm.analytics.rapportinvoer import INDEXLABEL, aanvulling
from aimm.analytics.run_contracts import Document, RunMade, SnapshotGetal, SnapshotInvoer
from aimm.analytics.run_output import alle_normen, bereken_run
from aimm.analytics.runs import Runs, RunStore, json_tekst, los_op
from aimm.application import use_cases
from aimm.application.analysis_read import voorbehouden
from aimm.evidence.contracts import ReportingPeriod, SnapshotSource, SnapshotValue

D = Decimal
JAAR = ReportingPeriod("boekjaar", "2025", date(2024, 12, 30), EINDE)
ESEF_LEASE = "R1 ifrs-full:PaymentsOfLeaseLiabilitiesClassifiedAsFinancingActivities 2025"
EODHD_LEASE = "Financials.Cash_Flow.yearly.2025-12-28.leasePayments"
ESEF_CFO = "R1 ifrs-full:CashFlowsFromUsedInOperatingActivities 2025"
SEC_NUL = "10-K 0000-26 · geen tag voor financiële leases in de 10-K"


def waarde(  # noqa: PLR0913 — begrip, bedrag en vindplaats van één proefwaarde
    begrip: str,
    bedrag: str,
    *,
    periode: ReportingPeriod | None = JAAR,
    datum: date | None = None,
    bron: str = "esef",
    pad: str = "",
    buiten: bool | None = None,
    beschikbaar: date | None = date(2026, 3, 1),
) -> SnapshotGetal:
    return use_cases._analysewaarde(
        SnapshotValue(
            begrip,
            periode,
            datum,
            D(bedrag),
            "aantal" if begrip == "aandelen_uitstaand" else "bedrag",
            None if begrip == "aandelen_uitstaand" else "EUR",
            "bevestigd",
            (
                SnapshotSource(
                    bron,  # type: ignore[arg-type]
                    "R1",
                    pad or begrip,
                    D(bedrag),
                    available_on=beschikbaar,
                    lease_outside_cfo=buiten,
                ),
            ),
            False,
        )
    )


def ahold(
    *,
    beschikbaar: date | None = date(2026, 3, 1),
    lease: str = ESEF_LEASE,
    lease_beschikbaar: date | None = date(2026, 3, 1),
) -> SnapshotInvoer:
    """€ 1,070 mrd betaald dividend over 2025, 881 mln aandelen bij P0 en een afwijkende
    jaarultimostand (900 mln); P0 € 35,99."""
    bron = markt_snapshot()
    vervangen = {
        "slotkoers": D("35.99"),
        "aandelen_uitstaand": D(881000000),
        "bruto_schuld_totaal": D(17000000000),
    }
    return replace(
        bron,
        waarden=(
            *(
                replace(v, waarde=vervangen[v.begrip]) if v.begrip in vervangen else v
                for v in bron.waarden
            ),
            waarde("betaald_dividend", "1070000000", beschikbaar=beschikbaar),
            waarde("aandelen_uitstaand", "900000000", periode=None, datum=EINDE),
            waarde(
                "leasebetalingen",
                "1944000000",
                pad=lease,
                beschikbaar=lease_beschikbaar,
                buiten=True if lease == ESEF_LEASE else None,
            ),
        ),
    )


def run(invoer: Document, snapshot: SnapshotInvoer) -> Document:
    rekeninvoer, opgelost = los_op({**invoer, **aanvulling(invoer, snapshot)}, snapshot, PROFIEL)
    return bereken_run(rekeninvoer, opgelost)


def basis() -> Document:
    invoer = aannames()
    invoer.pop("markt")
    invoer["p0"] = {"snapshot": "slotkoers", "datum": P.isoformat()}
    for veld in ("uitkeringen", "alternatieven", "historische_kasbasis"):
        invoer.pop(veld, None)
    return invoer


@pytest.mark.parametrize("beschikbaar", [date(2026, 3, 1), date(2026, 12, 1), None])
def test_dividend_per_aandeel_bij_p0_gedateerd_op_betaald_dividend(
    beschikbaar: date | None,
) -> None:
    """Betaald dividend / aandelen bij P0 (niet de jaarultimostand), gedateerd op de
    bewezen beschikbaarheid; zonder tijdig bewijs open met reden."""
    uitkering = cast(Document, run(basis(), ahold(beschikbaar=beschikbaar))["uitkeringsrendement"])
    dividend = cast(Document, uitkering["dividend"])
    assert dividend["bedrag"] == D(1070000000) / D(881000000)
    assert abs(cast(Decimal, dividend["bedrag"]) / D("1.2145") - 1) <= D(".005")
    assert dividend["grondslag"] == "gerealiseerd" and dividend["periode"] == "2025"
    assert dividend["snapshotwaarden"] == [
        {"snapshot": "betaald_dividend", "periode": "2025"},
        {"snapshot": "aandelen_uitstaand", "datum": P.isoformat()},
    ]
    if beschikbaar == date(2026, 3, 1):
        assert dividend["status"] == "bruikbaar" and dividend["peildatum"] == "2026-03-01"
        assert abs(cast(Decimal, dividend["waarde"]) / D(".0337") - 1) <= D(".005")
    else:
        assert dividend["status"] == "niet van toepassing"
        assert "uiterlijk op de koersdatum van P0" in str(dividend["redenen"])


def test_aimm_vult_weggelaten_velden_en_laat_agentwaarden_staan() -> None:
    snapshot = ahold()
    gevuld = aanvulling(basis(), snapshot)
    assert gevuld["historische_kasbasis"] == {
        "2025": {
            "leasebetalingen_buiten_cfo": True,
            "vindplaats": f"esef: {ESEF_LEASE}",
            "snapshotwaarden": [{"snapshot": "leasebetalingen", "periode": "2025"}],
        }
    }
    alternatieven = cast(Document, gevuld["alternatieven"])
    rij = cast(list[Document], alternatieven["rijen"])[0]
    assert alternatieven["beleggersvaluta"] == "EUR"
    assert (rij["label"], rij["role"], rij["return_kind"]) == (
        INDEXLABEL,
        "index",
        "cashflow_expected",
    )
    assert "beperkt vergelijkbaar" in str(rij["label"])
    assert (rij["annual_return"], rij["as_of"]) == (D(".078"), "2026-03-10")
    assert "impliciet_indexrendement.txt passage 1" in str(rij["source_refs"])
    assert rij["snapshotwaarden"] == [
        {"snapshot": "impliciet_indexrendement", "datum": "2026-03-10"}
    ]
    uitvoer = run(basis(), snapshot)
    assert cast(Document, uitvoer["alternatieven"])["status"] == "bruikbaar"

    # Een expliciet lege kasbasis en een agentwaarde blijven staan.
    eigen: Document = {**basis(), "historische_kasbasis": {}, "alternatieven": {"rijen": []}}
    assert "historische_kasbasis" not in aanvulling(eigen, snapshot)
    assert "alternatieven" not in aanvulling(eigen, snapshot)
    agent: Document = {**basis(), "uitkeringen": {"dividend": {"bedrag": 1}}}
    assert "uitkeringen" not in aanvulling(agent, snapshot)

    # Zonder classificatie (EODHD) of zonder bewijs uiterlijk op de koersdatum van P0
    # (27 november) blijft de kasbasis open.
    assert "historische_kasbasis" not in aanvulling(basis(), ahold(lease=EODHD_LEASE))
    laat = ahold(lease_beschikbaar=date(2026, 12, 1))
    assert "historische_kasbasis" not in aanvulling(basis(), laat)
    # Een GBP-notering met P0 omgerekend naar de rekenvaluta: de indexrij blijft open.
    andere = replace(
        snapshot,
        waarden=tuple(
            replace(v, herkomst={**v.herkomst, "omrekening": {"koersvaluta": "GBP"}})
            if v.begrip == "slotkoers"
            else v
            for v in snapshot.waarden
        ),
    )
    assert "alternatieven" not in aanvulling(basis(), andere)


LAAT = date(2026, 12, 1)


@pytest.mark.parametrize(
    ("lease", "cfo", "verwacht"),
    [
        # IFRS: een ESEF-CFO met ifrs-full bewijst leases buiten CFO; de lease uit EODHD.
        (("eodhd", EODHD_LEASE, None), ("esef", ESEF_CFO, None), (True, "IFRS 16.50(a)")),
        # US GAAP: de SEC-nulpost bewijst leases in CFO, ook bij een CFO uit EODHD.
        (("sec", SEC_NUL, None), ("eodhd", "operatingCashFlow", None), (False, "ASC 842-20")),
        (
            ("sec", "Andere tekst", None),
            ("eodhd", "operatingCashFlow", None),
            (False, "ASC 842-20"),
        ),
        # Een getagde leasepost gaat voor op de standaard.
        (("esef", ESEF_LEASE, None), ("esef", ESEF_CFO, None), (True, ESEF_LEASE)),
        # Alleen EODHD of bewijs na de koersdatum laat het jaar open.
        (("eodhd", EODHD_LEASE, None), ("eodhd", "operatingCashFlow", None), None),
        (("eodhd", EODHD_LEASE, None), ("esef", ESEF_CFO, LAAT), None),
        (("sec", SEC_NUL, LAAT), ("eodhd", "operatingCashFlow", None), None),
    ],
)
def test_kasbasis_uit_de_verslaggevingsstandaard(
    lease: tuple[str, str, date | None],
    cfo: tuple[str, str, date | None],
    verwacht: tuple[bool, str] | None,
) -> None:
    """IFRS 16.50(a) en ASC 842-20-45-5 geven de kasbasis als de leasepost zelf geen
    financieringstag draagt; alleen tijdig bewijs telt."""
    posten = (("leasebetalingen", "88700000", lease), ("operationele_kasstroom", "1", cfo))
    snapshot = replace(
        ahold(),
        waarden=(
            *(v for v in ahold().waarden if v.begrip != "leasebetalingen"),
            *(
                waarde(
                    begrip,
                    bedrag,
                    bron=bron,
                    pad=pad,
                    beschikbaar=dag or date(2026, 3, 1),
                    buiten={"sec": False, "esef": True}.get(bron),
                )
                for begrip, bedrag, (bron, pad, dag) in posten
            ),
        ),
    )
    gevuld = aanvulling(basis(), snapshot).get("historische_kasbasis")
    if verwacht is None:
        assert gevuld is None
        return
    jaar = cast(Document, cast(Document, gevuld)["2025"])
    assert jaar["leasebetalingen_buiten_cfo"] is verwacht[0]
    assert verwacht[1] in str(jaar["vindplaats"])
    kas: Document = {
        "operationele_kasstroom": 100,
        "capex_totaal": 10,
        "betaalde_rente_buiten_cfo": 2,
        "leasebetalingen": 7,
    }
    assert gerealiseerd(kas, jaar)["waarde"] == (81 if verwacht[0] else 88)


def test_aanvraag_gelijk_aan_run_zonder_aanvulling_geeft_een_nieuwe_run() -> None:
    """De aanvulling telt mee in de invoerhash: dezelfde aanvraag als een eerdere run
    zonder die velden is een nieuwe run."""
    snapshot = ahold()
    store = MagicMock(spec=RunStore)
    store.profiel.return_value = PROFIEL
    store.add.side_effect = lambda gemaakt: RunMade(gemaakt, True)
    invoer = basis()
    nieuw = Runs(store).maak(uuid4(), snapshot, invoer, None).run
    _, opgelost = los_op(invoer, snapshot, PROFIEL)
    oud = sha256(
        json_tekst(
            {"aannames": invoer, "normen": alle_normen(cast(Document, opgelost["waarden"]))}
        ).encode()
    ).hexdigest()
    assert nieuw.invoerhash != oud
    assert {"uitkeringen", "alternatieven", "historische_kasbasis"} <= set(nieuw.aannames)


def test_nieuwe_analyse_vult_uit_het_eigen_snapshot() -> None:
    """Een run op een ander snapshot erft geen aanvulling van de ouder: het dividend deelt
    door de aandelen bij P0 van het eigen snapshot (890 mln) en verwijst daarnaar."""
    store = MagicMock(spec=RunStore)
    store.profiel.return_value = PROFIEL
    store.add.side_effect = lambda gemaakt: RunMade(gemaakt, True)
    runs = Runs(store)
    invoer = basis()
    cast(Document, invoer["opening"])["aandelen"] = {
        "snapshot": "aandelen_uitstaand",
        "datum": P.isoformat(),
    }
    ouder = runs.maak(uuid4(), ahold(), invoer, None).run
    eerder = ahold()
    nieuw = replace(
        eerder,
        id=uuid4(),
        waarden=tuple(
            replace(v, waarde=D(890000000))
            if v.begrip == "aandelen_uitstaand" and v.periode is None and v.datum == P
            else v
            for v in eerder.waarden
        ),
    )
    variant = runs.nieuwe_analyse(ouder.effect_id, nieuw, ouder).run
    dividend = cast(Document, cast(Document, variant.aannames["uitkeringen"])["dividend"])
    assert dividend["bedrag"] == D(1070000000) / D(890000000)
    assert abs(cast(Decimal, dividend["bedrag"]) / D("1.2022") - 1) <= D(".005")
    bron = cast(Document, cast(Document, variant.opgeloste_invoer["aanvullend"])["uitkeringen"])
    assert cast(Document, bron["dividend"])["bedrag"] == dividend["bedrag"]
    assert variant.snapshot_id == nieuw.id != ouder.snapshot_id


def test_eigen_dividend_in_variant_vereist_een_reden() -> None:
    """R2-F2: een eigen dividend dat afwijkt van wat AIMM in de ouderrun vulde, vraagt
    een reden zoals elk ander veld."""
    store = MagicMock(spec=RunStore)
    store.profiel.return_value = PROFIEL
    store.add.side_effect = lambda gemaakt: RunMade(gemaakt, True)
    runs, snapshot = Runs(store), ahold()
    ouder = runs.maak(uuid4(), snapshot, basis(), None).run
    gevuld = cast(Document, cast(Document, ouder.aannames["uitkeringen"])["dividend"])
    eigen = {k: v for k, v in gevuld.items() if k != "snapshotwaarden"} | {"bedrag": 2}
    with pytest.raises(ValueError, match="vereisen een reden"):
        runs.maak(ouder.effect_id, snapshot, {**basis(), "uitkeringen": {"dividend": eigen}}, ouder)
    verklaard: Document = {
        "waarde": cast(Document, {"dividend": eigen}),
        "reden": "Eigen dividendraming",
    }
    variant = runs.maak(ouder.effect_id, snapshot, {**basis(), "uitkeringen": verklaard}, ouder)
    assert variant.run.aannames["uitkeringen"] == verklaard


def test_omhulde_uitkeringen_zonder_dividend_krijgen_het_dividend_in_waarde() -> None:
    """R2-F3: AIMM vult het dividend in `waarde` en laat reden en inkoop staan."""
    inkoop: Document = {
        "bedrag": 60,
        "valuta": "EUR",
        "periode": "2025",
        "grondslag": "gerealiseerd",
        "bron": "Jaarverslag 2025, p. 10",
    }
    kern: Document = {"waarde": cast(Document, {"inkoop": inkoop}), "reden": "Eigen inkoop"}
    # R3-F1: ook de eigenaarvorm met "bron": "eigenaar" is een omhulling.
    for omhuld in (kern, {**kern, "bron": "eigenaar"}):
        invoer = {**basis(), "uitkeringen": omhuld}
        gevuld = cast(Document, aanvulling(invoer, ahold())["uitkeringen"])
        assert {k: v for k, v in gevuld.items() if k != "waarde"} == {
            k: v for k, v in omhuld.items() if k != "waarde"
        }
        inhoud = cast(Document, gevuld["waarde"])
        assert inhoud["inkoop"] == inkoop and "snapshotwaarden" in str(inhoud["dividend"])
        uitkering = cast(Document, run(invoer, ahold())["uitkeringsrendement"])
        dividend = cast(Document, uitkering["dividend"])
        assert abs(cast(Decimal, dividend["waarde"]) / D(".0337") - 1) <= D(".005")
        # Het pad van `aimm analyse run`: de runopslag accepteert het bestand.
        store = MagicMock(spec=RunStore)
        store.profiel.return_value = PROFIEL
        store.add.side_effect = lambda gemaakt: RunMade(gemaakt, True)
        bewaard = Runs(store).maak(uuid4(), ahold(), invoer, None).run
        assert bewaard.aannames["uitkeringen"] == gevuld


def test_open_indexrij_door_valutaverschil_noemt_de_oorzaak() -> None:
    """R2-F4: een GBP-notering met P0 in EUR laat de indexrij open; het voorbehoud dat het
    rapport toont, noemt de oorzaak. Zonder verschil komt er geen voorbehoud."""
    snapshot = ahold()
    andere = replace(
        snapshot,
        waarden=tuple(
            replace(v, herkomst={**v.herkomst, "omrekening": {"koersvaluta": "GBP"}})
            if v.begrip == "slotkoers"
            else v
            for v in snapshot.waarden
        ),
    )
    teksten = []
    for bron in (snapshot, andere):
        _, opgelost = los_op({**basis(), **aanvulling(basis(), bron)}, bron, PROFIEL)
        lacunes = voorbehouden(cast(Document, opgelost["waarden"])) or ()
        teksten.append([v.tekst for v in lacunes if "Indexrij" in v.tekst])
    assert teksten[0] == []
    assert teksten[1] == [
        "Indexrij ontbreekt: de rekenvaluta EUR wijkt af van de noteringsvaluta GBP, "
        "waarin het impliciete indexrendement geldt."
    ]
