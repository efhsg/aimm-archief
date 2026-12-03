# AIMM — Implementatieverslag

Een korte sectie per handmatige release (`merge-deploy`, `finalize-changes`). Taakstatus staat in de
[todo](aimm_todo.md). Eerdere secties: [fase 1](aimm_implementation_report_phase1.md) en
[fase 2 tot en met 2 december 2026](aimm_implementation_report_phase2.md).

## Merge en deploy refactor/pdftekst-tests-weg (3 december 2026)

Vijf PDF-teksttests (13 gevallen) die in geen enkele controle draaiden, zijn weg; laag 1 draait
zonder `pdftotext` en de integratiesuite alleen `-m integration`. Review R1-F1 behield de bronregel
voor dividend na de koersdatum als test zonder PDF-tekst. Laag 1 na de merge met `main`: 16 geslaagd,
0 overgeslagen.

Merge-commit `7311c1d`, `artifacts/release-20261203T201014Z.log`.

DEPLOY GESLAAGD: aimm-dev op 7311c1d.
