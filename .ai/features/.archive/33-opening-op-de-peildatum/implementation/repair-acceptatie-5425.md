# Herstelverslag acceptatietest #5425 — rapport geweigerd

## Oorzaak

**Rapport maken** op Ahold-analyse nr. 2 (run `1b62b8f7…`, acceptatieomgeving) gaf HTTP 409 met "Het bedrijf: inhoud
past niet op pagina; kort inhoudelijk in." Ik heb dat read-only nagemeten in de acceptatiecontainer, met
`schema8` en `render` op de opgeslagen run zonder iets op te slaan. In `backend/src/aimm/report/company.py`
overschrijdt het kasblok van p. 4 de grens:

- de verklaring van de kasbrug (`kasbrugtoets.redenen`, status `afwijkend`) is 2.022 tekens, 183,6 pt hoog;
- het kasblok wordt daardoor 391,6 pt en begint op 404,3 pt: 795,9 > 784;
- het blok "Bronnen per boekjaar" eronder had daarna ook geen ruimte meer.

De drie gedateerde broncontroleregels van spec 33 stonden op de slotpagina en waren niet de oorzaak.

## Herstel

De kleinste opmaakwijziging, met de bestaande vervolgpagina's na p. 5 (`draw_buffer_pages`):

- `company.draw` meet het kasblok met de volledige verklaring plus "Bronnen per boekjaar"
  (`_source_rows(..., measure=True)`);
- past dat niet boven 784 pt, dan toont p. 4 het resultaat en "Verklaring kasbrug: zie het vervolg na p. 5";
- de volledige verklaring staat dan op een vervolgpagina na eventuele kasbuffervervolgpagina's, met dezelfde kop
  en paginanummering (`_vervolg_kop`, `_vervolg_voet`).

Er valt geen tekst weg, en opgeslagen analyse en financiële uitvoer blijven ongewijzigd.

## Bewijs

| Controle | Uitkomst |
|---|---|
| Opgeslagen Ahold-analyse nr. 2, oude code | `ReportError`: "inhoud past niet op pagina" |
| Dezelfde analyse met de nieuwe `company.py` (read-only geladen in de container) | PDF van 8 pagina's; broncontrole `EODHD · per 30 sep 2026` drie keer |
| `uv run --locked ruff check .`, `ruff format`, `mypy` (218), `lint-imports` (15) | exit 0 |

Regressiecontrole: `backend/tests/test_rapport.py::test_lange_kasbrugverklaring_gaat_naar_vervolg_en_broncontrole_dateert_opening`.
De test volgt de normale rapportketen (`schema8` → `render`) met een opgeslagen v12-run uit de testprovider, drie
posten uit de openingsdatum en een kasbrugverklaring langer dan 2.022 tekens. Verwacht: drie broncontroleregels die
eindigen op " · per 30 sep 2026", en een PDF met meer pagina's dan dezelfde run met een korte verklaring. De oude
code weigerde hier met `ReportError`. Pytest is niet lokaal gedraaid.
