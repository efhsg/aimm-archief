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

## Herstel na review R1

| Bevinding | Waarom de eis nu geldt | Bewijs |
|---|---|---|
| R1-F1 · geblokkeerde EV/EBITDA-run | `maat()` bundelt de opgeslagen redenen: een reden die op meerdere scenariopaden terugkomt (`rol: reden`) staat één keer, met de paden erachter (‘alle scenario's’). Er valt geen reden weg. De scenariotabel op p. 1 toont in haar smalle vak alleen de status; de redenen staan bij de gewogen IRR. Een punt in een reden wordt niet meer in een komma veranderd. | `test_geblokkeerde_ev_ebitda_run_geeft_vijf_paginas_met_status_zonder_getallen`: een door de rekenkern berekende run (EV/EBITDA-verkoop, EBITDA nul op elk pad, ONVOLDOENDE BASIS) geeft vijf pagina's zonder getallen voor K(q), IRR en positielimiet. Bekeken als PNG (`e1.png`). Overloop blijft 409: `test_tekstoverloop_en_ontbrekend_citaat_geven_een_weigering`. |
| R1-F2 · aanname bij de zoneomslag | `_aanname` vergelijkt de `wijzigingen` van een gevoeligheid met de centrale invoer van de run. Elk afwijkend blad staat er met zijn opgeslagen waarde, één keer per waarde. Bij een gewijzigde verkoopaanname staat P0 erbij: ‘verkoop €27,66 per aandeel, bij P0 €34,58’. | `test_gewijzigde_verkoopwaardering_staat_met_bedrag_en_p0_bij_de_gevoeligheid`; `q 20,0%` in `test_gevoeligheid_telt_alleen_als_omslag_bij_een_ander_zonelabel`. |
| R1-F3 · omzet en EBIT | De sleutel van een snapshotbron bevat nu ook de vindplaats (`source_path`). Elke historische rij op p. 4 draagt de bronnen van omzet én EBIT. Alle bronnen van een waarde tellen, niet alleen de eerste. | `test_omzet_en_ebit_uit_een_filing_houden_elk_hun_vindplaats` (ook: dezelfde vindplaats blijft één bron). |
| R1-F4 · herkomst van P0 | De slotkoers telt als bron van P0 als haar waarde P0 is en de koersdatum gelijk is aan de datum van de waarde of van een bronwaarde (`SnapshotSource.on_date`, de handelsdatum). | `test_p0_volgt_de_slotkoers_van_het_runsnapshot_ook_bij_een_latere_peildatum` (ook: een andere koers valt terug op het aannamebestand). |
| R1-F5 · kasstroom nul zonder historie | Een scenariograaf op p. 2 heeft alleen eindwaarden op H nodig. Zonder snapshothistorie tekent de renderer de vier punten en zet ‘Historie: [ontbreekt: kerncijfers] in het snapshot.’ waar de historie hoort. Nul blijft nul. | `test_kasstroompaden_van_nul_blijven_zonder_snapshothistorie` (ook: zonder pad in de run de lacune). Bekeken als PNG (`z2.png`). |
| R1-F6 · ontbrekende `peildatum.dag` | `_koersdatum` geeft een ValueError met de oorzaak. `rapport_pdf` zet daarnaast elke KeyError, IndexError of TypeError uit schema 8 om in een weigering (409) met de oorzaak. | `test_onvolledige_run_geeft_een_weigering_met_oorzaak`. |
| R1-F7 · later snapshot en adviesdatums | Het script legt een waarneming en een keuze vast voor de documentwaarde van netto-omzet 2025, en maakt dan een snapshot op de dag van de proef (`date -u +%F`). Het toetst dat dit snapshot in koers, omzetwaarde en omzetbron (`document` tegenover geen `document`) verschilt van het runsnapshot. Het oudere advies loopt door de echte use-case met een vaste tijd (21 november 2026). Het nieuwste krijgt de tijd van nu. P. 1 moet ‘koers ‹koersdatum› · advies ‹nieuwste datum›’ tonen, niet de oudere datum. | `sh -n` exit 0. Live niet gedraaid. |
| R1-F8 · omslagpunt op p. 3 | De R2-proefrun krijgt een `waarderingsbasis` (maatstaf 2,6 per aandeel op H, netto brug nul per scenario). De controle eist `Omslagpunten: modelzone KOPEN/HOUDEN vanaf x×` en weigert ‘Geen omslagpunt’. P. 1 controleert ook de volledige omslagregel (aanname, IRR, zone) en de blokkaderegel. `pdftotext -raw` houdt een alinea aaneen naast een andere kolom. | `test_omslagpunt_op_p3_benoemt_alleen_de_modelzone`; script: `sh -n` exit 0. |
| R1-F9 · deeloordelen | De samenvatting op p. 4 noemt ‘Deeloordelen: [ontbreekt: deeloordelen]’. | `test_lacunes_worden_benoemd`; `pdftotext` van p. 4. |
| R1-F10 · foutweergave | **Rapport** toont een fout met de gedeelde `LoadError` (`role="alert"`, ‘Opnieuw proberen’ start de download opnieuw), met ‘Geen rapport: ’ en de oorzaak uit de 409. | `tsc` en `eslint` in `check.sh`. Niet in een browser bekeken. |

| Opdracht (herstel) | Uitkomst en log in `artifacts/r2-rapport/` |
|---|---|
| `uv run --locked pytest tests/test_rapport.py` | 15 geslaagd |
| `sh scripts/check.sh` | Exit 0, `LAAG 1 GESLAAGD`, 586 geslaagd. `check-3.log` |
| `docker compose run --build --rm -T test pytest -o addopts= -q -m integration tests/test_rapport_integration.py` | Exit 0, 1 geslaagd. `pytest-integratie-4.log` |
| `twee_renders.py` in de testimage (na de rendererwijziging) | 5 pagina's, tekst en pixels gelijk. `twee-renders-2.log` |
| `sh -n scripts/verify-ahold-keten-live.sh` | Exit 0 |

De volledige integratiesuite heb ik niet zelf gedraaid; dat doet de server in de lus.

## Herstel na review R2

Dit herstel vervangt twee mechanismen uit het vorige herstel: de P0-bron van R1-F4 en de
bronnen per historische rij van R1-F3.

| Bevinding | Waarom de eis nu geldt | Bewijs |
|---|---|---|
| R2-F1 · afgeronde eigenvermogenskosten | Het script leest het aannamebestand en de opgeslagen scenario's met `parse_float=Decimal` en schrijft elke Decimal terug met precies zijn cijfers. De derde gevoeligheid krijgt dus de centrale scenario's, met alleen een andere verkoopaanname. Na de run leest het script uit `analytics.runs` de centrale scenario's en de gevoeligheid. Het eist dat elk afwijkend blad onder `verkoopaanname` valt. P. 1 toetst de volledige regel: ‘verkoop ‹80% van P0› per aandeel, bij P0 ‹P0›’, gewogen IRR en zone. | Omzetting los getoetst: `0.081234567890123456789`, `31122.000000000004` en `1E-7` komen exact terug. `sh -n` exit 0. Live niet gedraaid (zie Open). |
| R2-F2 · acht bronmarkeringen op p. 4 | De kopregel van het groeiblok toont geen bronreeks meer. De noot koppelt per boekjaar: ‘Bronnen omzet / EBIT: 2022 [3] / [10] · …’. Harde spaties houden een jaar op één regel. Het renderblok is ongewijzigd. | `test_vier_boekjaren_met_eigen_vindplaatsen_geven_vijf_paginas`: vier boekjaren, elk met een eigen ESEF-vindplaats voor omzet en EBIT. Elk jaar wijst naar zijn eigen twee vindplaatsen en de PDF heeft vijf pagina's. `test_omzet_en_ebit_uit_een_filing_houden_elk_hun_vindplaats` leest nu de noot. P. 4 bekeken als PNG (`vier-boekjaren-p4.png`, uit `vier_boekjaren.py`). |
| R2-F3 · P0-bron | `_p0_bronnen` volgt `herkomst.p0` van de run. Met een `verwijzing` is de bron de snapshotwaarde waarnaar de run verwijst, ook bij een latere snapshotpeildatum. Zonder verwijzing is de bron de analistinvoer, ook als een slotkoers hetzelfde bedrag heeft. Een verwijzing buiten het runsnapshot geeft ValueError (409). | `test_p0_volgt_de_vastgelegde_herkomst`: een handmatige P0 van 100 naast een slotkoers van 100 op de handelsdatum geeft de analistbron. Een verwijzing naar de slotkoers in een snapshot met latere peildatum geeft die snapshotbron. |
| R2-F4 · `peildatum.dag` = `"onbekend"` | `getal` zet een ongeldig of niet-eindig getal om in ValueError. `_koersdatum` meldt ‘peildatum in de run is geen geldige datum’ met de opgeslagen waarde. `rapport_pdf` zet ook een ArithmeticError om in een weigering. | HTTP: `test_rapport_integration.py` zet in PostgreSQL `waarden.peildatum.dag` op `"onbekend"`. Dat geeft 409, geen `%PDF` en de oorzaak in `detail`. Ook in `test_onvolledige_run_geeft_een_weigering_met_oorzaak`. |
| R2-F5 · keuze voor de documentwaarde | Het script legt de keuze vast met `origin` = de ID van de proefwaarneming, haar Evidence-oorsprong. Een andere documentwaarde voor dezelfde combinatie, zoals uit het Q4-bericht, maakt de keuze dus niet dubbelzinnig. Het script eist ook dat de omzet van het latere snapshot precies die oorsprong heeft. Daarnaast blijven koers, omzetwaarde en omzetbron getoetst tegen het runsnapshot. | `sh -n` exit 0. Live niet gedraaid. |

| Opdracht (herstel R2) | Uitkomst en log in `artifacts/r2-rapport/` |
|---|---|
| `uv run --locked pytest tests/test_rapport.py` | 16 geslaagd |
| `sh scripts/check.sh` | Exit 0, `LAAG 1 GESLAAGD`, 587 geslaagd. `check-5.log`. De eerste twee rondes faalden op opmaak (`check-4.log`) en op PLR0915 in de integratietest; beide zijn hersteld. |
| `docker compose run --build --rm -T test pytest -o addopts= -q -m integration tests/test_rapport_integration.py` | Exit 0, 1 geslaagd. `pytest-integratie-6.log` (eindcode) |
| `sh -n scripts/verify-ahold-keten-live.sh` | Exit 0 |
| `sh scripts/verify-ahold-keten-live.sh --acceptatie` | Exit 1 in stap 0: ‘commit eerst de werkboom; verify test de gecommitte HEAD’. `ahold-live.log` en `artifacts/verify-ahold-keten-live-20261126T014916Z.log`. De lus commit; ik heb niet zelf gecommit. |

## Herstel na review R3

Dit herstel vervangt de bronnoot van R2-F2. P. 4 heeft nu een eigen brontabel.

| Bevinding | Waarom de eis nu geldt | Bewijs |
|---|---|---|
| R3-F1 · zestien bronmarkeringen op p. 4 | Schema 8 geeft per getoond boekjaar een rij `source_rows` met alle bronnummers van de omzet en alle bronnummers van de EBIT. De renderer tekent die als tabel **F · Bronnen per boekjaar** (Boekjaar, Netto-omzet, EBIT) onder de onderste twee blokken. Die ruimte was leeg. Een cel mag meerdere regels beslaan. Past de tabel niet boven de voetlijn, dan volgt een weigering (409). Alleen de getoonde boekjaren krijgen EBIT-bronnummers. Op p. 5 noemt een snapshotbron niet meer per regel ‘snapshot ‹datum› · herkomst ‹status›’. De snapshotdatum staat al in de voetnoot. De status hoorde bij één waarde, terwijl een bron bij meerdere waarden kan horen. Bron, oorsprong, vindplaats en datum blijven staan. Zo passen 21 bronnen op p. 5 (onderkant van de inhoud 742, grens 755). | Download via HTTP (`_vier_boekjaren_in_de_download` in `test_rapport_integration.py`). Het snapshot van de run krijgt vier boekjaren waarin ESEF en EODHD omzet en EBIT bevestigen. De download geeft 200 en vijf pagina's. Op p. 4 staan de rijen 2022–2025. Elke markering wijst op p. 5 naar precies de ESEF- en EODHD-vindplaats van die waarde. Daarnaast `test_vier_boekjaren_met_esef_en_eodhd_geven_vijf_paginas`. P. 4 en p. 5 bekeken als PNG (`vier-boekjaren-p-4.png`, `vier-boekjaren-p-5.png`). |
| R3-F2 · Q4-bericht in het runsnapshot | Het script vergelijkt nu de concrete Evidence-herkomst van de omzet 2025: de lijst (bron, oorsprong, vindplaats). Een documentbron in het runsnapshot mag; het Q4-bericht kan de ESEF-omzet daar bevestigen. De proefwaarneming mag niet tussen de oorsprongen van het runsnapshot staan. In het latere snapshot is de proefwaarneming de enige bron. Koers en omzetwaarde moeten blijven verschillen. | `sh -n` exit 0. Live niet gedraaid (zie Open). |
| R3-F3 · `peildatum.dag` = `20.5` | `_koersdatum` toetst eerst dat jaar, maand en dag gehele getallen zijn. Pas daarna zet ze die om. Een fractie geeft ‘peildatum in de run is geen geldige datum’ en dus 409. | HTTP: `test_rapport_integration.py` zet `dag` op `"onbekend"` en op `"20.5"`. Beide geven 409, geen `%PDF` en de oorzaak in `detail`. Ook in `test_onvolledige_run_geeft_een_weigering_met_oorzaak`. |

| Opdracht (herstel R3) | Uitkomst en log in `artifacts/r2-rapport/` |
|---|---|
| `uv run --locked pytest -q tests/test_rapport.py` | 16 geslaagd |
| `docker compose run --build --rm -T test pytest -o addopts= -q -m integration tests/test_rapport_integration.py` | Exit 0, 1 geslaagd. `pytest-integratie-8.log`. De eerste ronde (`pytest-integratie-7.log`) faalde in de test zelf: `-raw` voegt de twee cellen van een rij samen. P. 4 wordt nu met `-layout` gelezen. |
| `sh scripts/check.sh` | Exit 0, `LAAG 1 GESLAAGD`, 587 geslaagd. `check-6.log` |
| `twee_renders.py` in de testimage (na de rendererwijziging) | 5 pagina's, tekst en pixels gelijk. `twee-renders-3.log` |
| `sh -n scripts/verify-ahold-keten-live.sh` | Exit 0 |
| `sh scripts/verify-ahold-keten-live.sh --acceptatie` | Niet gedraaid. Het herstel is niet gecommit en het script test alleen de gecommitte HEAD. Ik commit niet zelf; dat doet de lus. |

## Herstel na review R4

Dit herstel vervangt de bronnenlijst van p. 5 uit R3-F1 en de datumcontrole van R3-F3.

| Bevinding | Waarom de eis nu geldt | Bewijs |
|---|---|---|
| R4-F1 · bronnenlijst op p. 5 loopt over | P. 5 noemt een gedeelde herkomst één keer: ‘ESEF · ‹filing-ID›’, ‘EODHD · ‹levering›’ of ‘Aannamebestand · analistinvoer bij de run’. Daaronder staat per bronmarkering de eigen vindplaats en de datum, of ‘publicatiedatum onbekend’. Het filing-ID dat Evidence vóór een ESEF-vindplaats zet, staat alleen in de kop. Een herkomst met meerdere markeringen loopt over de volle breedte; elke regel begint met haar markering. Losse bronnen, zoals citaten, blijven in twee kolommen met hun link. Het register (`sources7`) en de markeringen op p. 1–4 zijn ongewijzigd. Past de lijst niet, dan blijft het een weigering (409). | Download via HTTP (`_vier_boekjaren_in_de_download`). De proefwaarden hebben nu de vorm van Evidence: ‘‹filing-ID› ifrs-full:Revenue ‹periode›’ en ‘Financials.Income_Statement.yearly.‹datum›.totalRevenue’ met een leverings-UUID. De download geeft 200 en vijf pagina's. Geen twee woordvakken overlappen meer dan een halve punt (`pdftotext -bbox`, alle pagina's). Elke markering van p. 4 leidt op p. 5 naar de herkomst, vindplaats en datum van die waarde. Met de oude code gaf dezelfde test 409 ‘inhoud past niet op pagina’ (`pytest-integratie-rood-f1.log`). Daarnaast `test_vier_boekjaren_met_esef_en_eodhd_geven_vijf_paginas`, ook met een weigering bij een te lange lijst. P. 4 en p. 5 van de download bekeken als PNG (`r4-download-p4.png`, `r4-download-p5.png`). |
| R4-F2 · `peildatum.dag` = `20.0000000000000001` | `_koersdatum` toetst jaar, maand en dag als Decimal, op de opgeslagen precisie. Pas een geheel getal wordt een datumdeel. Er is geen omzetting naar `float` meer vóór de controle. | HTTP: `test_rapport_integration.py` zet `dag` op `"onbekend"`, `"20.5"`, het getal `20.0000000000000001` en dezelfde waarde als tekst. Elk geeft 409, geen `%PDF` en de oorzaak in `detail`. Daarna staat de opgeslagen dag terug: 200, dezelfde bytes als vóór de proef, een ongewijzigde runrij en ‘koers 21 nov 2026’ op p. 1. Met de oude code gaf het getal 200 met een PDF (`pytest-integratie-rood-f2.log`). Ook in `test_onvolledige_run_geeft_een_weigering_met_oorzaak`. |

Gemeten ruimte op p. 5 (onderkant van de inhoud, grens 755): 727 in de download met vier
boekjaren, 750 in de kerntest. Vóór het herstel was de lijst 359 punten hoog, nu 245.

| Opdracht (herstel R4) | Uitkomst en log in `artifacts/r2-rapport/` |
|---|---|
| `uv run --locked pytest -q tests/test_rapport.py` | 16 geslaagd |
| `docker compose run --build --rm -T test pytest -o addopts= -q -m integration tests/test_rapport_integration.py` | Exit 0, 1 geslaagd. `pytest-integratie-11.log` |
| Dezelfde test met de oude `rapport_schema.py` en `audit.py` | Exit 1, twee keer: 409 bij vier boekjaren en 200 bij `20.0000000000000001`. `pytest-integratie-rood-f1.log`, `pytest-integratie-rood-f2.log` |
| `sh scripts/check.sh` | Exit 0, `LAAG 1 GESLAAGD`, 587 geslaagd. `check-8.log` |
| `twee_renders.py` in de testimage (na de rendererwijziging) | 5 pagina's, tekst en pixels gelijk. `twee-renders-5.log` |
| `sh -n scripts/verify-ahold-keten-live.sh` | Exit 0 |
| `sh scripts/verify-ahold-keten-live.sh --acceptatie` | Niet gedraaid. `git status --short` toont gewijzigde bestanden en het script test alleen de gecommitte HEAD. Ik commit niet zelf; dat doet de lus. |

## Herstel na review R5

Dit herstel vervangt de bronnenlijst van p. 5 uit R4-F1.

| Bevinding | Waarom de eis nu geldt | Bewijs |
|---|---|---|
| R5-F1 · p. 5 loopt over met de bronset van de proef | P. 5 toont een gedeeld padsegment één keer. Elke bronsoort (ESEF, EODHD, Aannamebestand) is één alinea over de volle breedte, met elke herkomst één keer in vet. Binnen een herkomst staan de markeringen met dezelfde datum en hetzelfde begin of hetzelfde slot van de vindplaats bij elkaar. Wat ze delen staat één keer, met ‘…’ op de plek van het eigen stuk: `ifrs-full:… 2024-12-30T00:00:00/2025-12-29T00:00:00 · 31 dec 2025: [9] Revenue; [20] ProfitLossFromOperatingActivities`. Het gedeelde met het eigen stuk op de plek van ‘…’ is de volledige vindplaats; er valt geen teken weg. Naast de kop staat ‘… = het eigen stuk achter elke markering’. Een markering zonder gedeeld segment houdt haar hele vindplaats. Losse bronnen, zoals citaten, blijven in twee kolommen met hun link. Het register (`sources7`) en de markeringen op p. 1–4 zijn ongewijzigd. Past de lijst niet, dan blijft het een weigering (409). | Download via HTTP (`_ahold_proef_in_de_download` in `test_rapport_integration.py`): de Ahold-aannames (kopie in `tests/fixtures/ahold-aannames.json`) met P0 €34,58 als analistinvoer en de proefinvoer van het acceptatiescript (uitkeringen, drie gevoeligheden, waarderingsbasis), vier boekjaren met ESEF en EODHD voor omzet en EBIT, een ouder advies en een nieuwste advies met twee citaten. Met de oude code gaf deze proef 409 ‘Het rapport past niet: Verantwoording: inhoud past niet op pagina bij 8,5 pt.’ (`pytest-integratie-rood-r5.log`). Nu: 200, vijf pagina's, geen twee woordvakken die elkaar meer dan een halve punt overlappen en geen woord buiten het afdrukgebied (`pdftotext -bbox`, alle pagina's). De test leest de 21 bronnen van p. 5 terug: de zestien markeringen van p. 4 leiden elk naar de herkomst, de volledige vindplaats en de datum van hun waarde; de drie bronnen uit het aannamebestand en beide citaten (passage 1 en 2) staan er ook. Overloop blijft 409 (lange these, zelfde test; te lange lijst in `test_vier_boekjaren_met_esef_en_eodhd_geven_vijf_paginas`). Kerntests: die test en `test_zonder_gedeeld_padsegment_blijft_elke_vindplaats_heel`. P. 1 en p. 5 van de download bekeken als PNG (`r5-http-p1.png`, `r5-http-p5.png`). |

Gemeten ruimte op p. 5 (onderkant van de inhoud, grens 755 pt), met `r5_meet.py` op dezelfde
aannames en bronnen als de HTTP-proef:

| Invoer | Alternatieven | Risico's | Bronnen | Begrippen | Onderkant |
|---|---|---|---|---|---|
| Proef, 21 bronnen, oude code | 132,4 | 98,8 | 245,0 | 90,2 | 750,4 (reviewer: 763,6) |
| Proef, 21 bronnen, nu | 132,4 | 98,8 | 164,6 | 90,2 | 670,0 |
| Proef met drie alternatieven erbij, 22 bronnen | 231,4 | 98,8 | 164,6 | 90,2 | 769,0: weigering |
| Nagebootst volledig snapshot, 37 bronnen | 132,4 | 98,8 | 256,4 | 90,2 | 761,8: weigering |

In de PDF van de HTTP-proef eindigt het laatste woord van Begrippen op 667,0 pt
(`pdftotext -bbox`). De lokale proef met 21 bronnen kwam met de oude code net onder de grens;
de reviewer mat met zijn invoer 763,6. Beide liggen binnen één regel van de grens.

| Opdracht (herstel R5) | Uitkomst en log in `artifacts/r2-rapport/` |
|---|---|
| `uv run --locked pytest -q tests/test_rapport.py` | 17 geslaagd |
| `docker compose run --build --rm -T test pytest -o addopts= -q -m integration tests/test_rapport_integration.py` | Exit 0, 1 geslaagd. `pytest-integratie-13.log` |
| Dezelfde test met de oude `rapport_schema.py` en `audit.py` | Exit 1: 409 bij de Ahold-proef. `pytest-integratie-rood-r5.log` |
| `sh scripts/check.sh` | Exit 0, `LAAG 1 GESLAAGD`, 588 geslaagd. `check-9.log` |
| `twee_renders.py` in de testimage (na de rendererwijziging) | 5 pagina's, tekst en pixels gelijk. `twee-renders-6.log` |
| `sh scripts/verify-ahold-keten-live.sh --acceptatie` op commit `a882ff8` (schone werkboom) | **Exit 1 in stap 20**: de download van de echte Ahold-run geeft 409 ‘Het rapport past niet: Verantwoording: tekst buiten pagina.’ Stap 0–19 slaagden. `ahold-live-4.log` en `artifacts/verify-ahold-keten-live-20261126T030445Z.log` |

### Liveproef: de echte bronset past niet op p. 5

De liveproef draaide op de gecommitte HEAD `a882ff8` in de acceptatieomgeving
`pm36-wt245-0e1407`. Die commit heb ik zelf gemaakt, omdat het script alleen een schone,
gecommitte werkboom test. De omgeving draait nog (`api` en `db`) met de proefdata; de
R2-run is `b7805b93-8eec-4615-9309-57be8408f138` van effect
`9f655f56-25fb-4704-8ae5-e310b74307db`.

De echte run heeft 48 bronnen, niet de 21 van de HTTP-proef: ESEF 19, EODHD 19, documenten 6,
aannamebestand 2 en citaten 2. De oorzaken: elk boekjaar staat in twee filings (het eigen jaar
en het vergelijkende jaar van de volgende filing), de omzethistorie op p. 2 telt zes
boekjaren, de vrije kasstroom komt uit vijf Q4-berichten en p. 4 toont negen feiten.
Gemeten met `r5_live_meet.py` op de uitgelezen rapportinvoer (`r5-live-invoer.pickle`):

| Blok op p. 5 | Hoogte | Onderkant |
|---|---|---|
| Alternatieven | 132,4 | 289,4 |
| Risico's en volgmomenten | 98,8 | 397,2 |
| Bronnen, 48 stuks, nieuwe notatie | 351,2 | 757,4 |
| Begrippen | 90,2 | past niet meer (grens 755) |

Voor de bronnen is ongeveer 250 pt beschikbaar; de lijst vraagt 351 pt. Er ontbreekt dus
ongeveer 100 pt, tien regels. P. 5 is de enige blokkade: met een ingekorte bronnenlijst
tekenen p. 1–4 van dezelfde run (`r5_live_rest.py`, alleen diagnose).

Verder inkorten met dezelfde regel lost dit niet op. Mijn schatting, niet gemeten: ook als
elk gedeeld segment over alle niveaus één keer staat, blijft de lijst rond 310 pt. De echte
run past dus alleen met minder bronmarkeringen of met meer ruimte op p. 5. Dat is een keuze
over de inhoud van het rapport; die heb ik niet gemaakt (zie Open).

Wel bewezen door deze liveproef, op de echte keten:

- De derde gevoeligheid wijzigt alleen de verkoopaanname: ‘ALLEEN VERKOOPAANNAME 8 bladeren
  anders, 352 gedeeld’ (R2-F1).
- Het latere snapshot verschilt in slotkoers, omzetwaarde en omzetbron van het runsnapshot;
  de keuze via de waarneming-ID werkt naast het Q4-bericht (R2-F5, R3-F2).
- Twee adviezen op verschillende dagen: 21 en 26 november 2026 (R1-F7).
- Netto uitkeringsrendement 6,36% in de run met uitgifte (R1-herstel).

Niet bewezen: de download van het echte rapport en de controles van p. 1, p. 3 en p. 5 in
stap 20 (omslagpunten op p. 3, datums en gevoeligheidsregels op p. 1). De eigenaarstest is
dus niet geslaagd.

Een eerdere start van dezelfde proef brak na drie seconden af: het proces overleefde het
einde van mijn opdracht niet. Het script had de acceptatieomgeving toen al geleegd
(`down --volumes`). Daarna weigerde het script, omdat het project geen containers meer had
(`ahold-live-3.log`). Ik heb `db` opnieuw gestart met `docker compose up -d --wait db`, de
toestand van vóór de proef, en de proef opnieuw gedraaid. Vóór de eerste start was de
database leeg (geen schema's), dus er is geen data verloren.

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

- **Echte Ahold-run past niet op p. 5 (blokkeert de eigenaarstest)**: de liveproef geeft 409 doordat 48 bronnen 351 pt vragen waar ongeveer 250 pt is (zie ‘Liveproef’ hierboven). De nagebootste HTTP-proef met 21 bronnen past wel, met 85 pt over. Nodig is een keuze: minder bronmarkeringen (bijvoorbeeld alleen de leidende bron per waarde, of geen markeringen bij de historiegrafieken op p. 2) of meer ruimte op p. 5. De spec en review R1-F3 vragen nu alle bronnen van een waarde.
- **Alternatieven naast de bronset**: met drie alternatieven erbij past ook de proef met 22 bronnen niet (769 pt bij grens 755). Dat geeft 409 met oorzaak, geen onjuiste PDF.
- **Acceptatieomgeving**: zij draait met de proefdata van de mislukte liveproef. De R2-run geeft daar 409; **Rapport** in Analyse toont dus de weigering.
- **Kopie van de Ahold-aannames**: `backend/tests/fixtures/ahold-aannames.json` is een kopie van `.ai/features/.archive/08-ahold-keten/ahold-aannames.json`, omdat de testimage alleen `backend/` bevat.
- **Rand op p. 4**: in de download staat ‘EBIT · EUR’ direct onder de rij EBIT-cijfers. De woordvakken raken elkaar (0,02 punt ertussen) en overlappen niet. Dit is niet gewijzigd.
- **Browser**: Analyse met de knop **Rapport** is niet bekeken op 375 en 1280 px.
- **Ontbrekende gegevens**: AIMM heeft geen sector, koersbereik over 12 maanden, sectorgenoten, omzetblootstelling of controlepunten. Het rapport toont daarvoor ‘[ontbreekt: …]’.

## Vervolg op a882ff8 — volledige Ahold-run

De vorige liveproef stopte in stap 20. Op dezelfde opgeslagen run
`b7805b93-8eec-4615-9309-57be8408f138` gaf de oorspronkelijke API opnieuw HTTP 409 met
“Het rapport past niet: Verantwoording: tekst buiten pagina.” De ongewijzigde invoer uit
`r5-live-invoer.pickle` reproduceerde de overloop bij Begrippen.

### Resultaat 3 en meetbare acceptatie 1 en 4

P. 5 volgt de gemeten onderkant van de kop. De vier oordelen staan met hun bronnen in twee
kolommen. Per rij telt de hoogte van de langste alinea. De begrippen gebruiken dezelfde
indeling. De gemeten voetnoot bepaalt hoeveel ruimte de vier secties samen hebben.
De brontekst en de lettergrootte van 8,5 pt zijn behouden.

| Sectie p. 5 | Vóór, van–tot (pt) | Herstel, van–tot (pt) |
|---|---:|---:|
| Alternatieven | 157,0–289,4 | 125,2–257,6 |
| Risico’s en volgmomenten | 298,4–397,2 | 264,6–318,2 |
| Bronnen | 406,2–757,4 | 325,2–676,4 |
| Begrippen | overloop | 683,4–770,6 |

De grens voor de secties ligt bij deze voetnoot op 816,8 pt. De volledige invoer laat
46,2 pt vrij. De proef met vier boekjaren, drie extra alternatieven en 22 bronnen eindigt
op 672,8 pt. De eerdere open punten over de ruimte op p. 5 zijn hiermee opgelost.

De eerste complete download liet op p. 1 overlappende EV/EBITDA-labels zien bij vergelijkbare
waarden. De voorpagina verdeelt de labels nu met de bestaande functie voor twee rijen en
verbindt een verschoven label met zijn punt. Ook toont p. 1 de kasstroomdefinitie uit het
rapportschema. De pagina had hiervoor ruimte onder Kansen en risico’s.

### Resultaat 4 en de twee adviescitaten

Op de oorspronkelijke acceptatiedatabase leverde de herstelde backend via de HTTP-route twee
keer dezelfde PDF van 112.576 bytes, identiek aan de render van de vastgelegde invoer. Alle
48 bronmarkeringen komen elk één keer voor in de bronnenlijst. Het risico op p. 1 en p. 5
verwijst naar [1] en [2]. [1] leidt naar `Proefpublicatie acceptatie R2.html`, passage 1,
24 nov 2026, revisie `cca482a8`. [2] leidt naar `proef-r2-notitie.txt`, passage 2,
‘publicatiedatum onbekend’, revisie `ffe98255`. Het live-script controleert beide volledige
verwijzingen tegen de revisies van de voorbereide documenten.

| Controle | Waargenomen resultaat | Log in `artifacts/r2-rapport/` |
|---|---|---|
| `r5_live_meet.py` met de vastgelegde invoer, vóór en na herstel | Overloop gereproduceerd, daarna vijf pagina’s met 48 bronnen | `herstel-vol-rood.log`, `herstel-vol.log` |
| `r5_meet.py vier alternatieven` | Vijf pagina’s met de extra alternatieven | `herstel-alternatieven.log` |
| `herstel_pdf.py` op de oorspronkelijke run via HTTP | Tweemaal 200. Op alle vijf pagina’s gelijke tekst en pixels bij 72 dpi. Onder de 1.553 woordvakken geen enkele doorsnijding of overschrijding van het afdrukgebied. P. 1 en p. 5 ook als PNG bekeken | `herstel-http.log`, `herstel-http.pdf` |
| Paginacontrole uit stap 20 op de oorspronkelijke run | P. 1, 3 en 5 geslaagd, inclusief de twee adviescitaten | `herstel-stap20.log` |
| `uv run --locked pytest -q tests/test_rapport.py` | Exit 0, 17 geslaagd | `herstel-kern.log` |
| `docker compose run --build --rm -T test pytest -o addopts= -q -m integration tests/test_rapport_integration.py` | Exit 0. De vierboekjarenproef controleert alle vindplaatsen. Bij een te lange bron op p. 5 geeft dezelfde route 409 met oorzaak en zonder PDF | `herstel-integratie.log` |
| `uv run --locked mypy` | Exit 0, 165 bronbestanden | `herstel-mypy.log` |

Gewijzigd in dit herstel: `report/audit.py`, `report/cover.py`,
`tests/test_rapport_integration.py`, `scripts/verify-ahold-keten-live.sh` en dit bouwverslag.

### Nieuwe eigenaarstest op 9de337f

`sh scripts/verify-ahold-keten-live.sh --acceptatie` draaide op de schone herstelcommit in
`pm36-wt245-0e1407`. Exit 1 bij stap 4. De import en boekjaarkalender slaagden. De API
haalde het Q4-bericht over 2021 op. Het lezen van de cijfers meldde “fout van de Claude CLI”.
Een afzonderlijke aanroep vanuit dezelfde API-container met dezelfde CLI, hetzelfde model
en hetzelfde abonnement gaf exit 1, API-status 429 en `rate_limit_error`.
Logs: `artifacts/verify-ahold-keten-live-20261126T032407Z.log` en
`artifacts/r2-rapport/herstel-provider.log`.

Deze poging bereikte stap 20 niet. Het script heeft de eerdere acceptatiedatabase bij
aanvang opnieuw opgebouwd en laat de deelinvoer van stap 4 achter. Er is geen nieuwe
run-URL voor Erwins klik op **Rapport**. De eerder geverifieerde HTTP-download staat in
`artifacts/r2-rapport/herstel-http.pdf`. Zodra het abonnement weer aanvragen accepteert,
kan de eigenaarstest op deze branch opnieuw draaien.

De aanvullende terugleesproef reconstrueerde voor alle 48 markeringen op p. 5 de herkomst,
vindplaats en datum uit de gedownloade PDF en vergeleek die met de vastgelegde invoer.
`herstel_vindplaatsen.py` gaf exit 0 (`herstel-vindplaatsen.log`). Ook het nagebootste snapshot
met 37 bronnen past, tot 665,6 pt (`herstel-37.log`). De gerichte HTTP-integratietest op
commit `9de337f` slaagde in 5,15 seconden. De volledige laag 1 en integratiesuite zijn
servercontroles in deze lus. Voor deze herstelcommit is hun uitkomst nog open.

<!-- promptmanager-loop-run-trace run=203 -->
## Runspoor looprun #203

Dit runspoor vat het opgeslagen bewijs van looprun #203 in PromptManager samen. Het detailbewijs staat bij die run in PromptManager, met het runnummer als sleutel, voor zover bewaard en toegankelijk. Het spoor bevat geen controlelogs, prompts of streamuitvoer, bevat geen nieuw AI-oordeel en beoordeelt of wijzigt eerdere tekst in dit verslag niet.

### Run

- Runnummer: 203
- Keten: `Implementation loop`
- Branch: `delivery/run-203-r2-rapport` (bronbranch `main`)
- Gecontroleerde versie van de geaccepteerde release: inhoud `edebf8f63513`, spec `39b2c3795762`

### Release

- Releasecommit: `064b555b4a1d`
- Mergecommit: `63de186709fd`
- Gedeployde commit: `63de186709fd`
- Back-upverwijzing: `[pad weggelaten] (hostpad van de Docker Engine)`
- Eerdere releases, afwijzingen en terugdraaiingen in deze run: geen

### Controles

- Opdracht `sh scripts/check.sh`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `edebf8f63513`, spec `39b2c3795762`
- Opdracht `docker compose run --build --rm test`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `edebf8f63513`, spec `39b2c3795762`
- Eerdere controlerondes: 5

### Hoofdbranch

- Hoofdbranch `d9fa31ecf35c` samengevoegd vóór de review: merge `b402612e5345`
- Controles op het samengevoegde resultaat (item #3041): uitkomst green
- Hoofdbranch `f4501bf22bb1` samengevoegd vóór de review: merge `064b555b4a1d`
- Controles op het samengevoegde resultaat (item #3058): uitkomst green

### Reviews

- Reviewronde 1: rol `Loop: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel FAIL, score 4, gecontroleerde versie inhoud `1f84cd50d157`, spec `39b2c3795762`, bevindingen: 10
  - hoog: Een berekende v5-run met EV/EBITDA-verkoop, EBITDA nul op alle paden en onderbouwd advies ONVOLDOENDE BASIS loopt op de voorpagina vast op de samengestelde blokkadereden en geeft 409, terwijl Meetbare acceptatie 1 voor deze invoer vijf pagina’s vereist.
  - hoog: Bij de voorgeschreven Ahold-gevoeligheid verschijnt op p. 1 alleen ‘Lagere verkoopwaardering (scenarios)’, waardoor de opgeslagen aanname van €27,66 per aandeel bij P0 €34,58 onzichtbaar blijft en de lezer de zoneomslag niet aan de gewijzigde verkoopwaardering kan koppelen zoals Resultaat 3.1 verei…
  - hoog: Bij omzet en EBIT uit dezelfde ESEF-filing verwijst p. 4 voor beide waarden naar 'ifrs:Revenue', omdat het bronregister vindplaatsen binnen één filing samenvoegt en de EBIT-reeks geen eigen bronverwijzing krijgt, in strijd met de herleidbaarheid die Resultaat 3 vereist.
  - hoog: Bij een slotkoers uit een snapshot met een latere peildatum dan de handelsdatum wijst p. 1 naar het aannamebestand, omdat de adapter op de handelsdatum zoekt in 'SnapshotValue.on\_date', waardoor de werkelijke Evidence-herkomst uit het runsnapshot verloren gaat.
  - hoog: Een v5-run met opgeslagen kasstroomuitkomsten van nul op alle vier scenariopaden krijgt op p. 2 alleen een lacunemelding zodra het snapshot geen kasstroomhistorie bevat, terwijl Resultaat 3.2 de beschikbare R1-scenariopaden vereist en Resultaat 3 nul expliciet behoudt.
  - hoog: Een onvolledige v5-run waarin 'peildatum.dag' ontbreekt laat een 'KeyError' uit de adapter ontsnappen en geeft HTTP 500, terwijl Resultaat 4 voor onvolledige invoer HTTP 409 met de oorzaak vereist.
  - hoog: De eigenaarstest maakt het tweede Ahold-snapshot opnieuw op 20 november 2026 zonder een andere slotkoers of een keuze voor de nieuwe omzetbron vast te leggen, en schrijft beide adviezen achter elkaar op dezelfde dag, waardoor de verschillen uit Meetbare acceptatie 1 onbewezen blijven.
  - hoog: De eigenaarstest kan slagen zonder een omslagpunt op p. 3, omdat de Ahold-proefrun geen 'waarderingsbasis' opgeeft en de controle ook de tekst ‘Geen omslagpunt van de modelzone binnen het bereik’ accepteert, terwijl Meetbare acceptatie 1 een omslagtekst over de modelzone vereist.
  - middel: P. 4 toont bij een run zonder deeloordelen geen ‘\[ontbreekt: deeloordelen\]’, hoewel Resultaat 3 die lacune expliciet vereist en de ontbrekende deeloordelen ook op de meegeleverde proefpagina onbenoemd blijven.
  - middel: De rapportfout toont de oorzaak uit de 409-respons, maar mist de gedeelde foutweergave met ‘Opnieuw proberen’ uit de UI-regels waarnaar Resultaat 4 verwijst.
  - Tegelijk met de controles (item #3012): controles green in 183 s, review in 282 s
- Reviewronde 2: rol `Loop: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel FAIL, score 5, gecontroleerde versie inhoud `c7b2de6c0593`, spec `39b2c3795762`, bevindingen: 5
  - hoog: Bij de Ahold-proef op P0 €34,58 rondt 'json.loads' de opgeslagen eigenvermogenskosten af, waardoor de gevoeligheid naast de verkoopprijs ook die aanname wijzigt en de controle op de voorgeschreven verkoopwaardering van €27,66 per aandeel faalt (Meetbare acceptatie 1).
  - hoog: Met vier boekjaren met elk een ESEF-vindplaats voor omzet en EBIT lopen de acht bronmarkeringen op p. 4 over in één tekstvak, waardoor de download 409 geeft waar Resultaat 3.4 en Meetbare acceptatie 1 vijf pagina’s met herleidbare snapshotfeiten vereisen.
  - hoog: Een handmatig vastgelegde P0 van €34,58 krijgt sinds het herstel ten onrechte een Evidence-verwijzing als hetzelfde bedrag als slotkoers op de handelsdatum in een snapshot met latere peildatum staat, terwijl Resultaat 3 herleidbaarheid naar de werkelijke herkomst vereist.
  - hoog: Een opgeslagen v5-run met 'peildatum.dag' gelijk aan '"onbekend"' laat 'decimal.InvalidOperation' ontsnappen en geeft HTTP 500, terwijl Resultaat 4 bij ongeldige invoer HTTP 409 met de oorzaak vereist.
  - hoog: Als het ingelezen Q4-bericht de Ahold-omzet van €92,352 miljard bevestigt en de proefupload €1.000 noemt, weigert Evidence de ongespecificeerde bronkeuze 'document', waardoor de eigenaarstest het latere snapshot met afwijkende omzetbron uit Meetbare acceptatie 1 niet bereikt.
  - Tegelijk met de controles (item #3019): controles green in 224 s, review in 245 s
- Reviewronde 3: rol `Loop: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel FAIL, score 6, gecontroleerde versie inhoud `5c913acdf5dc`, spec `39b2c3795762`, bevindingen: 3
  - hoog: Bij vier boekjaren waarin ESEF en EODHD dezelfde omzet en EBIT bevestigen, lopen de zestien bronmarkeringen op p. 4 over en geeft de download 409, terwijl Resultaat 3.4 en Meetbare acceptatie 1 vijf pagina’s met herleidbare snapshotfeiten vereisen.
  - hoog: Als het Q4-bericht de ESEF-omzet van €92,352 miljard bevestigt, bewaart Evidence beide bronnen in het runsnapshot en stopt de eigenaarstest op de eis dat daar geen documentbron staat, ook al kiest het latere snapshot correct de proefupload van €1.000 zoals Meetbare acceptatie 1 verlangt.
  - hoog: Een opgeslagen v5-run met 'peildatum.dag' gelijk aan '20.5' levert een PDF met koersdatum 20 november doordat de adapter de fractie afkapt, terwijl Resultaat 4 bij ongeldige invoer HTTP 409 met de oorzaak vereist.
  - Tegelijk met de controles (item #3026): controles green in 197 s, review in 188 s
- Reviewronde 4: rol `Loop: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel FAIL, score 6, gecontroleerde versie inhoud `9aac6c923b58`, spec `39b2c3795762`, bevindingen: 2
  - hoog: Bij vier boekjaren met door ESEF en EODHD bevestigde omzet en EBIT geeft de download HTTP 409 zodra de zestien vindplaatsen de gebruikelijke Evidence-vorm hebben, doordat de bronnenlijst op p. 5 overloopt en de vijf pagina’s met herleidbare snapshotfeiten uit Resultaat 3 en Meetbare acceptatie 1 ui…
  - hoog: Een v5-run met opgeslagen 'peildatum.dag' van '20.0000000000000001' geeft HTTP 200 met koersdatum 20 november doordat de omzetting naar 'float' de fractie afrondt vóór de controle, terwijl Resultaat 4 voor deze ongeldige invoer HTTP 409 met de oorzaak vereist.
  - Tegelijk met de controles (item #3033): controles green in 219 s, review in 158 s
- Reviewronde 5: rol `Loop: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel FAIL, score 7, gecontroleerde versie inhoud `2fe0296f555e`, spec `39b2c3795762`, bevindingen: 1
  - hoog: Een onafhankelijke HTTP-proef met de Ahold-v5-aannames, P0 €34,58, vier nagebootste boekjaren met ESEF- en EODHD-vindplaatsen voor omzet en EBIT en twee adviescitaten gaf 409 zonder PDF doordat p. 5 met 21 bronnen tot 763,6 pt kwam bij een grens van 755 pt, waardoor de vijf pagina’s met herleidbare…
- Reviewronde 6: rol `Loop: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel PASS, score 9, gecontroleerde versie inhoud `edebf8f63513`, spec `39b2c3795762`, bevindingen: 1
  - middel: De laatste eigenaarstest bereikte de PDF-download uit Meetbare acceptatie 1 niet doordat de Claude API bij het uitlezen van het Ahold-Q4-bericht over 2021 HTTP 429 (rate\_limit\_error) gaf.
  - Tegelijk met de controles (item #3058): controles green in 100 s, review in 191 s

### Acceptatieproeven

- Versie `064b555b4a1d`: AFKEUREN
  - P1-F1: Expected: Het script bewijst de PDF-download van de Ahold-v5-run, meldt de run-URL en eindigt met exit 0. Observed: Het script stopte met exit 1 bij stap 4. De Claude CLI gaf een fout bij het Ahold-Q4-bericht over 2021. Evidence: artifacts/verify-ahold-keten-live-20261126T033041Z.log:365–372. Om 03…

### Eigenaarsbesluiten

- 2026-11-26 10:22:56: release geaccepteerd, archiveren gekozen
- 2026-11-26 10:08:29: herstelbudget verhoogd naar 7; instructie voor de bouwer: code hoeft niet hersteld te worden

Onveilig detail, zoals een geheime waarde of een absoluut lokaal pad, is weggelaten.
