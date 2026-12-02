# Bouwverslag — PDF-test in de twee testomgevingen

## Herstel in deze stap

De rode controle kwam uit `test_pdf_toont_drie_adviesonderbouwingen_op_pagina1`:
de laag-1-omgeving heeft geen `pdftotext`. De nieuwe test ging wel uit van de
beschikbaarheid van dit hulpmiddel. De bestaande vijf PDF-uitleesgevallen in hetzelfde
bestand gebruiken hiervoor al `pytest.mark.skipif`.

De nieuwe test heeft nu dezelfde voorwaarde en dezelfde reden. Wanneer `pdftotext`
ontbreekt, wordt zij als overgeslagen gemeld. In de bestaande testimage is
`poppler-utils` geïnstalleerd en worden beide gevallen volledig uitgevoerd.
De assertions op `ADVIES · O`, de volledige kwaliteit-, kans- en risicotoelichtingen
op pagina 1 en beide argumenten op pagina 3 zijn behouden.

| Eis | Waarom deze behouden blijft | Bewijs van deze stap |
|---|---|---|
| Resultaat 2: inhoudelijke onderbouwing in de echte PDF | Alleen de omgevingsvoorwaarde van de test verandert. Dezelfde PDF wordt gerenderd en met `pdftotext` gelezen zodra het hulpmiddel beschikbaar is. | Beide gevallen, volgend en afwijkend advies, zijn opnieuw uitgevoerd in de testimage: **2 geslaagd**. Zij vinden alle drie volledige toelichtingen op pagina 1 en kans/risico op pagina 3. |
| Laag-1-controles kunnen draaien zonder PDF-hulpmiddel | Het bestaande patroon voor optionele lokale PDF-uitlezing geldt nu ook voor de twee nieuwe gevallen. | Het hele rapporttestbestand in de laag-1-omgeving: **8 geslaagd, 7 overgeslagen**, exit 0. De zeven zijn de vijf bestaande en twee nieuwe uitleesgevallen. |

De eerdere productwijzigingen voor R1-F1/R1-F2 en het PDF-pad zijn in deze stap
behouden. Er is geen productcode gewijzigd.

## Gewijzigde bestanden

- `backend/tests/test_rapport.py`: één bestaande `skipif`-voorwaarde overgenomen voor de nieuwe PDF-uitleestest.
- `project/aimm_todo.md` en dit verslag: uitvoeringsbewijs van deze stap.

## Uitvoering

Logs: [`artifacts/25-pdf-tooling/`](../../../../artifacts/25-pdf-tooling/).
Pythoncommando's zijn uitgevoerd vanuit `backend`; Docker en administratie vanuit
de worktree-root.

| Controle | Commando | Waargenomen resultaat en log |
|---|---|---|
| Reproductie vóór herstel | `uv run --locked pytest tests/test_rapport.py -q -k drie_adviesonderbouwingen` | Exit 1: **2 gefaald** op het ontbrekende `pdftotext`; `voor-herstel.log`. |
| Rapporttests zonder hulpmiddel | `uv run --locked pytest tests/test_rapport.py -q -rs` | Exit 0: **8 geslaagd, 7 overgeslagen**, met expliciete reden; `laag1-rapport.log`. |
| Werkelijke PDF-uitlezing | `docker compose run --build --rm test pytest -m 'not integration' -n 0 -p no:cacheprovider tests/test_rapport.py -k drie_adviesonderbouwingen -rP` | Exit 0: **2 geslaagd**; `pdf-image.log`. |
| Formatter | `uv run --locked ruff format --check tests/test_rapport.py` | Exit 0; `format.log`. |
| Lint | `uv run --locked ruff check tests/test_rapport.py` | Exit 0; `lint.log`. |
| Strikte typen | `uv run --locked mypy src tests/test_rapport.py` | Exit 0: **97 bronbestanden zonder typefouten**; `types.log`. |
| Administratie | `git diff --check`; `sha256sum .ai/features/25-aanbeveling-na-eerste-analyse/spec.md` | Exit 0; spec-SHA blijft `6ef9f53cba5d27adf9b5a2ccac8206afd37eac11b11f912c66ea4d03f270764d`; `administratie.log`. |

## Resterend bewijs

De volledige `sh scripts/check.sh`, de volledige integratiesuite en live-bronnen zijn
in deze stap niet uitgevoerd. De twee nieuwe PDF-gevallen zijn lokaal overgeslagen
en in de testimage daadwerkelijk uitgevoerd.
