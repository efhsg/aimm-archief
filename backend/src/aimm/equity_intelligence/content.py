"""Inhoud van een notitie: validatie, zoektekst en bronverwijzingen (F2.2); puur, zonder opslag.

De backend controleert het Tiptap-document zelf, onafhankelijk van de editor. Toegestaan is
precies wat de geconfigureerde editor oplevert (`frontend/src/components/note-editor.tsx`):

- nodes `doc`, `paragraph`, `text`, `hardBreak`, `heading` (niveau 2 en 3), `bulletList`,
  `orderedList`, `listItem`, `blockquote` en `sourceReference`, met de inhoud die het
  editorschema toelaat (bijvoorbeeld een lijst bevat alleen lijstitems);
- marks `bold` en `italic`, zonder attributen, op elke inline node (`text`, `hardBreak` en
  `sourceReference`): de editor zet een mark op alles in de selectie;
- attributen: `level` bij een kop, `start` en `type` bij een genummerde lijst, en
  `documentId` (UUID) en `position` (geheel getal vanaf 1) bij een bronverwijzing.

De zoektekst volgt de leesvolgorde: tekst die door opmaak is gesplitst komt zonder spatie
samen, elk tekstblok (alinea of kop, ook in een lijstitem of citaat) is een eigen regel en
`hardBreak` is een regeleinde. Een leeg blok geeft geen regel. Nodenamen, attributen en
bronverwijzingen leveren geen tekst: het label van een bron komt van Evidence.
"""

import json
from dataclasses import dataclass, field
from typing import Any
from uuid import UUID

from aimm.equity_intelligence.contracts import (
    NOTE_CONTENT_MAX_BYTES,
    NOTE_MAX_DEPTH,
    NOTE_TITLE_MAX_LENGTH,
    InvalidNoteError,
    SourceReference,
)

_BLOCKS = frozenset({"paragraph", "heading", "blockquote", "bulletList", "orderedList"})
_INLINE = frozenset({"text", "hardBreak", "sourceReference"})
_TEXTBLOCKS = frozenset({"paragraph", "heading"})
# Toegestane kinderen per node; None is een blad. `listItem` begint met een alinea.
_CHILDREN: dict[str, frozenset[str] | None] = {
    "doc": _BLOCKS,
    "paragraph": _INLINE,
    "heading": _INLINE,
    "blockquote": _BLOCKS,
    "bulletList": frozenset({"listItem"}),
    "orderedList": frozenset({"listItem"}),
    "listItem": _BLOCKS,
    "text": None,
    "hardBreak": None,
    "sourceReference": None,
}
# Deze nodes hebben minstens één kind (`block+`, `listItem+` in het editorschema).
_NOT_EMPTY = frozenset({"doc", "blockquote", "bulletList", "orderedList", "listItem"})
_MARKS = frozenset({"bold", "italic"})
_HEADING_LEVELS = (2, 3)
_ORDERED_LIST_TYPE_MAX_LENGTH = 20
_POSITION_MAX = 2_147_483_647


def _is_int(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def check_text(value: str, what: str) -> None:
    """Geen NUL-teken (PostgreSQL kan het niet opslaan) en geldige Unicode."""
    if "\x00" in value:
        raise InvalidNoteError(f"{what} bevat een NUL-teken")
    try:
        value.encode("utf-8")
    except UnicodeEncodeError:
        raise InvalidNoteError(f"{what} bevat ongeldige Unicode") from None


def note_title(raw: str) -> str:
    title = raw.strip()
    check_text(title, "De titel")
    if not title:
        raise InvalidNoteError("De titel is leeg")
    if len(title) > NOTE_TITLE_MAX_LENGTH:
        raise InvalidNoteError(f"De titel is langer dan {NOTE_TITLE_MAX_LENGTH} tekens")
    return title


@dataclass(slots=True)
class _Reading:
    lines: list[str] = field(default_factory=list)
    references: dict[SourceReference, None] = field(default_factory=dict)


def _check_attrs(kind: str, node: dict[Any, Any]) -> SourceReference | None:
    """Controleert de attributen; geeft bij een bronverwijzing de verwijzing."""
    attrs = node.get("attrs", {})
    if not isinstance(attrs, dict):
        raise InvalidNoteError(f"De attributen van {kind} zijn geen object")
    keys = set(attrs)
    if kind == "heading":
        level = attrs.get("level")
        if keys != {"level"} or not _is_int(level) or level not in _HEADING_LEVELS:
            raise InvalidNoteError("Een kop heeft niveau 2 of 3")
    elif kind == "orderedList":
        start, list_type = attrs.get("start"), attrs.get("type")
        if not keys <= {"start", "type"}:
            raise InvalidNoteError("Een genummerde lijst heeft alleen de attributen start en type")
        if start is not None and (not _is_int(start) or abs(start) > _POSITION_MAX):
            raise InvalidNoteError("Het begin van een genummerde lijst is geen geheel getal")
        if list_type is not None:
            if not isinstance(list_type, str) or len(list_type) > _ORDERED_LIST_TYPE_MAX_LENGTH:
                raise InvalidNoteError("Het type van een genummerde lijst is ongeldig")
            check_text(list_type, "Het type van een genummerde lijst")
    elif kind == "sourceReference":
        return _reference(keys, attrs)
    elif keys:
        raise InvalidNoteError(f"{kind} heeft geen attributen")
    return None


def _reference(keys: set[Any], attrs: dict[Any, Any]) -> SourceReference:
    if keys != {"documentId", "position"}:
        raise InvalidNoteError("Een bronverwijzing heeft precies documentId en position")
    document_id, position = attrs["documentId"], attrs["position"]
    try:
        parsed = UUID(document_id) if isinstance(document_id, str) else None
    except ValueError:
        parsed = None
    if parsed is None or str(parsed) != document_id.lower():
        raise InvalidNoteError("De documentId van een bronverwijzing is geen UUID")
    if not _is_int(position) or not 1 <= position <= _POSITION_MAX:
        raise InvalidNoteError("De positie van een bronverwijzing is een geheel getal vanaf 1")
    return SourceReference(parsed, position)


def _check_marks(node: dict[Any, Any]) -> None:
    marks = node.get("marks", [])
    if not isinstance(marks, list):
        raise InvalidNoteError("De marks van tekst zijn geen lijst")
    seen: set[str] = set()
    for mark in marks:
        if not isinstance(mark, dict) or not set(mark) <= {"type", "attrs"}:
            raise InvalidNoteError("Een mark is ongeldig")
        kind = mark.get("type")
        if not isinstance(kind, str) or kind not in _MARKS:
            raise InvalidNoteError(f"Mark {kind!r} is niet toegestaan")
        if mark.get("attrs", {}) != {} or kind in seen:
            raise InvalidNoteError(f"Mark {kind} is ongeldig")
        seen.add(kind)


def _check_fields(kind: str, node: dict[Any, Any]) -> None:
    """Alleen bekende velden; een inline node mag marks hebben, een blok inhoud."""
    if kind == "text":
        extra = {"text", "marks"}
    elif kind in _INLINE:
        extra = {"attrs", "marks"}
    else:
        extra = {"attrs", "content"}
    if not set(node) <= {"type"} | extra:
        raise InvalidNoteError(f"Node {kind} heeft onbekende velden")
    if kind in _INLINE:
        _check_marks(node)


def _inline_text(node: dict[Any, Any], kind: str) -> str:
    if kind == "text":
        value = node.get("text")
        if not isinstance(value, str) or not value:
            raise InvalidNoteError("Een tekstnode heeft lege of geen tekst")
        check_text(value, "De tekst")
        return value
    return "\n" if kind == "hardBreak" else ""


def _read_node(node: object, depth: int, allowed: frozenset[str], reading: _Reading) -> str:
    """Controleert één node met zijn kinderen; geeft de tekst van een inline node."""
    if depth > NOTE_MAX_DEPTH:
        raise InvalidNoteError(f"De inhoud is dieper genest dan {NOTE_MAX_DEPTH} niveaus")
    if not isinstance(node, dict):
        raise InvalidNoteError("Een node is geen object")
    kind = node.get("type")
    if not isinstance(kind, str) or kind not in _CHILDREN:
        raise InvalidNoteError(f"Node {kind!r} is niet toegestaan")
    if kind not in allowed:
        raise InvalidNoteError(f"Node {kind} staat op een plek waar dat niet mag")
    _check_fields(kind, node)
    reference = _check_attrs(kind, node)
    if reference is not None:
        reading.references[reference] = None
    children_allowed = _CHILDREN[kind]
    if children_allowed is None:  # een inline blad; `content` is hierboven al geweigerd
        return _inline_text(node, kind)
    children = node.get("content", [])
    if not isinstance(children, list):
        raise InvalidNoteError(f"De inhoud van {kind} is geen lijst")
    if kind in _NOT_EMPTY and not children:
        raise InvalidNoteError(f"Node {kind} is leeg")
    parts = [
        _read_node(
            child,
            depth + 1,
            frozenset({"paragraph"}) if kind == "listItem" and index == 0 else children_allowed,
            reading,
        )
        for index, child in enumerate(children)
    ]
    if kind in _TEXTBLOCKS:
        line = "".join(parts)
        if line.strip():
            reading.lines.append(line)
    return ""


def _read(content: object) -> _Reading:
    reading = _Reading()
    _read_node(content, 1, frozenset({"doc"}), reading)
    return reading


@dataclass(frozen=True, slots=True)
class CheckedContent:
    content: dict[str, object]
    search_text: str
    references: tuple[SourceReference, ...]


def check_content(content: object) -> CheckedContent:
    """De gecontroleerde inhoud met zoektekst en bronverwijzingen; ongeldig geeft
    InvalidNoteError met de reden."""
    reading = _read(content)
    if not isinstance(content, dict):  # al gecontroleerd; voor de typecontrole
        raise InvalidNoteError("De inhoud is geen object")
    size = len(json.dumps(content, ensure_ascii=False, separators=(",", ":")).encode())
    if size > NOTE_CONTENT_MAX_BYTES:
        raise InvalidNoteError("De inhoud is groter dan 1 MB")
    return CheckedContent(content, "\n".join(reading.lines), tuple(reading.references))


def source_references(content: object) -> tuple[SourceReference, ...]:
    """De bronverwijzingen van geldige inhoud, in leesvolgorde, elk één keer."""
    return tuple(_read(content).references)
