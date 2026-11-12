"""Inhoud van een notitie (F2.2), zonder database: validatie, zoektekst en bronverwijzingen.

Risico's: inhoud die de editor niet kan laden of PostgreSQL niet kan opslaan (een 500), een
bronverwijzing die tekst in de zoektekst lekt, en woorden die door opmaak worden gesplitst.
De fixture is de JSON die de geconfigureerde editor oplevert (`getJSON` met het schema van
`frontend/src/components/note-editor.tsx`), met alle toegestane nodes en marks, ook marks op
een bronverwijzing en een harde regelovergang (Vet over een selectie die ze bevat).
"""

import copy
from typing import Any
from uuid import UUID

import pytest

from aimm.equity_intelligence.api import prepare_note
from aimm.equity_intelligence.contracts import InvalidNoteError, NoteInput, SourceReference

_DOCUMENT = "0b7c1c1e-6c0a-4d0e-9a51-2f9a4f0d8e11"


def _text(value: str, *marks: str) -> dict[str, Any]:
    node: dict[str, Any] = {"type": "text", "text": value}
    if marks:
        node["marks"] = [{"type": m} for m in marks]
    return node


def _paragraph(*content: dict[str, Any]) -> dict[str, Any]:
    return {"type": "paragraph", "content": list(content)} if content else {"type": "paragraph"}


EDITOR_FIXTURE: dict[str, Any] = {
    "type": "doc",
    "content": [
        {"type": "heading", "attrs": {"level": 2}, "content": [_text("Voorlopig antwoord")]},
        _paragraph(_text("Ik onderzoek de "), _text("marge", "bold"), _text(".")),
        _paragraph(),
        {"type": "heading", "attrs": {"level": 3}, "content": [_text("Detail", "italic")]},
        {
            "type": "bulletList",
            "content": [
                {"type": "listItem", "content": [_paragraph(_text("Prijsdruk"))]},
                {"type": "listItem", "content": [_paragraph(_text("Kosten", "bold", "italic"))]},
            ],
        },
        {
            "type": "orderedList",
            "attrs": {"start": 1, "type": None},
            "content": [
                {
                    "type": "listItem",
                    "content": [
                        _paragraph(
                            _text("Zie "),
                            {
                                "type": "sourceReference",
                                "attrs": {"documentId": _DOCUMENT, "position": 3},
                                "marks": [{"type": "bold"}],
                            },
                        )
                    ],
                }
            ],
        },
        {
            "type": "blockquote",
            "content": [
                _paragraph(
                    _text("eerste"),
                    {"type": "hardBreak", "marks": [{"type": "italic"}]},
                    _text("tweede"),
                )
            ],
        },
    ],
}


def test_de_editorfixture_is_geldig_met_zoektekst_en_bronverwijzing() -> None:
    prepared = prepare_note(NoteInput("  Kan Ahold zijn marge behouden?  ", EDITOR_FIXTURE))

    assert prepared.title == "Kan Ahold zijn marge behouden?"
    assert prepared.content == EDITOR_FIXTURE
    assert prepared.references == (SourceReference(UUID(_DOCUMENT), 3),)
    assert prepared.search_text == (
        "Voorlopig antwoord\nIk onderzoek de marge.\nDetail\nPrijsdruk\nKosten\nZie \n"
        "eerste\ntweede"
    )


def test_de_extractor_voegt_opmaak_samen_en_maakt_regels_per_blok() -> None:
    content = {
        "type": "doc",
        "content": [
            _paragraph(_text("be", "bold"), _text("lasting")),
            {"type": "heading", "attrs": {"level": 2}, "content": [_text("Kop")]},
            {
                "type": "bulletList",
                "content": [
                    {"type": "listItem", "content": [_paragraph(_text("een"))]},
                    {"type": "listItem", "content": [_paragraph(_text("twee"))]},
                ],
            },
        ],
    }

    text = prepare_note(NoteInput("t", content)).search_text

    assert text.split("\n")[0] == "belasting"
    assert text.split("\n")[1:] == ["Kop", "een", "twee"]


def test_een_bronverwijzing_levert_geen_tekst() -> None:
    reference = {"type": "sourceReference", "attrs": {"documentId": _DOCUMENT, "position": 7}}
    content = {"type": "doc", "content": [_paragraph(reference)]}

    prepared = prepare_note(NoteInput("t", content))

    assert prepared.search_text == ""
    for leaked in (_DOCUMENT, "sourceReference", "documentId", "7", "p."):
        assert leaked not in prepared.search_text


def _with(path: list[int | str], value: object) -> dict[str, Any]:
    """De fixture met op `path` een andere waarde."""
    content = copy.deepcopy(EDITOR_FIXTURE)
    target: Any = content
    for key in path[:-1]:
        target = target[key]
    target[path[-1]] = value
    return content


def _nested(depth: int) -> dict[str, Any]:
    """Citaten in citaten: `doc` is niveau 1, de tekst niveau `depth`."""
    node: dict[str, Any] = _paragraph(_text("diep"))
    for _ in range(depth - 3):
        node = {"type": "blockquote", "content": [node]}
    return {"type": "doc", "content": [node]}


_HEADING: list[int | str] = ["content", 0]
_BOLD: list[int | str] = ["content", 1, "content", 1]
_REFERENCE: list[int | str] = ["content", 5, "content", 0, "content", 0, "content", 1]


@pytest.mark.parametrize(
    ("content", "reason"),
    [
        (_with(["content", 2, "type"], "image"), "niet toegestaan"),
        (_with([*_BOLD, "marks"], [{"type": "underline"}]), "niet toegestaan"),
        (_with([*_BOLD, "marks"], [{"type": "bold", "attrs": {"x": 1}}]), "ongeldig"),
        (_with([*_BOLD, "marks"], [{"type": ["bold"]}]), "niet toegestaan"),
        (_with([*_BOLD, "marks"], [{"type": {"bold": 1}}]), "niet toegestaan"),
        (_with([*_REFERENCE, "marks"], [{"type": "link"}]), "niet toegestaan"),
        (_with([*_REFERENCE, "content"], []), "onbekende velden"),
        (_with([*_HEADING, "attrs"], {"level": 1}), "niveau 2 of 3"),
        (_with([*_HEADING, "attrs"], {"level": 2, "textAlign": "left"}), "niveau 2 of 3"),
        (_with([*_HEADING, "id"], "x"), "onbekende velden"),
        (_with(["content", 2, "attrs"], {"dir": "rtl"}), "geen attributen"),
        (_with([*_REFERENCE, "attrs"], {"documentId": "geen-uuid", "position": 1}), "UUID"),
        (_with([*_REFERENCE, "attrs"], {"documentId": _DOCUMENT, "position": 0}), "vanaf 1"),
        (_with([*_REFERENCE, "attrs"], {"documentId": _DOCUMENT, "position": True}), "vanaf 1"),
        (_with([*_REFERENCE, "attrs"], {"documentId": _DOCUMENT}), "precies"),
        (
            _with([*_REFERENCE, "attrs"], {"documentId": _DOCUMENT, "position": 1, "url": "x"}),
            "precies",
        ),
        (_with(["content", 4, "content", 0], _paragraph(_text("los"))), "plek"),
        (_with([*_BOLD, "text"], "ma\x00rge"), "NUL-teken"),
        (_with([*_BOLD, "text"], "\ud800"), "Unicode"),
        (_nested(21), "dieper genest dan 20"),
        (
            {"type": "doc", "content": [_paragraph(_text("x" * 1_000_000))]},
            "groter dan 1 MB",
        ),
        ([], "geen object"),
    ],
)
def test_ongeldige_inhoud_geeft_een_fout_met_reden(content: object, reason: str) -> None:
    with pytest.raises(InvalidNoteError, match=reason):
        prepare_note(NoteInput("Titel", content))


def test_nesting_tot_en_met_20_niveaus_is_geldig() -> None:
    prepare_note(NoteInput("Titel", _nested(20)))


@pytest.mark.parametrize(
    ("title", "reason"),
    [("   ", "leeg"), ("x" * 201, "langer dan 200"), ("ti\x00tel", "NUL-teken")],
)
def test_ongeldige_titel_geeft_een_fout_met_reden(title: str, reason: str) -> None:
    with pytest.raises(InvalidNoteError, match=reason):
        prepare_note(NoteInput(title, EDITOR_FIXTURE))


def test_een_titel_van_200_tekens_na_trimmen_is_geldig() -> None:
    assert prepare_note(NoteInput(f" {'x' * 200} ", EDITOR_FIXTURE)).title == "x" * 200
