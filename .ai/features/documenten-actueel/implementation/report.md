# Herstelverslag documenten-actueel — R3-F2

## Regel en herstel

R3-F2 betreft de beoordeelbare eis: alle door de zoekrun toegevoegde berichten
zijn de periodieke berichten van Ahold over 2026-Q1 t/m Q3. De proef controleerde
alleen aanwezigheid van die drie labels en liet extra toegevoegde perioden door.

De eindcontrole in `scripts/verify-ahold-keten-live.sh` toetst nu ook ieder resultaat
met `toegevoegd`: het label moet binnen die drie kwartalen vallen en een document-ID
hebben. De bestaande controles op ieder vereist kwartaal, tekstextractie,
`actueel` met Q3 en ongewijzigde kalender blijven actief. De productselectie
blijft intact: Resultaat 4 vraagt ook de open perioden van nu op.

De regressietest voert de werkelijke asserties uit de proef uit. De normale reeks
slaagt; extra jaarverslagen 2021/2025, een ouder kwartaal 2024-Q3, een volgend
kwartaal 2026-Q4 en een ontbrekend vereist kwartaal falen. Niet toegevoegde
kandidaten (`al aanwezig` en `overgeslagen`) veroorzaken geen onterechte afwijzing.
De bestaande drie toegangstests blijven slagen.

## Bestanden

- `scripts/verify-ahold-keten-live.sh`: volledige controle van toegevoegde perioden.
- `backend/tests/test_actualiteit_proeftoegang.py`: acht gerichte regressiegevallen.
- `project/aimm_todo.md`: voortgang met verwijzing naar dit verslag.
- Dit verslag: uitsluitend werk en waarnemingen van deze herstelstap.

## Controles

| Commando | Waarneming | Log |
|---|---|---|
| In `backend`: `uv run --locked pytest -q tests/test_actualiteit_proeftoegang.py` | Exit 0; 11 geslaagd. | `artifacts/documenten-r3-f2-tests.log` |
| In `backend`: `uv run --locked ruff check tests/test_actualiteit_proeftoegang.py` en `uv run --locked ruff format --check tests/test_actualiteit_proeftoegang.py` | Beide exit 0. | Terminal |
| In `backend`: `uv run --locked mypy src/aimm/evidence/contracts.py tests/test_actualiteit_proeftoegang.py` | Exit 0; geen fouten in twee bestanden. Een eerdere aanroep met alleen het testbestand vond de lokale module niet als getypeerde bron. | `artifacts/documenten-r3-f2-mypy.log` |
| `sh -n scripts/verify-ahold-keten-live.sh` en `git diff --check` | Exit 0. | Terminal |
| `sh scripts/verify-select.sh` | Exit 0; selecteert laag 1, integratiesuite en verify-f2.6 over het totale branchverschil. Laag 1 en integratiesuite zijn servercontroles; deze stap draait de gerichte tests. | `artifacts/documenten-r3-f2-selectie.log` |

De vastgezette spec is ongewijzigd (SHA-256
`10525bcacc531c9ec0ebfaa938c3d77743d6fb75a27de7d05a731eb4c7cfc12c`).
Live-uitvoering en de geselecteerde verify-controle volgen op de vastgelegde code.
