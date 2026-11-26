"""Rapport: tekent het vijfpagina-aandelenrapport uit een voorbereide schema-8-invoer.

Geport uit aandeel 3.57.2: report7_pdf.py (render). Alleen geometrie, weergaveafronding en
tekstopmaak; geen berekening, database of netwerk. Publieke API: ReportError en render.
"""

import io
from collections.abc import Callable
from typing import Any

from aimm.report import audit, company, cover, price_quality, valuation
from aimm.report.canvas import A4, Canvas
from aimm.report.fonts import register_fonts
from aimm.report.validate import PAGE_LAYOUTS, validate

__all__ = ["ReportError", "render"]


class ReportError(ValueError):
    """Geweigerde invoer of tekstoverloop; de melding is Nederlands en veilig te tonen."""


def render(data: dict[str, object]) -> bytes:
    """Valideer de invoer, teken vijf pagina's en geef de PDF-bytes terug."""
    try:
        return _render(data)
    except ReportError:
        raise
    except KeyError as exc:
        raise ReportError("Rapportinvoer mist veld: " + str(exc.args[0])) from exc
    except TypeError as exc:
        raise ReportError("Rapportinvoer heeft een ongeldig type: " + str(exc)) from exc
    except (IndexError, ZeroDivisionError, AttributeError) as exc:
        raise ReportError("Rapportinvoer ongeldig: " + str(exc)) from exc
    except ValueError as exc:
        raise ReportError(str(exc)) from exc


def _render(data: dict[str, Any]) -> bytes:
    validate(data)
    register_fonts()
    buffer = io.BytesIO()
    canvas = Canvas(buffer, pagesize=A4, pageCompression=1, invariant=1)
    canvas.setTitle(data["company"] + " · aandelenrapport")
    canvas.setAuthor("AIMM")
    pages: tuple[Callable[[], object], ...] = (
        lambda: cover.draw(canvas, data, 5),
        lambda: price_quality.draw(canvas, data, 5),
        lambda: valuation.draw(canvas, data, 5),
        lambda: company.draw(canvas, data),
        lambda: audit.draw(canvas, data),
    )
    drawn = []
    for number, draw in enumerate(pages, 1):
        canvas.setPageSize(A4)
        canvas.bookmarkPage("report-page-" + str(number))
        drawn.append(draw())
        canvas.showPage()
    # Vervangt de pypdf-controle van de skill: p. 1 tekent altijd de F/M/O-legenda.
    legend = drawn[0]
    if not isinstance(legend, str) or "feit" not in legend or "model" not in legend:
        raise ReportError("F/M/O-legenda ontbreekt")
    if canvas.getPageNumber() - 1 != len(PAGE_LAYOUTS):
        raise ReportError("Schema 8 vereist exact vijf pagina’s")  # noqa: RUF001 — Nederlandse apostrof
    canvas.save()
    return bytes(buffer.getvalue())
