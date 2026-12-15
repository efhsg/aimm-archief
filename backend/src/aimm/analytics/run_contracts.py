"""Waarden die Application aan de runopslag doorgeeft of ervan terugkrijgt."""

from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import date, datetime
from decimal import Decimal
from typing import Annotated, Literal, NotRequired, TypedDict
from uuid import UUID

from pydantic import WithJsonSchema

from aimm import run_document
from aimm.analysebronnen import Analysebronnen
from aimm.analytics.beeld_contracts import AannamesInBeeld
from aimm.evidence.contracts import CloseRange, OpeningChoice, Snapshot

type Json = run_document.Json
type Document = run_document.Document

type RapportGetal = Annotated[Decimal, WithJsonSchema({"type": "number"})]


class Uitgiftetransactie(TypedDict):
    """Emissie/aandelenbeloning vereist aantal en prijs; kasbeloning telt voor nul."""

    soort: Literal["emissie", "aandelenbeloning", "kasbeloning"]
    aantal: NotRequired[RapportGetal]
    prijs: NotRequired[RapportGetal]
    id: NotRequired[str | int]


class Uitkeringsbron(TypedDict):
    """Dividend per aandeel; inkoop en uitgifte als totaal in hele valuta-eenheden.

    Periode is jjjj of FYjjjj; AIMM dateert de component met de bewezen beschikbaarheid van
    haar snapshotposten. Alleen uitgifte mag transacties gebruiken in plaats van bedrag.
    """

    bedrag: NotRequired[RapportGetal]
    transacties: NotRequired[list[Uitgiftetransactie]]
    valuta: str
    periode: str
    grondslag: Literal["gerealiseerd", "aangekondigd"]
    bron: str | list[str | int]


class Uitkeringsinvoer(TypedDict, total=False):
    """Brongebonden jaarcomponenten, met dezelfde periode en grondslag.

    Inkoop is bruto, nooit de netto-inkoop uit een snapshot als bruto heretiketteren.
    Ontbrekende componenten blijven weg; hun reden hoort bij de beslissende lacunes. De
    beurswaarde rekent AIMM zelf: P0 maal de aandelen bij P0 uit het snapshot.
    """

    dividend: Uitkeringsbron
    inkoop: Uitkeringsbron
    uitgifte: Uitkeringsbron


class Alternatiefvergelijking(TypedDict):
    costs: Literal["before"]
    tax: Literal["before"]
    horizon_years: int


class Rendementshistorie(TypedDict):
    """Aaneengesloten afgesloten jaren (period: jjjj-jjjj), rendementen als fracties."""

    kind: Literal["historical_annual"]
    return_basis: Literal["total_return"]
    period: str
    values: list[RapportGetal]
    source_refs: str | list[str | int]


class Alternatiefinvoer(TypedDict):
    """Bron uiterlijk op P0; rendement vóór kosten en belasting.

    Riskfree vereist ytm in beleggersvaluta, holding_basis to_maturity en maturity_date
    precies H jaar na de koersdatum van P0. Historical gebruikt distribution,
    andere rendementsmaatstaven annual_return (fractie, groter dan -1).
    """

    label: str
    role: str
    currency: str
    as_of: date
    source_refs: str | list[str | int]
    comparison: Alternatiefvergelijking
    return_kind: Literal["capm_required", "ytm", "cashflow_expected", "scenario_irr", "historical"]
    annual_return: NotRequired[RapportGetal]
    holding_basis: NotRequired[Literal["to_maturity"]]
    maturity_date: NotRequired[date]
    distribution: NotRequired[Rendementshistorie]


class Alternatieveninvoer(TypedDict):
    beleggersvaluta: str
    rijen: list[Alternatiefinvoer]


class HistorischeKasbasis(TypedDict):
    """Per boekjaarlabel: bewijs of leases buiten CFO vallen, uit snapshotherkomst."""

    leasebetalingen_buiten_cfo: bool
    vindplaats: str


class Kasbrugafwijking(TypedDict):
    """Verklaar een verschil groter dan 10% met een leesbare reden en snapshotherkomst."""

    waarde: bool
    reden: str


class RapportAanvullingen(TypedDict, total=False):
    """Aanvullend aan Invoer, gelezen door decision en kasbrug; geen nieuwe validatie.

    Ook deze velden mogen waarde/reden dragen. Kasbrugafwijking vereist die omhulling:
    waarde true en een brongebonden reden voor een afwijking groter dan 10%.
    """

    uitkeringen: Uitkeringsinvoer
    alternatieven: Alternatieveninvoer
    historische_kasbasis: dict[str, HistorischeKasbasis]
    kasbrugafwijking: Kasbrugafwijking


@dataclass(frozen=True, slots=True)
class Beslisprofiel:
    q: Decimal
    houdgrens: Decimal | None
    verliesbudget: Decimal
    concentratiegrens: Decimal


@dataclass(frozen=True, slots=True)
class SnapshotGetal:
    begrip: str
    periode: Document | None
    datum: date | None
    waarde: Decimal
    eenheid: str
    herkomst: Document
    handelsdatum: date | None = None


@dataclass(frozen=True, slots=True)
class SnapshotInvoer:
    id: UUID
    peildatum: date
    waarden: tuple[SnapshotGetal, ...]
    laatste_boekjaareinde: date | None = None
    historie: tuple[Document, ...] = ()
    # Waarom het snapshot geen kwartaalopening heeft (spec 33); None als het die niet noemt.
    opening_reden: str | None = None
    peildatum_aandelen_reden: str | None = None
    ttm_redenen: dict[str, str] = field(default_factory=dict)
    # De melding van Evidence bij contractverplichtingen zonder kortlopend bedrag op het
    # laatste boekjaareinde; None zonder bronsignaal.
    contract_melding: str | None = None
    gereedheid: dict[str, str] = field(default_factory=dict)
    verouderd: str | None = None
    tekorten: dict[str, Document] = field(default_factory=dict)
    # Door Application tegen het snapshot gecontroleerd; nooit uit het aannamebestand.
    aanvulbewijs: dict[str, Document] = field(default_factory=dict)

    bron: Snapshot | None = None
    notering: tuple[str, str, str] | None = None
    openingskeuze: OpeningChoice | None = None

    def zoek(
        self, begrip: str, *, periode: Json = None, datum: str | None = None
    ) -> list[SnapshotGetal]:
        """De waarden van één begrip, zo nodig op periode (object of label) of datum (ISO)."""
        return [
            item
            for item in self.waarden
            if item.begrip == begrip
            and (
                periode is None
                or (
                    item.periode is not None
                    and periode in (item.periode, item.periode.get("label"))
                )
            )
            and (datum is None or (item.datum is not None and item.datum.isoformat() == datum))
        ]


def opzoeking(
    snapshot: SnapshotInvoer,
    begrip: str,
    *,
    periode: Json = None,
    datum: str | None = None,
    filter_: Callable[[SnapshotGetal], bool] | None = None,
) -> tuple[SnapshotGetal | None, int]:
    """De eerste treffer van een begrip en het aantal treffers; nul of meer weegt de aanroeper."""
    gevonden = [
        item
        for item in snapshot.zoek(begrip, periode=periode, datum=datum)
        if filter_ is None or filter_(item)
    ]
    return (gevonden[0] if gevonden else None), len(gevonden)


@dataclass(frozen=True, slots=True)
class Effect:
    maat: str
    rol: str | None
    uitkomst: Document
    ongewijzigd: bool


@dataclass(frozen=True, slots=True)
class Volggegevens:
    volgprijzen: dict[str, Decimal]
    bericht: tuple[date, str] | None
    bereik: CloseRange | None
    bereik_reden: str | None
    grenzen: tuple[tuple[str, str, str], ...]
    dichtstbij: tuple[str, ...]
    curve_passend: bool | None = field(default=None, kw_only=True)
    bronnen: Analysebronnen | None = field(default=None, kw_only=True)


@dataclass(frozen=True, slots=True)
class Presentatie(Volggegevens):
    kans_onder_eis: Document
    aannames: AannamesInBeeld
    effect: tuple[Effect, ...] | None


@dataclass(frozen=True, slots=True)
class Run:
    id: UUID
    effect_id: UUID
    snapshot_id: UUID
    ouder_id: UUID | None
    aannames: Document
    opgeloste_invoer: Document
    uitvoer: Document
    calculation_version: int
    contractversie: str
    invoerhash: str
    tijdstip: datetime
    eerste_analyse_id: UUID | None = None
    presentatie: Presentatie | None = None
    notering: tuple[str, str, str] | None = None
    historische_volggegevens: Volggegevens | None = None

    @property
    def geen_oordeel(self) -> str | None:
        reden = self.opgeloste_invoer.get("geen_oordeel")
        return reden if isinstance(reden, str) else None


class RunBronOntbreektError(ValueError):
    """Snapshot of ouderrun is intussen verwijderd; de run is niet bewaard (HTTP 404)."""


class RunInGebruikError(Exception):
    """Een te wissen run kreeg intussen een variant of advies; er is niets gewist."""


@dataclass(frozen=True, slots=True)
class RunMade:
    run: Run
    created: bool


@dataclass(frozen=True, slots=True)
class Verschil:
    pad: str
    oud: Json
    nieuw: Json


EIGENAAR = "eigenaar"


def omhulling(waarde: Document, velden: set[str]) -> bool:
    """Een agentwaarde met reden: {"waarde", "reden"}, eventueel met "bron": EIGENAAR."""
    return velden == {"waarde", "reden"} or (
        velden == {"waarde", "reden", "bron"} and waarde["bron"] == EIGENAAR
    )
