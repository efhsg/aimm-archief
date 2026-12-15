"""Publieke Equity Intelligence-operaties: onderzoeksnotities per effect (F2.2) en zoeken
daarin (F2.3).

Validatie en revisiecontrole zitten hier. De opslag wordt geïnjecteerd.
Zoeken gebruikt de zoekvector van PostgreSQL (migratie 0018) over titel en `search_text`;
`rebuild_search_text` leidt `search_text` opnieuw af na een wijziging van de extractor.
Of een nieuwe bronverwijzing naar een bestaande pagina of passage wijst, controleert
Application via Evidence: deze module kent documenten alleen als ID.
"""

from collections.abc import Mapping
from datetime import datetime
from typing import NoReturn, Protocol
from unicodedata import category
from uuid import UUID, uuid4

from aimm.analysebronnen import Adviescitaat
from aimm.equity_intelligence import content as _content
from aimm.equity_intelligence.contracts import (
    AANBEVELING_MAX_LENGTH,
    NOTE_HIT_LIMIT,
    NOTE_SCHEMA_VERSION,
    NOTE_TERM_MAX_LENGTH,
    ONDERBOUWING_MAX_LENGTH,
    ONDERBOUWINGSVELDEN,
    TEKST_MIN_LENGTH,
    Aanbeveling,
    AanbevelingInput,
    AannameInput,
    Adviesversie,
    Beslissing,
    BeslissingInput,
    Bronverwijzing,
    DragendeAanname,
    InvalidNoteError,
    InvalidNoteTermError,
    InvalidOnderbouwingError,
    Keuze,
    Note,
    NoteInput,
    NoteNotFoundError,
    NoteRevisionConflictError,
    NoteSearch,
    NoteSummary,
    Onderbouwingsdeel,
    Onderbouwingsregel,
    PreparedNote,
    SearchRebuild,
    SourceReference,
    Uitkomst,
)

_AANNAME_TEKSTVELDEN = ("aanname", "anker", "bereik", "tegenbewijs", "omslagvoorwaarde")


def prepare_note(note: NoteInput) -> PreparedNote:
    """Controleer titel en inhoud en leid de zoektekst af; ongeldig geeft InvalidNoteError
    met de reden. Puur: geen opslag."""
    title = _content.note_title(note.title)
    checked = _content.check_content(note.content)
    return PreparedNote(title, checked.content, checked.search_text, checked.references)


def note_references(note: Note) -> tuple[SourceReference, ...]:
    """De bronverwijzingen van een opgeslagen notitie, in leesvolgorde, elk één keer."""
    return _content.source_references(note.content)


def _tekst(veld: str, tekst: object, maximum: int, fout: type[ValueError] = ValueError) -> str:
    if not isinstance(tekst, str):
        raise fout(f"{veld}: geef tekst")
    if len(tekst) > maximum:
        grens = f"{maximum:,}".replace(",", ".")
        raise fout(f"{veld}: langer dan {grens} tekens")
    if any(category(c) in {"Cc", "Cs"} for c in tekst):
        raise fout(f"{veld}: bevat een stuurteken")
    if len(tekst) < TEKST_MIN_LENGTH or not tekst.strip():
        raise fout(f"{veld}: tekst is leeg")
    return tekst


def _onderbouwingstekst(veld: str, tekst: object) -> str:
    return _tekst(
        f"onderbouwing.{veld}.tekst", tekst, ONDERBOUWING_MAX_LENGTH, InvalidOnderbouwingError
    )


def check_aanbevelingsteksten(advies: AanbevelingInput) -> None:
    _tekst("these", advies.these, AANBEVELING_MAX_LENGTH)
    for index, aanname in enumerate(advies.dragende_aannames):
        veld = f"dragende_aannames[{index}]"
        if isinstance(aanname, str):
            _tekst(veld, aanname, AANBEVELING_MAX_LENGTH)
        else:
            for tekstveld in _AANNAME_TEKSTVELDEN:
                _tekst(f"{veld}.{tekstveld}", getattr(aanname, tekstveld), AANBEVELING_MAX_LENGTH)
    _tekst("tegenbewijs", advies.tegenbewijs, AANBEVELING_MAX_LENGTH)
    _tekst("auteur", advies.auteur, AANBEVELING_MAX_LENGTH)


def _bron(veld: str, bron: object) -> Bronverwijzing:
    if not isinstance(bron, dict) or set(bron) != {"document_id", "positie"}:
        raise InvalidOnderbouwingError(f"{veld}.bronnen: geef per bron document_id en positie")
    document_id, positie = bron["document_id"], bron["positie"]
    if not isinstance(document_id, str):
        raise InvalidOnderbouwingError(f"{veld}.bronnen: document_id is een UUID als tekst")
    try:
        document = UUID(document_id)
    except ValueError:
        raise InvalidOnderbouwingError(f"{veld}.bronnen: ongeldige document_id") from None
    if type(positie) is not int or positie < 1:
        raise InvalidOnderbouwingError(f"{veld}.bronnen: positie is een geheel getal vanaf 1")
    return Bronverwijzing(document, positie)


def check_aanname(raw: object) -> AannameInput:
    """Volledige gestructureerde aanname; bronposities zonder verliesgevende conversie."""
    if not isinstance(raw, dict) or set(raw) != {*_AANNAME_TEKSTVELDEN, "bronnen"}:
        raise InvalidOnderbouwingError("Dragende aanname: geef de vijf tekstvelden en bronnen")
    if any(not isinstance(raw[veld], str) for veld in _AANNAME_TEKSTVELDEN):
        raise InvalidOnderbouwingError("Alle aannamevelden moeten gevuld zijn")
    bronnen = raw["bronnen"]
    if not isinstance(bronnen, list) or not bronnen:
        raise InvalidOnderbouwingError("Elke aanname vereist minstens één bron")
    return AannameInput(
        raw["aanname"],
        raw["anker"],
        raw["bereik"],
        raw["tegenbewijs"],
        raw["omslagvoorwaarde"],
        tuple(_bron("aanname", b) for b in bronnen),
    )


def check_onderbouwing(onderbouwing: object) -> tuple[Onderbouwingsdeel, ...]:
    """Controleer de onderbouwing van een aanbeveling, zonder opslag of netwerk.

    Weglaten (None) en `{}` zijn afwezig. Alleen kwaliteitsoordeel, risico, kans, volgmoment,
    omzetblootstelling en deeloordelen, elk optioneel, met `tekst` (1 tot 300 tekens niet-lege
    tekst) en minstens één bron (`document_id` en `positie`, een geheel getal vanaf 1). Alleen
    bronposities zijn numeriek. Of de bron bij het effect hoort, controleert Application via
    Evidence.
    """
    if onderbouwing is None:
        return ()
    if not isinstance(onderbouwing, dict):
        raise InvalidOnderbouwingError("onderbouwing is een object")
    onbekend = sorted(set(onderbouwing) - set(ONDERBOUWINGSVELDEN))
    if onbekend:
        raise InvalidOnderbouwingError(f"Onbekend onderbouwingsveld: {', '.join(onbekend)}")
    delen: list[Onderbouwingsdeel] = []
    for veld in ONDERBOUWINGSVELDEN:
        if veld not in onderbouwing:
            continue
        waarde = onderbouwing[veld]
        toegestaan: tuple[set[str], ...] = ({"tekst", "bronnen"},)
        if veld == "volgmoment":
            toegestaan += ({"tekst", "bronnen", "datum", "drempel"},)
        if not isinstance(waarde, dict) or set(waarde) not in toegestaan:
            raise InvalidOnderbouwingError(f"{veld}: geef precies tekst en bronnen")
        bronnen = waarde["bronnen"]
        if not isinstance(bronnen, list) or not bronnen:
            raise InvalidOnderbouwingError(f"{veld}.bronnen: geef minstens één bron")
        drempel = waarde.get("drempel")
        if isinstance(drempel, dict) and type(drempel.get("waarde")) in (int, float):
            # De API leest financiële decimalen als tekst; behoud het omslaggetal exact.
            drempel = {**drempel, "waarde": str(drempel["waarde"])}
        delen.append(
            Onderbouwingsdeel(
                veld,
                _onderbouwingstekst(veld, waarde["tekst"]),
                tuple(_bron(veld, bron) for bron in bronnen),
                waarde.get("datum"),
                drempel,
            )
        )
    return tuple(delen)


def note_term(raw: str) -> str:
    """De getrimde zoekterm voor notities; InvalidNoteTermError als die leeg of te lang is of
    een NUL-teken bevat. Dezelfde regels als voor passages."""
    if "\x00" in raw:
        raise InvalidNoteTermError("De zoekterm bevat een ongeldig teken (NUL).")
    term = raw.strip()
    if not term:
        raise InvalidNoteTermError("Vul een zoekterm in.")
    if len(term) > NOTE_TERM_MAX_LENGTH:
        raise InvalidNoteTermError(
            f"Gebruik een zoekterm van hoogstens {NOTE_TERM_MAX_LENGTH} tekens."
        )
    return term


class _EquityIntelligenceStore(Protocol):
    def add_recommendation(
        self, run_id: UUID, note: Aanbeveling, citaten: dict[UUID, Adviescitaat]
    ) -> None: ...

    def add_decision(self, run_id: UUID, decision: Beslissing) -> None: ...

    def adviesversie(self, run_id: UUID, advies_id: UUID | None) -> Adviesversie | None: ...

    def recommendations(self, run_id: UUID) -> tuple[Aanbeveling, ...]: ...

    def decisions(self, run_id: UUID) -> tuple[Beslissing, ...]: ...

    def latest_outcomes(self, run_ids: tuple[UUID, ...]) -> dict[UUID, Uitkomst]: ...

    def latest_choices(self, run_ids: tuple[UUID, ...]) -> dict[UUID, Keuze]: ...

    def delete_analysis_records(self, security_id: UUID) -> None: ...

    def citing_runs(self, citation_ids: tuple[UUID, ...]) -> dict[UUID, UUID]: ...

    def delete_analyses(self, security_id: UUID, run_ids: tuple[UUID, ...]) -> tuple[UUID, ...]: ...

    def notes(self, security_id: UUID) -> list[NoteSummary]:
        """Laatst gewijzigd eerst."""
        ...

    def note(self, security_id: UUID, note_id: UUID) -> Note | None: ...

    def add_note(self, note: Note, search_text: str) -> None: ...

    def add_note_citations(
        self, note_id: UUID, citations: tuple[tuple[SourceReference, UUID | None], ...]
    ) -> None:
        """Leg per bronverwijzing het citaat vast (None: geen tekst); een nieuw citaat vervangt
        dat van een eerder verwijderde en opnieuw toegevoegde verwijzing."""
        ...

    def keep_note_citations(self, note_id: UUID, references: tuple[SourceReference, ...]) -> None:
        """Vergeet het citaat van elke bronverwijzing die niet meer in de notitie staat."""
        ...

    def note_citations(self, note_id: UUID) -> dict[SourceReference, UUID | None]: ...

    def update_note(
        self,
        security_id: UUID,
        note_id: UUID,
        expected_revision: int,
        note: PreparedNote,
        now: datetime,
    ) -> Note | None:
        """Vervang titel, inhoud en zoektekst en verhoog de revisie, alleen als de opgeslagen
        revisie de verwachte is; anders None en niets gewijzigd."""
        ...

    def delete_note(self, security_id: UUID, note_id: UUID, expected_revision: int) -> bool:
        """Verwijder definitief, alleen bij de verwachte revisie; anders False."""
        ...

    def delete_security_notes(self, security_id: UUID) -> None:
        """Verwijder alle notities van dit effect."""
        ...

    def search_notes(self, security_id: UUID, term: str, limit: int) -> NoteSearch: ...

    def lock_contents(self) -> list[tuple[UUID, dict[str, object], str]]:
        """ID, inhoud en zoektekst van elke notitie, vergrendeld tot het einde van de
        transactie."""
        ...

    def set_search_text(self, note_id: UUID, search_text: str) -> None:
        """Alleen de zoektekst; revisie en `updated_at` blijven gelijk."""
        ...


class EquityIntelligence:
    def __init__(self, store: _EquityIntelligenceStore) -> None:
        self._store = store

    def notes(self, security_id: UUID) -> list[NoteSummary]:
        return self._store.notes(security_id)

    def note(self, security_id: UUID, note_id: UUID) -> Note:
        """Een notitie van een ander effect geeft niet-gevonden."""
        found = self._store.note(security_id, note_id)
        if found is None:
            raise NoteNotFoundError
        return found

    def create_note(
        self,
        security_id: UUID,
        note: PreparedNote,
        now: datetime,
        citations: Mapping[SourceReference, UUID | None] | None = None,
    ) -> Note:
        """Leg de notitie vast met revisie 1, in de transactie van de aanroeper, met per
        bronverwijzing het citaat dat Application bij Evidence vastlegde (documentketen 2b)."""
        created = Note(
            id=uuid4(),
            security_id=security_id,
            title=note.title,
            content=note.content,
            schema_version=NOTE_SCHEMA_VERSION,
            revision=1,
            created_at=now,
            updated_at=now,
        )
        self._store.add_note(created, note.search_text)
        self._store.add_note_citations(created.id, tuple((citations or {}).items()))
        return created

    def note_citations(
        self, security_id: UUID, note_id: UUID
    ) -> dict[SourceReference, UUID | None]:
        """Per bronverwijzing van deze notitie sinds documentketen 2b het citaat-ID, None als
        er geen tekst stond; een verwijzing van vóór 2b staat er niet in."""
        self.note(security_id, note_id)
        return self._store.note_citations(note_id)

    def new_references(
        self, security_id: UUID, note_id: UUID, expected_revision: int, note: PreparedNote
    ) -> tuple[SourceReference, ...]:
        """De bronverwijzingen van `note` die niet in de opgeslagen revisie staan.

        Een andere opgeslagen revisie geeft NoteRevisionConflictError; een verwijzing die al
        in de opgeslagen revisie stond, blijft toegestaan, ook als het document weg is.
        """
        stored = self.note(security_id, note_id)
        if stored.revision != expected_revision:
            raise NoteRevisionConflictError(stored.revision)
        known = set(note_references(stored))
        return tuple(r for r in note.references if r not in known)

    def update_note(  # noqa: PLR0913, PLR0917 — revisie en citaten blijven expliciet
        self,
        security_id: UUID,
        note_id: UUID,
        expected_revision: int,
        note: PreparedNote,
        now: datetime,
        citations: Mapping[SourceReference, UUID | None] | None = None,
    ) -> Note:
        """Vervang de inhoud en verhoog de revisie met 1, ook bij ongewijzigde inhoud; een
        nieuwe bronverwijzing krijgt haar citaat (`create_note`).

        Twee gelijktijdige wijzigingen op dezelfde revisie: de tweede wacht op de rij en ziet
        daarna een andere revisie, dus precies één slaagt.
        """
        updated = self._store.update_note(security_id, note_id, expected_revision, note, now)
        if updated is None:
            self._refuse(security_id, note_id)
        self._store.keep_note_citations(note_id, note.references)
        self._store.add_note_citations(note_id, tuple((citations or {}).items()))
        return updated

    def delete_note(self, security_id: UUID, note_id: UUID, expected_revision: int) -> None:
        """Verwijder definitief, alleen bij de verwachte revisie."""
        if not self._store.delete_note(security_id, note_id, expected_revision):
            self._refuse(security_id, note_id)

    def delete_security_notes(self, security_id: UUID) -> None:
        """Verwijder alle notities van dit effect, in de transactie van de aanroeper; deel van
        het verwijderen van een heel dossier."""
        self._store.delete_security_notes(security_id)

    def search_notes(self, security_id: UUID, raw_term: str) -> NoteSearch:
        """Zoek in titel en tekst van de notities van dit effect; alleen lezen."""
        return self._store.search_notes(security_id, note_term(raw_term), NOTE_HIT_LIMIT)

    def rebuild_search_text(self) -> SearchRebuild:
        """Leid de zoektekst van elke notitie opnieuw af uit de inhoud, in de transactie van
        de aanroeper. Inhoud die de huidige controle weigert, geeft InvalidNoteError met het
        ID van de notitie; dan wijzigt de aanroeper niets."""
        notes = self._store.lock_contents()
        changed = 0
        for note_id, content, stored in notes:
            try:
                search_text = _content.check_content(content).search_text
            except InvalidNoteError as error:
                raise InvalidNoteError(f"Notitie {note_id}: {error}") from None
            if search_text != stored:
                self._store.set_search_text(note_id, search_text)
                changed += 1
        return SearchRebuild(len(notes), changed)

    def _refuse(self, security_id: UUID, note_id: UUID) -> NoReturn:
        raise NoteRevisionConflictError(self.note(security_id, note_id).revision)

    def recommend(  # noqa: PLR0913 — gecontroleerde bronnen en melding buiten de agentinvoer
        self,
        run_id: UUID,
        advice: AanbevelingInput,
        now: datetime,
        onderbouwing: tuple[Onderbouwingsregel, ...] = (),
        aannames: tuple[DragendeAanname, ...] = (),
        *,
        documentmelding: str | None = None,
        citaten: dict[UUID, Adviescitaat] | None = None,
    ) -> Aanbeveling:
        """Leg de aanbeveling onveranderlijk vast. `onderbouwing` is de gecontroleerde
        onderbouwing uit `check_onderbouwing` (dezelfde velden, teksten en bronnen) met per
        bron het citaat dat Evidence vastlegde."""
        if not 1 <= len(advice.dragende_aannames) <= 3:
            raise ValueError("Geef één tot drie dragende aannames")
        check_aanbevelingsteksten(advice)
        verwacht = check_onderbouwing(advice.onderbouwing)
        if tuple((d.veld, d.tekst, d.bronnen, d.datum, d.drempel) for d in verwacht) != tuple(
            (
                r.veld,
                r.tekst,
                tuple(Bronverwijzing(b.document_id, b.positie) for b in r.bronnen),
                r.datum,
                r.drempel,
            )
            for r in onderbouwing
        ):
            raise InvalidOnderbouwingError("De bronnen horen niet bij deze onderbouwing")
        verwacht_aannames = tuple(
            a for a in advice.dragende_aannames if isinstance(a, AannameInput)
        )
        if tuple(
            (
                a.aanname,
                a.anker,
                a.bereik,
                a.tegenbewijs,
                a.omslagvoorwaarde,
                tuple(Bronverwijzing(b.document_id, b.positie) for b in a.bronnen),
            )
            for a in aannames
        ) != tuple(
            (a.aanname, a.anker, a.bereik, a.tegenbewijs, a.omslagvoorwaarde, a.bronnen)
            for a in verwacht_aannames
        ):
            raise InvalidOnderbouwingError("De citaten horen niet bij de aannames")
        record = Aanbeveling(
            advice.uitkomst,
            advice.these,
            aannames or tuple(a for a in advice.dragende_aannames if isinstance(a, str)),
            advice.tegenbewijs,
            advice.auteur,
            uuid4(),
            now,
            onderbouwing,
            documentmelding,
        )
        self._store.add_recommendation(run_id, record, citaten or {})
        return record

    def decide(self, run_id: UUID, decision: BeslissingInput, now: datetime) -> Beslissing:
        if (
            not decision.reden.strip()
            or "\x00" in decision.reden
            or any(category(c) == "Cs" for c in decision.reden)
        ):
            raise ValueError("Geef een geldige reden voor de beslissing")
        record = Beslissing(
            decision.keuze,
            decision.reden,
            decision.aanbeveling_id,
            uuid4(),
            now,
        )
        self._store.add_decision(run_id, record)
        return record

    def adviesversie(self, run_id: UUID, advies_id: UUID | None) -> Adviesversie | None:
        return self._store.adviesversie(run_id, advies_id)

    def recommendations(self, run_id: UUID) -> tuple[Aanbeveling, ...]:
        return self._store.recommendations(run_id)

    def decisions(self, run_id: UUID) -> tuple[Beslissing, ...]:
        return self._store.decisions(run_id)

    def latest_outcomes(self, run_ids: tuple[UUID, ...]) -> dict[UUID, Uitkomst]:
        return self._store.latest_outcomes(run_ids)

    def latest_choices(self, run_ids: tuple[UUID, ...]) -> dict[UUID, Keuze]:
        return self._store.latest_choices(run_ids)

    def delete_analysis_records(self, security_id: UUID) -> None:
        self._store.delete_analysis_records(security_id)

    def citing_runs(self, citation_ids: tuple[UUID, ...]) -> dict[UUID, UUID]:
        """Per citaat de run van de aanbeveling die het citeert; een ongeciteerd ontbreekt."""
        return self._store.citing_runs(citation_ids)

    def delete_analyses(self, security_id: UUID, run_ids: tuple[UUID, ...]) -> tuple[UUID, ...]:
        """Wis aanbevelingen en beslissingen van deze runs van het aandeel, na de runs te
        vergrendelen; geeft de citaat-ID's van de gewiste aanbevelingen. De commit faalt zolang
        een van die runs of citaten nog bestaat (migratie 0031)."""
        return self._store.delete_analyses(security_id, run_ids)
