# Herstel marktgegevens — R1-F1 t/m R1-F5

Deze stap herstelde de vijf opgegeven gevallen binnen [de spec](../spec.md).
De spec is ongewijzigd: SHA-256
`30d7673ee4e92c9cd1a04b9309d0bc9aa4876fc1b90c431772c25d275fe95149`.

## Regel, herstel en bewijs

| Geval | Geschonden regel en herstel in deze stap | Uitgevoerd bewijs |
|---|---|---|
| R1-F1 | Resultaat 1 en 4: de slotkoersbron van het startsnapshot bepaalt de notering en valuta. Een provideridentifier hoeft niet al op die oude peildatum geldig te zijn geweest. Die notering gaat nu mee met de lokale marktselectie, waarnemingopslag en gewone snapshotroute op dezelfde P. Bedrijfswaarden en keuzes worden opnieuw gelezen. Volledige lokale dekking slaat zoeken en snapshotopslag over. | Eerst gereproduceerd met geldigheid vanaf 2 december en startsnapshot 20 november: de oude code gaf de opgegeven fout, nul zoekbeurten (`artifacts/herstel-r1-reproductie.log`). `test_eerste_analyse_haalt_bewijs_en_herselecteert[False-False-standaard]` doorloopt daarna ophalen, extractie, vijf waarnemingen, herselectie en analyseopslag op 20 november. De nieuwe omzet wordt opgenomen; de oude snapshotinhoud blijft gelijk. De bestaande eerste-analysegevallen met volledige lokale dekking slagen ook. |
| R1-F2 | Resultaat 2: vestigingsland komt uit `General.AddressData.Country`; `CountryName` van de notering wordt daar niet voor gebruikt. Ontbreekt het adresland, dan blijft dat onbekend in de lokale context en vraagt de zoekopdracht het vast te stellen. | De Nasdaq-variant van dezelfde integratieproef gebruikt ASML, USD, `CountryName=USA` en adresland Netherlands. De belastingvraag krijgt Netherlands; de drie valutabegrippen krijgen USD. `test_vestigingsland_komt_uit_adres_niet_uit_nasdaq_land` controleert ook een ontbrekend adres. |
| R1-F3 | Resultaat 3: een los brongetal identificeert geen bewijs. Het zoekantwoord noemt nu letterlijke broncontext en, bij een HTML-tabel, rijlabel en kolomkop. Evidence bindt het getal aan die rij en kolom en kiest de eerste passende passage. PDF- en tekstcitaten worden als citaat beoordeeld; een verticale streep in een PDF-voettekst maakt geen HTML-tabel. | `test_sectorbeta_bindt_aan_rij_en_ongeleverde_kolom` weigert de verkeerde rij en kolom. De integratieproef bewaart de supermarktsectorrij uit een uittreksel van de echte tabel. De echte bron is daarnaast opgehaald en met de bestaande extractor gelezen: `0.65`, Retail (Grocery and Food), Unlevered beta, passage 87 (`artifacts/herstel-r1-echte-bronnen.log`). |
| R1-F4 | Resultaat 3: vóór opslag rekent Evidence het brongetal met de expliciete eenheidsomzetting na en vergelijkt het exact met de voorgestelde waarde. De broncontext en omzetting blijven leesbaar in de waarnemingsreden. De Ahold-proef herhaalt de bewijscontrole en toetst tabel 26, 2026, tweede schijf, grens € 200.000 en exact 0,258. De bestaande webadapter vraagt `Accept: */*`; zijn controle op toegestane antwoordtypen blijft gelden. De ministeriële URL gaf met de eerdere header HTTP 406. | Het faalpad `waarde` in `test_weigering_per_begrip_geen_waarneming_of_analyse` levert 19% uit aanwezige brontekst voor 0,258: geen waarneming, drie begrensde zoekbeurten, mislukt en geen analysebeurt. De echte ministeriële PDF is via de bestaande adapter opgehaald en via `DocumentReader`/`PdfText` gelezen: pagina 22 onderbouwt 25,8% → 0,258; 19% → 0,258 wordt geweigerd. De webbrontest bootst HTTP 406 bij een beperkte Accept-header na en behoudt de bestaande type- en toegangscontroles. |
| R1-F5 | Resultaat 4 en beoordeelbare uitkomst: voltooiing van de eerste analyse meldt zich bij het dossier. Dat laat de al geladen Snapshots opnieuw lezen, ook terwijl dat onderdeel verborgen is. Het bestaande signaal na analyseverwijdering blijft werken. | De gerichte Chromium-proef start in het geopende dossier, wacht op de afgeronde run, opent het nieuwe snapshot op dezelfde peildatum, leest de reden en opent de passage en bron-URL zonder paginavernieuwing. De bestaande analyse- en verwijdergevallen slagen in dezelfde browseruitvoering (`artifacts/herstel-r1-browser.log`). |

De integratieproeven gebruiken een testprovider, de echte opslagroutes en bronuittreksels.
De aanvullende echte-bronnenproef haalt Damodaran en de ministeriële PDF zelf op; daarvoor
wordt geen AI-provider aangeroepen. AI, ophalen en extractie blijven buiten de transactie.
Er zijn geen nieuwe API-routes, tabellen of migraties. De bestaande analyse-CLI en
`scripts/marktbegrippen-proef.py` zijn ongewijzigd.

## Gewijzigde bestanden

- `backend/src/aimm/application/marktgegevens.py`: notering uit slotkoersbron, zoekcontext en expliciet bronbewijs.
- `backend/src/aimm/application/use_cases.py`: optionele vastgestelde notering voor de bestaande opslagroutes.
- `backend/src/aimm/evidence/{api.py,contracts.py,market.py}`: adresland, bewijscontract, passage- en waardecontrole.
- `backend/src/aimm/evidence/adapters/web.py`: inhoudsonderhandeling voor de opgegeven PDF-bron.
- `backend/tests/test_marktgegevens.py`, `test_marktgegevens_integration.py`, `test_web_source.py`: gerichte bron- en snapshotregressies.
- `backend/tests/fixtures/market-sources/{beta.html,belasting.txt}`: sectorrijen met kolomkoppen en uitgelezen pagina 22 van de genoemde bronnen.
- `frontend/src/components/{security-analyses.tsx,security-dossier.tsx}`: snapshotlijst herlezen na voltooiing.
- `scripts/invoerbehoud.mjs`: browserketen voor voltooiing en openen van bewijs.
- `scripts/marktaanvulling-proef.py`: waarde, context, omzetting en tweede belastingschijf toetsen.
- Dit verslag. De todo is in deze lus niet gewijzigd.

## Controles

Alle paden zijn relatief aan de worktreeroot. Logs staan onder `artifacts/` (buiten Git).

| Commando | Resultaat | Log |
|---|---|---|
| `cd backend && uv run --locked pytest -q tests/test_marktgegevens.py tests/test_eerste_analyse.py tests/test_market.py tests/test_web_source.py` | Exit 0; 46 geslaagd. | `herstel-r1-unit.log` |
| `docker compose run --build --rm test pytest -m integration -n 0 -p no:cacheprovider tests/test_marktgegevens_integration.py tests/test_eerste_analyse_integration.py` | Exit 0; 20 geslaagd. | `herstel-r1-integratie.log` |
| Dezelfde integratieopdracht met alleen `tests/test_marktgegevens_integration.py`, na het PDF/HTML-onderscheid | Exit 0; 5 geslaagd. Twee bestaande SQLAlchemy-deprecatiewaarschuwingen. | `herstel-r1-bronintegratie.log` |
| `docker compose run --rm -T --no-deps --entrypoint python test - < artifacts/herstel-r1-echte-bronnen.py` | Exit 0; echte HTML en PDF opgehaald, passages 87 en 22, 19% geweigerd. | `herstel-r1-echte-bronnen.log` |
| `docker compose --profile tools run --rm -T --no-deps e2e node --input-type=module - < artifacts/herstel-r1-browser.mjs` | Exit 0; gerichte selectie uit `scripts/invoerbehoud.mjs`: analyse, verwijdering en nieuwe eerste-analyseketen. | `herstel-r1-browser.log` |
| `docker compose build web` | Exit 0; productiebuild. | `herstel-r1-webbuild.log` |
| `cd frontend && pnpm exec tsc --noEmit && pnpm exec eslint src/components/security-analyses.tsx src/components/security-dossier.tsx` | Exit 0. | `herstel-r1-frontend.log` |
| `cd backend && uv run --locked mypy` | Exit 0; 207 bestanden. | `herstel-r1-mypy.log` |
| `cd backend && uv run --locked lint-imports` | Exit 0; 15 contracten behouden. | `herstel-r1-importgrenzen.log` |
| Ruff `format --check` en `check` op de tien gewijzigde Pythonbestanden (zes productbestanden, drie tests en de Python-proef) | Exit 0; formatting en lint goed. | `herstel-r1-statisch.log` |
| `sh scripts/api-types.sh --check` | Exit 0; typen uit OpenAPI actueel, zonder contractdiff. | `herstel-r1-api-drift.log` |
| `node --check scripts/invoerbehoud.mjs`, `sh -n scripts/verify-ahold-keten-live.sh`, `backend/.venv/bin/python -m py_compile scripts/marktaanvulling-proef.py`, spec-hashcontrole, `git diff --check` | Exit 0. | `herstel-r1-syntax.log` (hash; syntaxcontroles zonder foutuitvoer) |
| `sh scripts/verify-f2.6.sh` | Exit 0 op codecommit `fd97cdc60f467f27a49ea3450c8b1dc017cf5b77`; vier CLI-importen, lokaal lezen zonder extra leverancierrequests en bestaande sleutelcontroles slagen. | `verify-f2.6-20261201T235249Z.log` |

De importcontrole weigerde eerst de ongecommitte werkboom; na de codecommit is zij
opnieuw uitgevoerd en geslaagd. Deze verslagaanvulling verandert daarna alleen Markdown.
De volledige laag 1 en volledige integratiesuite zijn volgens
de Build-instructie niet lokaal gedraaid. De volledige AI-bronnenketen is niet uitgevoerd;
deze stap toont testprovideropslag, echte bronextractie en browsergedrag afzonderlijk aan.
