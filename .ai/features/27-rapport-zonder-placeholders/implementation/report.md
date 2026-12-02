# Bouwverslag — Nederlandse rendementslabels op pagina 5

Deze stap maakt de overige ondersteunde rendementssoorten leesbaar in
`backend/src/aimm/application/rapport_schema.py`. Het bestaande label voor
`capm_required` blijft ‘Vereist rendement’. De drie nieuwe vertalingen staan in
dezelfde mapping; de rest van het schema en de renderer verandert niet.
Productcommit: `061bdef`.

## Gewijzigd resultaat en uitvoeringsbewijs

| Opgeslagen soort | Label op p. 5 | Percentage in de PDF-proef | Markering |
|---|---|---|---|
| `capm_required` | Vereist rendement [7] [8] | 7,0% | open |
| `ytm` | Rendement tot aflossing [7] [8] | 2,5% | gesloten |
| `cashflow_expected` | Verwacht kasrendement [7] [8] | 4,5% | gesloten |
| `scenario_irr` | Scenariorendement [7] [8] | 6,5% | gesloten |

Een afzonderlijke PDF-proef voert alle vier soorten samen door `schema8` en
`render`. De uitgelezen zes pagina's bevatten alle vier volledige Nederlandse
labels op p. 5, inclusief de bronverwijzingen. Beide bronnen staan ook in het
bronregister. De interne sleutels staan niet in de PDF-tekst.

De proef vergelijkt het volledige schema met de productcode vóór deze stap:
alleen de drie nieuwe weergavelabels verschillen. De opgeslagen percentages,
bronregistratie, F/M/O-labels en de overige inhoud zijn gelijk. Ook de posities en
alle tekeninstellingen van de punten zijn vóór en na gelijk, op zowel het
kladcanvas als de echte pagina. Het CAPM-punt blijft open; de andere drie blijven
gesloten. De analyse-invoer blijft gelijk na beide renderingen.

PDF-SHA-256: `1d4fcede1099462da794f664b80cc7c75ac9460ec343318b2eb7b842c4c7a346`.
SHA-256 van de ongewijzigde proefrun:
`636cf19a2865db95cfa82cb4df17b5d6f22119c825a8a9348be4fe6f0cbc49cd`.

Er zijn geen teksttests aan de suite toegevoegd en geen bestaande tests gewijzigd.

## Controles

Alle bewijsbestanden staan onder
`artifacts/27-rapport-zonder-placeholders/rendementslabels/`.

| Controle | Commando | Waargenomen resultaat |
|---|---|---|
| Gerichte PDF-proef | `PYTHONPATH=backend/tests uv run --locked --project backend python artifacts/27-rapport-zonder-placeholders/rendementslabels/pdf-proef.py` | Exit 0; vier labels, percentages, bronnen, markeringen en ongewijzigde invoer gecontroleerd. `pdf-proef.log`, `vier-rendementslabels.pdf`, `vier-rendementslabels.txt`. |
| Bestaande rapporttests | `PATH="$PWD/artifacts/27-rapport-zonder-placeholders/rendementslabels/bin:$PATH" uv run --locked --project backend pytest backend/tests/test_rapport.py -q --basetemp=artifacts/27-rapport-zonder-placeholders/rendementslabels/pdf-tests` | Exit 0; **14 geslaagd**. `pytest.log`. |
| Lint | Vanuit `backend`: `uv run --locked ruff check src/aimm/application/rapport_schema.py` | Exit 0; `ruff.log`. |
| Formatteringscontrole | Vanuit `backend`: `uv run --locked ruff format --check src/aimm/application/rapport_schema.py` | Exit 0; `format.log`. |
| Typen | Vanuit `backend`: `uv run --locked mypy` | Exit 0; 214 bestanden zonder fouten. `mypy.log`. |
| Diff en dossier | `git diff --check`; `sha256sum` op de geselecteerde spec en het design | Exit 0; beide hashes gelijk aan het bevroren manifest. |

De tekstextractie draait in een wegwerpcontainer van de API-image van de eigen
worktree, zonder databaseverbinding. De werkinstantie `aimm-dev` is niet gebruikt.
Er is geen live-keten opnieuw gestart. De volledige controles voor deze versie
blijven bij de server; hun uitslag is nog niet ontvangen.

## Gewijzigde bestanden en open proef

- `backend/src/aimm/application/rapport_schema.py`: Nederlandse weergavemapping voor de vier ondersteunde rendementssoorten.
- Dit verslag; de bestaande voortgangsregel verwijst hier al naar.

De proef op de oorspronkelijke run **`74e843ff` blijft open**. Die run ontbrak bij
de eerdere zoekproef in de gebonden omgeving. Deze stap heeft haar niet opnieuw
opgezocht en claimt geen bewijs op die oorspronkelijke run. De gerichte PDF-proef
vervangt die open controle niet.
