"""Rapport: tekent het vijfpagina-aandelenrapport uit een voorbereide schema-8-invoer; past de
kasbuffer of de kasbrugverklaring niet op p. 4, dan volgen na p. 5 vervolgpagina's.

Geport uit aandeel 3.57.2: report7_pdf.py (render). Alleen geometrie, weergaveafronding en
tekstopmaak; geen berekening, database of netwerk.
Publieke API: Rapportinvoer, schema8, volgmoment, ReportError en render.
"""

import io
from collections.abc import Callable
from typing import Any

from aimm.report import audit, company, cover, price_quality, sensitivity, source_check, valuation
from aimm.report.canvas import A4, Canvas, opmaakregels
from aimm.report.fonts import register_fonts
from aimm.report.invoer import Rapportanalyse, Rapportinvoer
from aimm.report.schema import schema8, volgmoment
from aimm.report.validate import PAGE_LAYOUTS, validate

__all__ = ["Rapportanalyse", "Rapportinvoer", "ReportError", "render", "schema8", "volgmoment"]


class ReportError(ValueError):
    """Geweigerde invoer of tekstoverloop; de melding is Nederlands en veilig te tonen."""


def render(data: dict[str, object]) -> bytes:
    """Valideer de invoer, teken vijf pagina's plus kasbuffervervolg en geef de PDF terug."""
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
    with opmaakregels(canvas) as regels:
        for number, draw in enumerate(pages, 1):
            canvas.setPageSize(A4)
            canvas.bookmarkPage("report-page-" + str(number))
            drawn.append(draw())
            canvas.showPage()
        # Vervangt de pypdf-controle van de skill: p. 1 tekent altijd de F/M/O-legenda.
        legend = drawn[0]
        if not isinstance(legend, str) or "feit" not in legend or "model" not in legend:
            raise ReportError("F/M/O-legenda ontbreekt")
        # AIMM: kasbufferrijen en kasbrugverklaring die niet op p. 4 passen, op vervolgpagina's
        # na p. 5.
        rest = drawn[3]
        extra = (
            0
            if not isinstance(rest, dict)
            else company.draw_buffer_pages(canvas, data, rest, len(pages) + 1)
        )
        # AIMM: past p. 5 niet, dan volgen doorlopende bronnen, oordelen en begrippen na het
        # kasbuffervervolg.
        if isinstance(drawn[4], dict):
            extra += audit.draw_vervolg(canvas, data, len(pages) + 1 + extra, drawn[4])
        if "sensitivity_page" in data:
            sensitivity.draw(canvas, data["sensitivity_page"])
            canvas.showPage()
            extra += 1
        if "source_check_page" in data:
            source_check.draw(canvas, data["source_check_page"])
            canvas.showPage()
            extra += 1
        # Opmaak weigert nooit: elke aanpassing staat als opmaakregel in de verantwoording.
        extra += audit.draw_opmaak(canvas, data, len(pages) + 1 + extra, list(regels))
        if canvas.getPageNumber() - 1 != len(PAGE_LAYOUTS) + extra:
            raise ReportError("Schema 8 vereist vijf pagina’s plus kasbuffervervolg")  # noqa: RUF001 — Nederlandse apostrof
    canvas.save()
    return bytes(buffer.getvalue())
