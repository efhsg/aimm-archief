"""Verouderde documenten in Activiteit (bugfix ai-beurten-op-afroep-en-gemeten), zonder
database: een release leest niets meer vanzelf; "Documenten lezen" noemt hun aantal."""

from datetime import UTC, datetime
from types import SimpleNamespace
from typing import cast
from uuid import UUID, uuid4

import pytest

from aimm.application.activiteit import _lezen
from aimm.application.use_cases import Dossier
from aimm.evidence.contracts import Document, DocumentExtraction, FigureRun

_NOW = datetime(2026, 12, 14, tzinfo=UTC)


def _document(effect: UUID, name: str) -> Document:
    document_id = uuid4()
    extraction = DocumentExtraction(
        document_id, uuid4(), "gereed", "pdf", "1", 3, 0, None, _NOW, _NOW
    )
    run = FigureRun(uuid4(), document_id, "gereed", _NOW, "codex", _NOW, accepted=4)
    return Document(
        document_id,
        effect,
        name,
        "application/pdf",
        1,
        "0" * 64,
        _NOW,
        "jaarverslag",
        None,
        extraction=extraction,
        figures=run,
    )


def _dossier(outdated: tuple[UUID, ...]) -> Dossier:
    evidence = SimpleNamespace(
        outdated_figure_documents=lambda _: outdated,
        document_has_active_observations=lambda _: True,
        latest_figure_time=lambda _: None,
    )
    return cast(Dossier, SimpleNamespace(evidence=evidence))


@pytest.mark.parametrize("outdated", [2, 0])
def test_documenten_lezen_noemt_het_aantal_verouderde_documenten(outdated: int) -> None:
    effect = uuid4()
    documents = [_document(effect, "2024.pdf"), _document(effect, "2025.pdf")]
    before = _lezen(_dossier(()), effect, None, documents)

    taak = _lezen(_dossier(tuple(d.id for d in documents[:outdated])), effect, None, documents)

    assert before is not None and taak is not None
    if outdated:
        assert taak.status == "onvolledig" and taak.reden is not None
        assert taak.reden.startswith("2 document(en)")
        assert (taak.resultaat_id, taak.extractie) == (documents[0].id, False)
    else:
        assert taak == before
