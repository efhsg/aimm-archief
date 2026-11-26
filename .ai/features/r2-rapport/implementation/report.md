# Bouwverslag R2 — Rapport zoals de skill

Analyse heeft nu de knop **Rapport**. Die downloadt het vijfpagina-rapport van een v5-run met de
nieuwste onderbouwde aanbeveling. Een aanbeveling kan een onderbouwing krijgen. Elke bron daarvan
wordt in Evidence onveranderlijk vastgelegd als citaat.

Gebouwd vanuit `199f48e96b7581083c6517979a74d04cec64b70a`. Het bevroren
[specbestand](../spec.md) had SHA-256
`39b2c3795762aa7722343992fd2523e9062d70c53803c6f70f3de9938a36c9af`. Bron:
`/projects/aim/aandeel-report-handoff`, export 3.57.2. Uit dat pakket staat niets in Git.

## Resultaten en bewijs

| Resultaat | Uitvoering en waargenomen bewijs |
|---|---|
| 1 · Renderer | `aimm/report/` is geport uit `report7_pdf.render`, `report7.validate` en vijf draw-functies. Elk bestand noemt in zijn kop het bronbestand en versie 3.57.2. Inter en NimbusSans zijn vervangen door Liberation Sans; DejaVu blijft. Beide komen uit de backendimage (`fonts-liberation`, `fonts-dejavu-core` in `docker/backend.Dockerfile`). De module rekent niet na. Ze importeert alleen reportlab en de eigen module. Ongebruikte skilllayouts (`cash_shift` en `sensitivity`) zijn niet overgenomen. Twee nieuwe import-linter-contracten bewaken de grens: de rapportmodule kent geen andere AIMM-module of infrastructuur, en alleen Application importeert haar. `lint-imports` gaf 15 contracten behouden, 0 gebroken. |
| 2 · Onderbouwing | `check_onderbouwing` in Equity Intelligence accepteert alleen kwaliteitsoordeel, risico, kans en volgmoment. Elk veld heeft 1–300 tekens niet-lege tekst en minstens één bron. `positie` moet een geheel getal vanaf 1 zijn. Weglaten en `{}` gelden als afwezig. `aanbeveling_vastleggen` toetst elke bron via `Evidence.passage` en roept daarna `Evidence.cite` aan, in dezelfde transactie als de aanbeveling. `cite` vergrendelt het document gedeeld en weigert een ingetrokken document of een extractie die niet `gereed` is. Eén `INSERT … SELECT` legt tekst, vindplaats (`pagina n` of `passage n`) en de extractierun als revisie vast in `evidence.citations` (migratie 0029). `aimm_app` mag daar alleen lezen en toevoegen. De aanbeveling bewaart per bron document, positie en citaat-ID in de nieuwe kolom `onderbouwing` (jsonb). `document_referenced` telt citaten mee, dus `delete_document` trekt een geciteerd document in. `evidence.delete_dossier` wist de citaten bij dossierverwijdering. De CLI weigert ook onbekende velden op het hoogste niveau. Bewijs: `test_onderbouwing_integration.py` (zie hieronder). |
| 3 · Adapter | `application/rapport_schema.py` (`schema8`) is het enige pad naar schema 8. Waarden komen uit de run (rekenversie 5) en uit het snapshot met `snapshot_id` van de run. Adviesvelden volgen de nieuwste aanbeveling. De positie is ‘onbekend’. P. 1 toont advies (O) naast modelzone (M), koers- en adviesdatum en bij afwijking de these als reden. Daarnaast per gevoeligheid de aanname, de gewogen IRR en de zone, met ‘andere zone’ alleen bij twee verschillende ingevulde labels. Een gevoeligheid zonder label toont status en reden met ‘geen zoneomslag’. Het netto uitkeringsrendement komt uit `uitkeringsrendement.totaal`, met dividend, netto inkoop, periode en grondslag. Een negatieve netto inkoop houdt haar teken en wordt niet gestapeld. Bij gelijke normen en een positieve K(q) toont de zonebalk één grens met twee zones. Op de grens hoort de koers bij KOPEN. Een maat die niet bruikbaar is, toont alleen status en redenen; ontbreken die, dan ‘[ontbreekt: veld]’. Lacunes tonen ‘[ontbreekt: …]’. P. 3 benoemt omslagpunten als ‘modelzone KOPEN/HOUDEN ≥ x×’. P. 5 toont de opgeslagen `statistics` (lege p10/p90 en `limitation`), `modelverdeling.gewogen_irr` en de kolom ‘gewicht verliesscenario’s’. Ook staan daar alle bronnen: snapshotherkomst, aannamebestand en citaten met vindplaats, revisie en publicatiedatum of ‘publicatiedatum onbekend’. Bewijs: 9 kerntests in `test_rapport.py`. |
| 4 · Download | `GET /api/v1/securities/{id}/analyses/{run_id}/rapport.pdf` gebruikt de toegang en effect-/runcontrole van de analyseroutes. `rapport.rapport_pdf` leest in één korte transactie en rendert daarbuiten. 409 zonder PDF volgt bij: rekenversie lager dan 5, geen aanbeveling, geen onderbouwing in de nieuwste aanbeveling, onvolledige invoer of tekstoverloop. **Rapport** in Analyse toont bij een fout ‘Geen rapport: ’ met de oorzaak uit `detail`. De OpenAPI-typen zijn opnieuw gegenereerd. In een browser is dit niet bekeken. |

**Integratietests** (`tests/test_onderbouwing_integration.py`, `tests/test_rapport_integration.py`):

- Exit 1 zonder nieuw advies bij elk van deze gevallen: onbekend veld (in en naast de onderbouwing), lege tekst, lege bronlijst, 301 tekens, getal als tekst of document-ID, positie 0, 2.0 of "2", onbekend document, document van een ander effect, ontbrekende passage.
- Een these van 2.000 tekens zonder onderbouwing slaagt; `{}` ook.
- Na een herextractie met andere tekst leest Evidence de oorspronkelijke tekst, vindplaats en revisie.
- Een herextractie die tijdens het vastleggen commit, geeft een citaat met tekst en vindplaats van precies de revisie die het noemt.
- Verwijderen met alleen een adviesverwijzing geeft 200, een intrekmoment, een leesbaar bestand en ongewijzigde bestandsnaam en brontype.
- De overlapproef van waarnemingen (`_race`) is hergebruikt. Opslag eerst geeft een advies en een ingetrokken document. Wissen eerst laat het vastleggen falen, zonder citaat.
- Download: 401, drie keer 404 zonder PDF, 409 ‘geen aanbeveling’, 409 ‘geen onderbouwing’ (ook na een ouder onderbouwd advies, met `{}` en met weglaten), 409 bij overloop van een lange these, 200 met een PDF van vijf pagina’s en 409 bij rekenversie 4.
- Twee downloads zijn bytegelijk. Tijdens het lezen is `getaddrinfo` geblokkeerd. De runrij is bytegelijk en de aantallen aanbevelingen, citaten en runs blijven gelijk.
- `pdftotext` vindt op p. 1 de F/M/O-legenda en ‘positie onbekend’, en op p. 5 ‘passage 2’ en ‘publicatiedatum onbekend’.

**Meetbare acceptatie 4 (twee renders).** `twee_renders.py` rendert in de testimage dezelfde
invoer twee keer. Per pagina is de `pdftotext`-uitvoer gelijk en is de PNG van `pdftoppm -r 72`
gelijk. Log: `twee-renders.log`.

| Pagina | Tekst gelijk | Pixels gelijk (72 dpi) |
|---|---|---|
| 1–5 | ja | ja |

De renderer zet `invariant=1`. Elk tekstvak dat te groot is of buiten de pagina valt, geeft een
weigering (`tekst te lang`, `tekst buiten pagina`) en dus 409. De proefpagina's
(normaal en geblokkeerd) zijn als PNG bekeken: tekst overlapt niet.

## Acceptatiescript

`sh scripts/verify-ahold-keten-live.sh --acceptatie` gaat na de R1-herstel-run door met deze stappen:

1. Het maakt een run met een derde gevoeligheid, ‘Lagere verkoopwaardering’: verkoop op H tegen 80% van P0 in elk scenario.
2. Het voegt in de API-container twee proefdocumenten toe:
   - een HTML-publicatie via een proef-`WebSource`, met `article:published_time` 24 november 2026;
   - een upload zonder URL en zonder datum.
3. Het leest beide documenten uit.
4. Het legt een KOPEN-advies vast met één bron, en daarna een HOUDEN-advies met de publicatie en de upload als bronnen.
5. Het legt een waarneming vast en maakt daarna een later snapshot.
6. Het downloadt het rapport en toetst p. 1, p. 3 en p. 5 met `pdftotext`. Daarna meldt het de run-URL.

Het script is live niet gedraaid. Wel gedraaid: `sh -n` gaf exit 0.

## Bestanden en controles

- **Nieuw**: `backend/src/aimm/report/` (10 bestanden), `application/rapport.py`, `application/rapport_schema.py`, migratie `0029_onderbouwing.py`, `tests/rapport_fixture.py`, `tests/test_rapport.py`, `tests/test_onderbouwing_integration.py` en `tests/test_rapport_integration.py`.
- **Gewijzigd in de backend**: Evidence (`contracts`, `api`, `adapters/postgres`), Equity Intelligence (`contracts`, `api`, `adapters/postgres`), Application (`analysis_decisions`, `cli`, `http`), `pyproject.toml` en `uv.lock` (reportlab 4.5.1), `docker/backend.Dockerfile`.
- **Gewijzigd in de frontend**: `security-analyses.tsx`, `api-client.ts`, `generated/`.
- **Overig gewijzigd**: `ARCHITECTURE.md` (module Rapport), `scripts/verify-ahold-keten-live.sh`, `test_runopslag_integration.py` (`onderbouwing: []` in de verwachte aanbeveling), `test_security_delete_integration.py` (citaat in de dossierproef).

| Opdracht | Uitkomst en log in `artifacts/r2-rapport/` |
|---|---|
| `sh scripts/check.sh` | Exit 0, `LAAG 1 GESLAAGD`, 580 geslaagd. `check-2.log` |
| `docker compose run --build --rm -T test pytest -o addopts= -q -m integration` met `test_onderbouwing_integration`, `test_rapport_integration`, `test_security_delete_integration`, `test_runopslag_integration`, `test_migrations`, `test_waarneming_integration` en `test_document_delete_integration` | Exit 0, 53 geslaagd. `pytest-integratie-3.log` |
| `twee_renders.py` in de testimage | 5 pagina’s, tekst en pixels gelijk. `twee-renders.log` |
| `sh -n scripts/verify-ahold-keten-live.sh` | Exit 0 |

De eerste integratieronde (`pytest-integratie.log`) faalde op twee punten. De verwachte aantallen
documenten in de nieuwe test waren fout. De dossierproef had geen citaat. Beide tests zijn
aangepast en de herhaling slaagde.

## Open

- **Acceptatiescript**: de live acceptatie met `--acceptatie` is niet gedraaid. Ook onbekend: of het latere snapshot in de echte keten ‘netto-omzet 2025’ met de proefwaarneming overneemt of als conflict laat staan.
- **Browser**: Analyse met de knop **Rapport** is niet bekeken op 375 en 1280 px.
- **Ontbrekende gegevens**: AIMM heeft geen sector, koersbereik over 12 maanden, sectorgenoten, omzetblootstelling of controlepunten. Het rapport toont daarvoor ‘[ontbreekt: …]’.
- **Getoonde aanname**: bij een gevoeligheid toont het rapport de naam plus de gewijzigde invoersleutels (bijvoorbeeld ‘scenarios’), niet de gewijzigde waarde.
