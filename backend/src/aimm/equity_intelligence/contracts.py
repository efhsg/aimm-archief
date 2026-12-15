"""Publieke contracten van Equity Intelligence: onderzoeksnotities (F2.2), zonder opslagdetails.

Een notitie hoort bij één effect (alleen als ID) en bewaart alleen de actuele inhoud: een
titel en een Tiptap-document als JSON. Een bronverwijzing wijst naar een pagina of passage
van een document van hetzelfde effect, als document-ID en positie; het label komt bij het
lezen van Evidence en staat niet in de notitie.
"""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Literal
from uuid import UUID

from aimm.analysebronnen import Adviescitaat

# De versie van het inhoudsschema hieronder (toegestane nodes, marks en attributen).
NOTE_SCHEMA_VERSION = 1
NOTE_TITLE_MAX_LENGTH = 200
# De inhoud als compacte JSON in UTF-8.
NOTE_CONTENT_MAX_BYTES = 1_000_000
# `doc` telt als niveau 1.
NOTE_MAX_DEPTH = 20
NOTE_TERM_MAX_LENGTH = 200
NOTE_HIT_LIMIT = 50


@dataclass(frozen=True, slots=True)
class SourceReference:
    """Een pagina (PDF) of passage (tekst, HTML) van een document; `position` vanaf 1."""

    document_id: UUID
    position: int


@dataclass(frozen=True, slots=True)
class NoteInput:
    """Titel en inhoud zoals aangeleverd; nog ongecontroleerd."""

    title: str
    content: object


@dataclass(frozen=True, slots=True)
class PreparedNote:
    """Een gecontroleerde notitie: getrimde titel, inhoud, afgeleide zoektekst en de
    bronverwijzingen in leesvolgorde, elk één keer."""

    title: str
    content: dict[str, object]
    search_text: str
    references: tuple[SourceReference, ...]


@dataclass(frozen=True, slots=True)
class NoteSummary:
    id: UUID
    security_id: UUID
    title: str
    revision: int
    updated_at: datetime


@dataclass(frozen=True, slots=True)
class Note:
    id: UUID
    security_id: UUID
    title: str
    content: dict[str, object]
    schema_version: int
    revision: int
    created_at: datetime
    updated_at: datetime


@dataclass(frozen=True, slots=True)
class FragmentPart:
    """Een stuk tekst uit het fragment rond een treffer; `hit` als het een treffer is."""

    text: str
    hit: bool


@dataclass(frozen=True, slots=True)
class NoteHit:
    """Een notitie die de zoekterm bevat in titel of tekst, met een fragment rond de treffer."""

    id: UUID
    title: str
    revision: int
    updated_at: datetime
    fragment: tuple[FragmentPart, ...]


@dataclass(frozen=True, slots=True)
class NoteSearch:
    """Hoogstens `NOTE_HIT_LIMIT` treffers, best passend eerst, dan laatst gewijzigd;
    `truncated` als er meer waren."""

    hits: tuple[NoteHit, ...]
    truncated: bool


@dataclass(frozen=True, slots=True)
class SearchRebuild:
    """Uitkomst van de herbouw: alle notities, en hoeveel daarvan een andere zoektekst kregen."""

    notes: int
    changed: int


class InvalidNoteTermError(ValueError):
    """De zoekterm is leeg, te lang of bevat een NUL-teken; de melding zegt welke."""


class InvalidNoteError(ValueError):
    """De titel, de inhoud of een nieuwe bronverwijzing is ongeldig; de melding zegt welke."""


class NoteNotFoundError(Exception):
    """Geen notitie met dit ID bij dit effect."""


class NoteRevisionConflictError(Exception):
    """De opgeslagen revisie is een andere dan de verwachte; er is niets gewijzigd."""

    def __init__(self, current_revision: int) -> None:
        super().__init__(f"De opgeslagen revisie is {current_revision}")
        self.current_revision = current_revision


type Uitkomst = Literal["KOPEN", "HOUDEN", "AFBOUWEN", "VERKOPEN", "ONVOLDOENDE BASIS"]
type Keuze = Literal["KOPEN", "NIET KOPEN", "HOUDEN", "AFBOUWEN", "VERKOPEN"]


type Onderbouwingsveld = Literal[
    "kwaliteitsoordeel",
    "risico",
    "kans",
    "volgmoment",
    "omzetblootstelling",
    "deeloordelen",
    "afwijking",
]
ONDERBOUWINGSVELDEN: tuple[Onderbouwingsveld, ...] = (
    "kwaliteitsoordeel",
    "risico",
    "kans",
    "volgmoment",
    "omzetblootstelling",
    "deeloordelen",
    "afwijking",
)
TEKST_MIN_LENGTH = 1
AANBEVELING_MAX_LENGTH = 2_000
ONDERBOUWING_MAX_LENGTH = 300


@dataclass(frozen=True, slots=True)
class Bronverwijzing:
    """Een pagina of passage van een document van hetzelfde effect; `positie` vanaf 1."""

    document_id: UUID
    positie: int


@dataclass(frozen=True, slots=True)
class Bronvermelding(Bronverwijzing):
    """Een bronverwijzing met het citaat dat Evidence onveranderlijk vastlegde: tekst,
    vindplaats en extractierevisie staan bij dat citaat."""

    citaat_id: UUID


@dataclass(frozen=True, slots=True)
class Onderbouwingsdeel:
    """Eén gecontroleerd veld van de onderbouwing, met de bronnen zoals aangeleverd."""

    veld: Onderbouwingsveld
    tekst: str
    bronnen: tuple[Bronverwijzing, ...]
    datum: str | None = None
    drempel: dict[str, str] | None = None


@dataclass(frozen=True, slots=True)
class Onderbouwingsregel:
    """Eén vastgelegd veld van de onderbouwing van een aanbeveling."""

    veld: Onderbouwingsveld
    tekst: str
    bronnen: tuple[Bronvermelding, ...]
    datum: str | None = None
    drempel: dict[str, str] | None = None


@dataclass(frozen=True, slots=True)
class AannameInput:
    aanname: str
    anker: str
    bereik: str
    tegenbewijs: str
    omslagvoorwaarde: str
    bronnen: tuple[Bronverwijzing, ...]


@dataclass(frozen=True, slots=True)
class DragendeAanname(AannameInput):
    bronnen: tuple[Bronvermelding, ...]


@dataclass(frozen=True, slots=True)
class AanbevelingInput:
    """`onderbouwing` is het ongecontroleerde JSON-object; weglaten en `{}` zijn afwezig."""

    uitkomst: Uitkomst
    these: str
    dragende_aannames: tuple[str | AannameInput, ...]
    tegenbewijs: str
    auteur: str
    onderbouwing: object = field(default=None, kw_only=True)


@dataclass(frozen=True, slots=True)
class Aanbeveling:
    uitkomst: Uitkomst
    these: str
    dragende_aannames: tuple[str | DragendeAanname, ...]
    tegenbewijs: str
    auteur: str
    id: UUID
    tijdstip: datetime
    onderbouwing: tuple[Onderbouwingsregel, ...] = ()
    documentmelding: str | None = None


@dataclass(frozen=True, slots=True)
class Adviesversie:
    uitkomst: Uitkomst
    these: str
    tijdstip: datetime
    onderbouwing: tuple[Onderbouwingsregel, ...]
    citaten: dict[UUID, Adviescitaat]


@dataclass(frozen=True, slots=True)
class BeslissingInput:
    keuze: Keuze
    reden: str
    aanbeveling_id: UUID | None


@dataclass(frozen=True, slots=True)
class Beslissing(BeslissingInput):
    id: UUID
    tijdstip: datetime


class InvalidOnderbouwingError(ValueError):
    """De onderbouwing is ongeldig; de melding zegt waarom. Er is niets vastgelegd."""


class AnalysisRecordNotFoundError(ValueError):
    """De run of de gekoppelde aanbeveling bij die run bestaat niet."""
