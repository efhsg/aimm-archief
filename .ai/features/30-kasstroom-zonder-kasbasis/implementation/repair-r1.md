# Herstelverslag — Kasstroom zonder kasbasis, R1

Deze stap bundelt R1-F1 t/m R1-F4 en de overige rode tests die in de opdracht zijn genoemd. Er zijn geen tests uitgevoerd; de onderstaande diagnose komt uit de aangeboden serverfeiten en de betrokken codepaden.

## Bevindingen

| Bevinding / eis | Oorzaak | Herstel in deze versie | Gedragstest voor de server |
|---|---|---|---|
| R1-F1 · resultaat 6 | De kasbrug gebruikt in het bestaande schema `comparison`. `rows` is bewust leeg voor dit type tabel. De test las de verkeerde structuur. | De controle op Leaseaflossing leest `comparison`. De productie-opmaak blijft gelijk. Ook de onvoorwaardelijke providerproef controleert deze structuur. | `test_eerste_analyse.py::test_eerste_analyse_levert_rapportinvoer_tot_in_het_rapport[False/True]`; de providerproef in `test_rapport.py`. |
| R1-F2 · aansluiting en resultaat 6 | Een `skipif(pdftotext ontbreekt)` sloeg de hele proef over, inclusief alle berekeningen. | De decorator is verwijderd. Provideruitvoering, € 1,987 mrd binnen 0,5%, optelling van de zes rijen aan beide kanten en op het verschil, FY-verhoudingen, vier waarden op H, `comparison` en PDF-rendering draaien altijd. Alleen tekstextractie wordt overgeslagen als het externe programma ontbreekt. | `test_rapport.py::test_fy_basislijn_via_testprovider_tot_scenarios_en_kasbrug_in_pdf`. |
| R1-F3 · geen nieuwe weigering | `cast(list[Document], ...)` controleert tijdens uitvoering niets. Daardoor iterereerde `_verwijder_kasbasis` over `None` bij `jaren: null` en ontsnapte een TypeError aan het bestaande ValueError-herstelpad. | De verwijderfunctie doorloopt alleen lijsten voor scenario's en jaren, zoals de basislijnaanvulling al deed. Ongeldige invoer blijft staan voor de gewone contractvalidatie. Die levert weer de foutmelding voor gericht providerherstel. | Nieuw: `test_eerste_analyse.py::test_null_jaarpad_krijgt_een_gerichte_providerherstelbeurt`, met precies twee providerbeurten, één opgeslagen run, behoud van de overige invoer en herhaalbaarheid. |
| R1-F4 · oude invoer | Ontvouwen maakte oude kasbasis `None`; de variantvergelijking zag het verschil met een ontbrekend veld nog als een wijziging zonder reden. | Voor de variantvergelijking worden oude en nieuwe ontvouwen aannames met dezelfde bestaande verwijderfunctie opgeschoond. De opgeslagen ouder wordt niet aangepast. De gewone redenencontrole blijft gelden voor inhoudelijke wijzigingen. | Nieuw: `test_nieuwe_analyse.py::test_v10_jaarkasbasis_weglaten_vergt_geen_variantreden`: onomhulde scenario's, bruikbare FY-basislijn, v10-ouder, alleen kasbasis weglaten, gelijke uitkomsten en ongewijzigde ouder. Een extra capexwijziging zonder reden wordt nog geweigerd. |

## Overige rode tests uit de aangeboden serverfeiten

| Testfout | Diagnose en herstel | Behouden controle |
|---|---|---|
| `test_broncontrole.py::test_ahold_omslagafstanden_volgen_de_v8_referentie` | De eerdere bouw had het historische rasterbestand aangepast aan het nieuwe invoercontract, terwijl de test eerst de vastgelegde bronhash controleert. Het bestand is hersteld naar de oorspronkelijke bytes. Alleen na de hashcontrole zet de testlezer de nul-kasbasis om naar geen kasbasis en leaseaflossingsratio nul, in geheugen. | De hashcontrole en alle referentieafstanden, richtingen, zones, volgorde en controle op de naastgelegen omzetstap blijven ongewijzigd. |
| `test_broncontrole.py::test_onbruikbare_beginzone_geeft_status_zonder_afstanden` | Dezelfde hashfout zat in de gedeelde lezer `_ahold()`. Het herstel van bestand en lezer verhelpt dezelfde oorzaak voor deze proef. | Houdgrens uitgeschakeld, vijf openingposten en ontbrekende afstanden blijven vereist. |
| `test_eerste_analyse.py::test_analyse_verbergt_alleen_gelijke_werkkapitaalreden_zonder_runmutatie[False/True]` | De gedeelde `basislijnproef` combineerde de nieuwe leaseaflossing met de oude netto schuldafbouw en dividendvloer. Het modelpad komt daardoor onder zijn kasbuffer en vraagt meer providerbeurten. De fixture kiest nu nieuwe schuld en aflossing nul, zodat de proef de basislijnaanvulling en herkomst isoleert. | Eén providerbeurt, één run, onderscheid tussen gelijke en afwijkende reden, opgeslagen herkomst en ongewijzigde run blijven vereist. |
| `test_eerste_analyse.py::test_basislijn_van_eerste_analyse_naar_nieuwer_snapshot` | Dezelfde fixture en hetzelfde buffertekort. De neutrale schuldmutaties in `basislijnproef` gelden ook hier. | Eén initiële providerbeurt, herhaalbaarheid, het nieuwere FY, verdubbelde afschrijvingsratio en behoud van het oude FY in de ouder blijven vereist. |
| `test_eerste_analyse_integration.py::test_basislijn_via_provider_api_en_opslag[basislijn/eigen]` | Beide varianten hergebruiken dezelfde `basislijnproef`; het nieuwe leasebedrag maakte ook deze paden onfinancierbaar onder de oude fixturekeuzes. Het gedeelde fixtureherstel geldt zonder productvalidatie aan te passen. | Eén providerbeurt, opslag, snapshotbehoud, herkomst per scenariojaar, expliciete fiscale afwijking en het aantal getoonde aanname-redenen blijven ongewijzigd. |
| `test_eerste_analyse.py::test_eerste_analyse_levert_rapportinvoer_tot_in_het_rapport[False/True]` | Dit zijn de twee concrete mislukkingen onder R1-F1; de opzoeking is gewijzigd van `rows` naar `comparison`. | Beide providervarianten, bedragen, dividendherkomst, kasbrugduiding en herhaalbaarheid blijven vereist. |
| `test_eerste_analyse.py::test_leasegrondslag_herstelt_tot_bruikbare_verkoop_per_scenario` | Bij operationele leases negeert de kern nu de leaseverhouding. Terugzetten naar financiering veranderde dus ook de kasbrug; een tegelijk geleverde verklaring sloeg nog op de vorige berekening en werd terecht niet overgenomen. De proef houdt nu de kasbrug gelijk tussen de methoden: een expliciete nul-leaseverhouding en hetzelfde synthetische kasbedrag via cashcorrectie. Alleen de EV/EBITDA-grondslag verandert. | Precies twee providerbeurten en twee runs, het verzoek om herstel van de leasegrondslag, de historische multipleband, bruikbare verkoop in alle scenario's en herhaalbaarheid blijven vereist. De aparte proeven voor een gewijzigde kasbrug en achterhaalde verklaringen zijn niet aangepast. |

De rasterfixture heeft weer SHA-256 `907842b6252255726d47ed6f70b5c70b11c3726d9208ddca33b41b00510927f0`, gelijk aan `backend/tests/fixtures/ahold-raster-herkomst.md`. Dit is met `sha256sum` gelezen; de hashreferentie is niet gewijzigd.

## Gewijzigde bestanden in deze herstelstap

- `backend/src/aimm/analytics/_run_input.py`: bewaak lijstvorm bij het verwijderen van oude jaar-kasbasis.
- `backend/src/aimm/analytics/runs.py`: normaliseer vervallen jaar-kasbasis bij variantvergelijking.
- `backend/tests/test_broncontrole.py`: vertaal de bewaarde referentie-invoer alleen in geheugen naar contract 11.
- `backend/tests/fixtures/ahold-raster-invoer.json`: herstel de oorspronkelijke bytes; dit bestand heeft geen resterende diff ten opzichte van de broncommit.
- `backend/tests/test_eerste_analyse.py`: `comparison`, null-jaarpadregressie en fixturevoorwaarden voor de bestaande providerproeven.
- `backend/tests/test_nieuwe_analyse.py`: v10-variantregressie en behoud van de controle op een echte capexwijziging.
- `backend/tests/test_rapport.py`: onvoorwaardelijke reken-, schema- en renderproef; tekstextractie blijft optioneel.
- Dit verslag, verwijzing in `implementation/report.md` en de voortgangsregel in `project/aimm_todo.md`.

## Uitgevoerd bewijs

Vanuit `backend/`:

| Commando | Exit | Log |
|---|---|---|
| `uv run --locked ruff format --check` op de zes gewijzigde Python-bestanden | 0 | `artifacts/30-r1-ruff-format.log` |
| `uv run --locked ruff check` op dezelfde bestanden | 0 | `artifacts/30-r1-ruff-check.log` |
| `uv run --locked mypy` | 0 | `artifacts/30-r1-mypy.log` — 216 bestanden |
| `uv run --locked lint-imports` | 0 | `artifacts/30-r1-imports.log` — 15 grenzen behouden |

De zes bestanden in de Ruff-commando's zijn `src/aimm/analytics/_run_input.py`, `src/aimm/analytics/runs.py`, `tests/test_eerste_analyse.py`, `tests/test_nieuwe_analyse.py`, `tests/test_rapport.py` en `tests/test_broncontrole.py`.

Vanuit de worktree-root: `git diff --check`, exit 0, log `artifacts/30-r1-diff.log`.

## Open bewijs

De server moet de genoemde gedragstests, volledige laag 1 en integratietests nog uitvoeren voor deze gewijzigde versie. In deze Build zijn geen tests of live-proeven gedraaid. De eerdere rode serveruitkomsten zijn geen groen bewijs voor het herstel. `spec.md` is niet gewijzigd.
