"""Periode per document en open perioden uit de zoekruns, zonder database.

Risico: een document krijgt een periode die geen zoekrun ervoor vond, of een gevraagde
periode zonder document verdwijnt uit beeld.
"""

from datetime import UTC, date, datetime
from uuid import uuid4

from aimm.evidence.actualiteit import document_periods, open_periods, with_open_periods
from aimm.evidence.contracts import (
    Document,
    OpenPeriod,
    ReportCandidateResult,
    ReportPeriod,
    ReportSearch,
)

_NOW = datetime(2026, 12, 4, tzinfo=UTC)
_YEAR = ReportPeriod("boekjaar", "2024", date(2024, 1, 1), date(2024, 12, 31))


def _search(
    *candidates: ReportCandidateResult, periods: tuple[ReportPeriod, ...] = (_YEAR,)
) -> ReportSearch:
    return ReportSearch(
        uuid4(), uuid4(), "gereed", _NOW, "codex", periods, _NOW, None, None, None, candidates
    )


def _document() -> Document:
    return Document(
        uuid4(), uuid4(), "x.pdf", "application/pdf", 1, "a" * 64, _NOW, "jaarverslag", None
    )


def test_een_toegevoegd_document_dekt_de_gevraagde_periode() -> None:
    document = _document()
    search = _search(
        ReportCandidateResult("https://x/2024.pdf", "2024", "toegevoegd", None, document.id)
    )

    assert document_periods([search], [document]) == {document.id: (_YEAR,)}
    assert open_periods([search], [document]) == ()


def test_een_overgeslagen_of_ongevraagde_kandidaat_dekt_niets() -> None:
    document = _document()
    skipped = ReportCandidateResult("http://x/2024.pdf", "2024", "overgeslagen", "geen https-adres")
    unasked = ReportCandidateResult("https://x/2019.pdf", "2019", "toegevoegd", None, document.id)

    assert document_periods([_search(skipped)], [document]) == {}
    assert open_periods([_search(skipped)], [document]) == (OpenPeriod(_YEAR, skipped),)
    assert document_periods([_search(unasked)], [document]) == {}
    assert [o.period.label for o in open_periods([_search(unasked)], [document])] == ["2024"]


def test_een_ander_interval_met_hetzelfde_label_blijft_apart() -> None:
    document = _document()
    old = ReportPeriod("kwartaal", "2024-Q2", date(2024, 4, 1), date(2024, 6, 30))
    new = ReportPeriod("kwartaal", "2024-Q2", date(2024, 3, 25), date(2024, 6, 23))
    found = ReportCandidateResult("https://x/q2.pdf", "2024-Q2", "al aanwezig", None, document.id)
    first = _search(found, periods=(old,))

    assert open_periods([first, _search(periods=(new,))], [document]) == (OpenPeriod(new, found),)
    assert document_periods([first, _search(found, periods=(new,))], [document]) == {
        document.id: (new, old)
    }


def test_rapporten_zoeken_vraagt_een_open_periode_opnieuw() -> None:
    skipped = ReportCandidateResult("https://x/2024.pdf", "2024", "overgeslagen", "HTTP 403")

    assert with_open_periods((), [_search(skipped)], [_document()]) == ((_YEAR,), {"2024"})
    assert with_open_periods((_YEAR,), [_search(skipped)], [_document()]) == ((_YEAR,), {"2024"})
