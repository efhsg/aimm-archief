"""Een v6-run met onderbouwd advies als rapportinvoer, zonder database (R2-kerntests)."""

from dataclasses import dataclass, replace
from datetime import UTC, date, datetime
from decimal import Decimal
from typing import Any, Literal, cast
from uuid import UUID, uuid4

from test_analytics import JAAR, PEILDATUM, _ev_invoer, _invoer, _met_verkoop, _verkoop

from aimm import report
from aimm.analytics._run_input import document_van
from aimm.analytics.analyse import volggegevens
from aimm.analytics.contracts import (
    EvEbitdaVerkoop,
    EvPosten,
    FcfeVerkoop,
    Uitkeringsbasis,
    Voorbehoud,
)
from aimm.analytics.run_contracts import Document, Run
from aimm.analytics.run_output import bereken_run
from aimm.application.analysis_decisions import adviescitaat
from aimm.application.analysis_read import Rapportbron as Opgeslagen
from aimm.equity_intelligence.contracts import (
    Aanbeveling,
    Adviesversie,
    Bronvermelding,
    Onderbouwingsregel,
)
from aimm.evidence.contracts import (
    Citation,
    CompletenessResult,
    DocumentOrigin,
    ReportingPeriod,
    Snapshot,
    SnapshotDocument,
    SnapshotSource,
    SnapshotValue,
)
from aimm.evidence.contracts import Document as EvidenceDocument
from aimm.report import Rapportinvoer
from aimm.securities.contracts import Security
from aimm.snapshot import recorded

D = Decimal
KOERSDATUM = date(PEILDATUM.jaar, PEILDATUM.maand, PEILDATUM.dag)

ADVIESTEKSTEN = {
    "kwaliteitsoordeel": (
        "Weerbaar: Ahold Delhaize combineert terugkerende supermarktverkopen met sterke lokale "
        "merken. De kasstroom financiert investeringen in winkels en onlinebezorging, terwijl "
        "schaalvoordelen de kosten drukken. Dat ondersteunt de winstgevendheid bij een matige "
        "consumentenvraag."
    ),
    "kans": (
        "Margeherstel: Kostenbesparingen en hogere onlinevolumes kunnen de operationele marge "
        "verbeteren. Als de Amerikaanse activiteiten hun marktaandeel behouden, groeit de "
        "vrije kasstroom sneller dan de omzet. Dat biedt ruimte voor een hogere waardering "
        "zonder extra schuld op de balans."
    ),
    "risico": (
        "Concurrentiedruk: Prijsacties van concurrenten kunnen de brutomarge aantasten, terwijl "
        "looninflatie en investeringen in distributie de kosten verhogen. Een langdurige "
        "terugval van volumes in de Verenigde Staten verlaagt dan de vrije kasstroom en "
        "rechtvaardigt een lagere waardering."
    ),
}


def _bron(bedrag: object) -> Document:
    return {
        "periode": "2026",
        "bron": ["Proefbron"],
        "grondslag": "aangekondigd",
        "valuta": "EUR",
        "peildatum": KOERSDATUM.isoformat(),
        "bedrag": cast(Decimal, bedrag),
    }


def run_document(  # noqa: PLR0913 — proefknoppen van één run
    *,
    verkoop: str | tuple[str, ...] = "110",
    houdgrens: str = ".05",
    uitgifte: int = 0,
    q: str = ".10",
    p0: str = "100",
    gewichten: tuple[int, ...] = (1, 1, 1, 1),
    lacunes: tuple[Voorbehoud, ...] = (),
    ebitda_nul: bool = False,
    verkoopmaatstaf: Literal["p_fcfe", "ev_ebitda"] | None = None,
    jaar1: dict[str, Any] | None = None,
    buffer: str = "0",
    uitkeringsbasis: Uitkeringsbasis = "beleid",
    n: int = 1,
    opening: dict[str, Any] | None = None,
    historie: list[Any] | None = None,
) -> Document:
    """Een berekende v6-run; `ebitda_nul` geeft EV/EBITDA-verkoop met EBITDA nul op elk pad.
    `jaar1` wijzigt de jaarinvoer van elk pad, `buffer` is de buffer op elk jaarultimo, `n` is
    het aantal modeljaren bij H=1, `opening` wijzigt de beginbalans en `historie` geeft de
    boekjaarrijen van het snapshot."""
    if ebitda_nul:
        basis = _met_verkoop(
            _invoer(jaren=(replace(JAAR, ebitmarge=D(0)),)),
            EvEbitdaVerkoop(naam="EV/EBITDA", ev_ebitda=D(6)),
        )
        basis = replace(
            basis, ev_posten=EvPosten(kortlopende_beleggingen=D(0), minderheidsbelangen=D(0))
        )
    elif verkoopmaatstaf == "ev_ebitda":
        basis = _ev_invoer()
    elif verkoopmaatstaf == "p_fcfe":
        basis = _met_verkoop(
            _invoer(jaren=(replace(JAAR, capexratio=D(".05")),)),
            FcfeVerkoop(naam="P/FCFE", p_fcfe="zonder herwaardering"),
        )
    else:
        jaar = replace(JAAR, **(jaar1 or {}))
        basis = _invoer(jaren=(jaar,) * n, basis=uitkeringsbasis)
        bedragen = (verkoop,) * len(basis.scenarios) if isinstance(verkoop, str) else verkoop
        basis = replace(
            basis,
            h=1,
            opening=replace(basis.opening, **(opening or {})),
            scenarios=tuple(
                replace(s, verkoopaanname=_verkoop(bedrag), bufferpad=(D(0), *(D(buffer),) * n))
                for s, bedrag in zip(basis.scenarios, bedragen, strict=True)
            ),
        )
    invoer = replace(
        basis,
        p0=D(p0),
        q=D(q),
        beslissende_lacunes=lacunes,
        scenarios=tuple(
            replace(s, gewicht=D(gewicht))
            for s, gewicht in zip(basis.scenarios, gewichten, strict=True)
        ),
    )
    uitgiftebron = _bron(uitgifte)
    gevoeligheid: Document = {
        "naam": "Hogere koopnorm",
        "wijzigingen": {"q": D(".2")},
    }
    blokkade: Document = {
        "naam": "Financiering",
        "wijzigingen": {"beslissende_lacunes": ["Financiering niet vastgesteld."]},
    }
    opgelost: Document = {
        "waarden": {**document_van(invoer), "houdgrens": D(houdgrens)},
        "snapshot_peildatum": KOERSDATUM.isoformat(),
        "herkomst": {
            "p0": {"valuta": "EUR"},
            "gevoeligheden[0]": {"reden": "Proef"},
            "gevoeligheden[1]": {"reden": "Proef"},
        },
        "aanvullend": {
            "historie": historie or [],
            "gevoeligheden": [gevoeligheid, blokkade],
            "uitkeringen": {
                "dividend": _bron(3),
                "inkoop": _bron(500),
                "uitgifte": uitgiftebron,
            },
        },
    }
    return bereken_run(invoer, opgelost) | {"_opgelost": opgelost}


@dataclass(frozen=True)
class Rapportbron:
    security: Security
    run: Run
    snapshot: Snapshot
    aanbeveling: Aanbeveling | None
    citaten: dict[UUID, Citation]
    documenten: dict[UUID, EvidenceDocument]

    def opgeslagen(self) -> Opgeslagen:
        run = self.run
        if run.presentatie is None:
            run = replace(run, historische_volggegevens=volggegevens(run, recorded(self.snapshot)))
        advies = self.aanbeveling
        if advies is None:
            return Opgeslagen(run)
        docs = {k: SnapshotDocument(d.filename, d.origins) for k, d in self.documenten.items()}
        citaten = {k: adviescitaat(c, docs.get(c.document_id)) for k, c in self.citaten.items()}
        return Opgeslagen(
            run,
            Adviesversie(
                advies.uitkomst, advies.these, advies.tijdstip, advies.onderbouwing, citaten
            ),
        )

    def invoer(self) -> Rapportinvoer:
        return self.opgeslagen().invoer()


def rapportinvoer(
    uitvoer: Document | None = None, *, uitkomst: str = "HOUDEN", these: str = "Proefthese."
) -> Rapportbron:
    uitvoer = dict(uitvoer or run_document())
    opgelost = cast(Document, uitvoer.pop("_opgelost"))
    effect = uuid4()
    run = Run(
        uuid4(), effect, uuid4(), None, {}, opgelost, uitvoer, 6, "3.0", "", datetime.now(UTC)
    )
    periode = ReportingPeriod("boekjaar", "2025", date(2025, 1, 1), date(2025, 12, 31))
    bedrijf = uuid4()
    snapshot = Snapshot(
        uuid4(),
        bedrijf,
        KOERSDATUM,
        1,
        datetime.now(UTC),
        (
            SnapshotValue(
                "netto_omzet",
                periode,
                None,
                D("1000"),
                "bedrag",
                "EUR",
                "bevestigd",
                (SnapshotSource("esef", "filing 2025", "ifrs:Revenue", D("1000")),),
                False,
            ),
        ),
        CompletenessResult(bedrijf, KOERSDATUM, 1, "volledig", (), ()),
    )
    upload, publicatie = uuid4(), uuid4()
    documenten = {
        upload: EvidenceDocument(
            upload,
            effect,
            "notitie.txt",
            "text/plain",
            10,
            "a" * 64,
            datetime.now(UTC),
            "overig",
            None,
        ),
        publicatie: EvidenceDocument(
            publicatie,
            effect,
            "publicatie.html",
            "text/html",
            10,
            "b" * 64,
            datetime.now(UTC),
            "overig",
            None,
            origins=(
                DocumentOrigin(
                    "https://voorbeeld.invalid/p",
                    "https://voorbeeld.invalid/p",
                    datetime.now(UTC),
                    "Publicatie",
                    date(2026, 11, 24),
                ),
            ),
        ),
    }
    citaten = {}
    for document_id, positie in ((upload, 2), (publicatie, 1)):
        citaat = Citation(
            uuid4(),
            document_id,
            positie,
            uuid4(),
            f"passage {positie}",
            "Tekst.",
            datetime.now(UTC),
        )
        citaten[citaat.id] = citaat
    bronnen = tuple(Bronvermelding(c.document_id, c.position, c.id) for c in citaten.values())
    aanbeveling = Aanbeveling(
        cast(Any, uitkomst),
        these,
        ("Aanname",),
        "Tegenbewijs",
        "Proef",
        uuid4(),
        datetime(2026, 11, 24, 9, tzinfo=UTC),
        (Onderbouwingsregel("risico", "Prijsdruk houdt aan.", bronnen),),
    )
    security = Security(
        effect, "Proef NV", "PRF", "XAMS", "EUR", False, uuid4(), "Proef NV", None, None, ()
    )
    return Rapportbron(security, run, snapshot, aanbeveling, citaten, documenten)


__all__ = ("UUID", "rapportinvoer", "run_document")


def schema8(bron: Rapportbron) -> dict[str, Any]:
    return report.schema8(bron.invoer())
