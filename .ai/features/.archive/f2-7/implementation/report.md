# F2.7 — Uitvoering en overdracht

## Statuscontrole 7 november 2026

De afgebakende lusproef is gebouwd, technisch geverifieerd en gemerged. De
status "klaar voor de eerste proef" in de spec was verouderd en is gecorrigeerd.
De taakstatus blijft uitsluitend in [aimm_todo.md](../../../../../project/aimm_todo.md).
Dit is een controle van de actuele implementatie en het bestaande bewijs, geen
nieuwe onafhankelijke review of eigenaaracceptatie.

**Gecontroleerde versie:** `main`, `b27903bec1f6a2d7c46c5927e903fc447b27b745`.
Gelezen: de actuele spec en het plan, catalogus, volledigheidscontrole, publieke
F2.7-typen, bijbehorende tests en de verslagen/mergegeschiedenis.

| Onderdeel | Waargenomen stand |
|---|---|
| Catalogus en controle | Catalogusversie 2; statusvolgorde, documentbevestiging, V/V*/O-samenvattingen, waarde uitsluitend bij beschikbaar en kalenderweigering zijn geïmplementeerd. |
| Aangescherpte spec | `b27903b` verduidelijkt het al aanwezige gedrag en de beperkte dekking van bundels en reeksen. In deze vergelijking is geen nieuwe bouwopdracht binnen de proef gevonden. |
| Bestaand uitvoeringsbewijs | Run 94 registreert 31 geslaagde volledigheidstests, laag 1 en 8 geslaagde integratietests. De twee fixtures leveren 507 combinaties zonder V-afwijking respectievelijk precies ontbrekende capex 2022 en een conflicterende aandelenstand, zonder vervangende waarden. Zie [run 94](#run-94-validatie-op-main). |
| Aansluiting op die versie | `catalog.py`, `completeness.py` en `test_evidence_volledigheid.py` zijn bytegelijk aan broncommit `99d011f` van run 94. De publieke F2.7-typen zijn eveneens ongewijzigd; latere toevoegingen in `contracts.py` betreffen andere functies. |
| Merge | De Git-geschiedenis bevat de merges van run 93 (`99d011f`) en run 94 (`457d3de`). De oude opmerkingen "niet gemerged" hieronder beschrijven hun toenmalige werkstand. |
| Deploy en eigenaaracceptatie | Niet afzonderlijk bevestigd in deze controle. Een merge bewijst geen actuele deploy of inhoudelijke acceptatie door Erwin. |

**Wat nog nodig is voor de volledige F2.7-acceptatie.** De aansluiting op het
jaarverslag van D&A, schuld met/zonder leases, capex en leaseaflossingen blijft
open. Ook de eigenaarcontrole van catalogus en de F2.6-gebruiksketen na release
is niet als afgerond vastgelegd. De documentextractie en leesweergave zijn inmiddels
beschikbaar, maar bewijzen op zichzelf geen financiële aansluiting.

**Grenzen van deze proef.** Normalisatie van fundamentals, inhoudelijke bronregels,
controle van onderdelen binnen bundels/reeksen, snapshotopslag en bronselectie,
en een scherm/API voor de controle vallen volgens de spec buiten deze proef.
Hun ontbreken is geen onafgemaakte implementatie van dit plan; ze blijven nodig
voor de verdere dossier- en analyseketen. Het infrastructuurverbod in import-linter
dekt `catalog.py` en `completeness.py` nog niet expliciet; zie de bestaande open
punten van run 94 en de todo.

**Controlebewijs van deze statusactualisatie:**
`git diff --exit-code 99d011f HEAD -- backend/src/aimm/evidence/catalog.py backend/src/aimm/evidence/completeness.py backend/tests/test_evidence_volledigheid.py`
en een bytevergelijking van de F2.7-sectie in `contracts.py`: exit 0.
Links/kopankers en `git diff --check`: exit 0. Log:
`artifacts/f2-7-status-20261107.log`. Geen producttests herhaald: alleen Markdown
gewijzigd en bestaand uitvoeringsbewijs beoordeeld. `aimm-dev` is niet aangeroepen.

## Historische uitvoering

Laatste uitvoeringsronde: run #94 (6 november 2026), validatie zonder codewijziging
onder **Run #94: validatie op main**. Daarvoor run #93, herstel van R1-F1 onder
**Herstel R1-F1 (run #93)**. De eerdere run-#93-validatie miste R1-F1 en is op dat
punt gecorrigeerd. Onderstaande bouw-, herstel- en overdrachtsclaims gelden voor
hun eigen ronde, niet als actuele Git- of acceptatiestatus.

Bouw van [spec.md](../spec.md) volgens [plan.md](../plan.md), hervat op
5 november 2026 door Codex, daarna zelfcontrole uitgevoerd voor onafhankelijke review.
Eerdere voltooiingsclaims zijn niet als bewijs gebruikt.
De twee verplichte bouwcontroles zijn opnieuw uitgevoerd op de uiteindelijke code.
De proef is gebouwd; F2.7 blijft onafgevinkt wegens de jaarverslagvoorwaarde.

## Gewijzigde bestanden

- `backend/src/aimm/evidence/contracts.py`: publieke typen voor catalogus, kalender,
  waarnemingen en resultaat; samenvattingen per begrip en per verplichting.
- `backend/src/aimm/evidence/catalog.py`: catalogus met 52 begrippen, versie 1.
- `backend/src/aimm/evidence/completeness.py`: pure periodeuitvouwing en controle,
  zonder opslag, netwerk of impliciete datum/valuta.
- `backend/tests/test_evidence_volledigheid.py`: synthetische volledige en onvolledige
  Ahold-snapshots; 17 testgevallen voor statussen, bronbevestiging, selecties,
  V/V*/O, 53-wekenkalender, determinisme en geblokkeerd netwerk.
- `ARCHITECTURE.md`: beschrijving van de nieuwe Evidence-rekenkern.
- `project/aimm_canonical_validatie.md`: alleen besluit 5 verwijst naar de code;
  broncriteria in §2 en §5 en de open voorwaarde zijn behouden.
- `project/aimm_todo.md`: verwijzing naar dit verslag, F2.7 niet afgevinkt.
- `.ai/features/f2-7/plan.md` en dit verslag: keuzes en uitvoering.

Tijdens de voorafgaande bouw zijn drie punten hersteld (historie, vóór deze zelfcontrole):

1. Beschikbaar vereist precies één geldige gekozen waarneming. Meerdere gekozen
   waarnemingen geven een conflict, ook als hun waarden gelijk zijn; er is dan geen
   eenduidige selectie. Het resultaat bevat daarbij geen waarde.
2. `CompletenessResult.obligations` geeft vereist/beschikbaar voor V, V* en O.
3. Ook een handmatige E→D-waarde vereist documentbevestiging. Een documentwaarneming
   is zelf de bevestiging; een leveranciers- of handmatige waarneming gebruikt
   `document_confirmed`. Een handmatige keuze alleen omzeilt die grens niet.

## Uitvoeringsbewijs

Alle onderstaande logpaden zijn relatief aan de worktree-root. Logs staan in het
bestaande genegeerde `artifacts/`; ze bevatten geen echte leveranciersdata.

| Controle | Exit | Waargenomen resultaat | Log |
|---|---|---|---|
| `sh scripts/check.sh` | 0 | `LAAG 1 GESLAAGD`; 55 tests geslaagd, 8 integratietests uitgesloten; lint, typen, importgrenzen, frontend en API-typedrift groen | `artifacts/f2-7-selfcheck-layer1.log` |
| `docker compose run --build --rm test` | 0 | 8 PostgreSQL-integratietests geslaagd, waaronder 4 bestaande Evidence-tests | `artifacts/f2-7-selfcheck-compose.log` |
| `cd backend && uv run --locked pytest -m "not integration" -v -k volledigheid` | 0 | 17 geslaagd; volledig snapshot beschikbaar, onvolledig snapshot precies twee afwijkingen zonder waarde | `artifacts/f2-7-selfcheck-volledigheid.log` |
| Gerichte regressie vóór bronbevestigingsherstel: `cd backend && uv run --locked pytest -m 'not integration' -q -k 'e_naar_d or meerdere_gekozen'` | 1 | Onbevestigde handmatige capex werd ten onrechte beschikbaar; daarna hersteld en alle 12 gevallen groen | `artifacts/f2-7-source-red.log` |
| `sh scripts/verify-f2.6.sh` | 1 | Stopt in stap 0: `commit eerst de werkboom; verify test de gecommitte HEAD` | `artifacts/f2-7-selfcheck-verify-f2.6.log` (oorspronkelijk: `artifacts/verify-f2.6-20261105T174159Z.log`) |
| Invariantencontrole met Python: spec-hash, beschermde paden, migraties, canonical §2/§5 en bestaande Evidence-contracten tegenover HEAD | 0 | Alles behouden; spec SHA-256 gelijk aan de frozen manifest | `artifacts/f2-7-selfcheck-invariants.log` |

`git diff --check`: exit 0. De actuele zelfcontrole staat hieronder. Geen migratie, route of opslag toegevoegd.
Bestaande F2.6-contracten zijn alleen uitgebreid; import- en leespaden zijn niet gewijzigd.

## Zelfcontrole vóór onafhankelijke review

Zelfcontrole: twee tekortkomingen hersteld (Correct, Compleet). Dit is een
bouwerzelfcontrole, geen reviewverdict. De hele werkstand is getoetst tegenover
broncommit `c20fa43a4537abb4a19941c0da9f154a3967382e`, inclusief niet-gevolgde
F2.7-bestanden; alleen `main...HEAD` zou die werkstand missen.

| Vraag | Bevinding en herstel, of niets |
|---|---|
| Correct | Twee fouten hersteld in `completeness.py`: dubbele kalenderperioden konden meetellen als extra historie; ook omgekeerde of overlappende perioden konden worden uitgevouwen. `_closed` weigert deze nu met `ValueError`, inclusief een herhaald label met andere datums. Een waarneming met hetzelfde label maar verkeerde periodesoort werd ontbrekend; die krijgt nu ongeldig, zonder waarde. Vijf regressiegevallen toegevoegd. Normaal geval nagelopen: vijf echte boekjaren (waaronder 53 weken), acht kwartalen en één geldige gekozen waarde geven beschikbaar. Faalgevallen: capex ontbreekt, aandelen conflicteren, verkeerde eenheid/valuta/periode heeft geen waarde. Geen writes of resources om op te ruimen. |
| Consistent | Niets aanvullends. Plan bijgewerkt voor de kalenderfout en periodesoort. Contracten, architectuur, canonical-verwijzing en onafgevinkte todo passen bij de controle. Bestaande F2.6-contracten zijn ongewijzigd gebleven vóór de toegevoegde F2.7-typen. |
| Compleet | Periodegaten hierboven hersteld. Selectie (ook gelijke dubbele keuzes), E→D-bevestiging voor leverancier én handmatig en de V-samenvatting opnieuw getoetst. Bestaande V*/O-tests uitgebreid met de aantallen per verplichting; V* blokkeert alleen de genoemde berekening. Catalogus en broncriteria naast elkaar gelezen; de reeds gedocumenteerde vereenvoudigingen blijven expliciet hieronder staan. Zoekactie met `rg` op `completeness`, `catalog`, `ObligationSummary` en `IncompleteCalendarError` vond geen achtergebleven verwijzingen naar verwijderde namen; er zijn geen namen verwijderd. |
| DRY | Niets. Eén catalogus, één `_closed` voor jaarperioden, kwartalen en ultimo-eisen, één `_problems` voor ongeldige waarnemingen. Kalendercontrole toegevoegd op die bestaande plek. Samenvattingen per verplichting blijven afgeleid van de begripsresultaten. |
| YAGNI | Niets. Beide reparaties volgen uit de vereiste kalenderuitvouwing en status ongeldig. Geen opslag, routes, nieuwe rekenregels of toekomstige normalisatie toegevoegd. |
| KISS | Niets. De reparaties blijven in de bestaande functies; geen nieuwe publieke typen of validatieframework. Een onbruikbare kalender stopt expliciet, omdat de vereiste combinaties dan niet betrouwbaar vaststaan. |

Deze zelfcontrole wijzigde `completeness.py`, `test_evidence_volledigheid.py`,
`plan.md` en dit verslag. Het aparte gerichte commando en beide verplichte
bouwcontroles zijn op deze code opnieuw uitgevoerd; exitstatussen en logs staan
hierboven. De invariantencontrole is uitgevoerd met `backend/.venv/bin/python`
(standaardbibliotheek: SHA-256, Git-padvergelijking, beschermde padpatronen en
bytevergelijking van de bestaande contracten en canonical §2/§5).
De eerste aanroep als `python` kon niet starten (exit 127); de genoemde
venv-aanroep slaagde met exit 0.

Open voor de onafhankelijke reviewer: beoordeel ook de hieronder beschreven
catalogusvereenvoudigingen. Jaarverslagaansluiting en afzonderlijke
F2.6-verificatie blijven open; groen op de synthetische tests vervangt die niet.

## Cataloguskeuzes en grenzen

De bewuste vereenvoudigingen staan ook in de docstring van `catalog.py`:

- Rentelasten worden twee begrippen wegens de verschillende verplichtingen
  (V totaal, O splitsing).
- Samengestelde rijen blijven één begrip. Eenheid/valuta zijn op dat niveau vastgelegd;
  dit controleert nog geen afzonderlijke onderdelen van bijvoorbeeld segmentcijfers,
  werkkapitaalposten of resultaat vóór belasting plus belastinglast. Normalisatie van
  zulke invoer valt buiten de proef.
- Geldbegrippen vragen voor dit Ahold-snapshot EUR. Segmentvaluta en aantallen binnen
  segmentcijfers vereisen later afzonderlijke documentinvoer; nu is dit het EUR-deel.
  De samengestelde kapitaalhandelingen gebruiken de verhouding, beleid de fractie.
- Reeksen worden als expliciet aangeleverde reeks met begin/einde gecontroleerd;
  deze proef controleert niet elke handelsdag of elk event binnen die reeks.
- `E ✓` en `E + controle` zijn E; gecombineerde bronnen blijven E+D of D/H.
  Guidance blijft O; het conditionele gebruik bij een aanname wordt pas in fase 3 bepaald.
- De extra regels uit canonical §3 over leveranciersnullen en het optellen van kwartalen
  tot jaarcijfers zijn niet gebouwd: de frozen spec begrenst deze proef tot catalogus
  §2 en volledigheidscontrole §5 stap 1–3. De broncriteria zijn niet aangepast.

Het in de rol genoemde `project/aimm_development_standards.md` bestaat niet in deze
worktree. De door CLAUDE.md aangewezen `.claude/rules/coding-standards.md` is gevolgd.

## Resterende blokkades en overdracht

- De aparte F2.6-browser/import/back-upverificatie blijft open. De weigering op een
  niet-gecommitte werkboom is opnieuw waargenomen. De werkstand is behouden; er is
  geen commit gemaakt om die controle te omzeilen. Na vastlegging van de bronversie
  moet `sh scripts/verify-f2.6.sh` nog draaien. De verplichte integratiesuite is wel groen.
- `catalog.py` en `completeness.py` staan nog niet expliciet in het bestaande
  import-linter-contract voor infrastructuurvrije publieke operaties. Ze bevatten
  uitsluitend standaardbibliotheek- en Evidence-rekenkernimports. De beschermde
  `backend/pyproject.toml` is niet gewijzigd.
- De aansluiting op het jaarverslag voor D&A, schuld met/zonder leases, capex en
  leaseaflossingen staat open. De synthetische bevestigingen bewijzen geen werkelijke
  aansluiting. Geen F2.7-acceptatie of afvinkclaim; Erwin behoudt de eigenaarsacceptatie
  en de controle van F2.6 op aimm-dev na release.
- De eerdere serverfout `Unsupported operand types: string + string` is tijdens deze
  uitvoering niet teruggekomen. PromptManager-code is niet gewijzigd.
- Niet gepusht, gemerged, gereleased of gedeployd; dat doet de server.

## Herstel R1-F1 en R1-F2

Op 5 november 2026 uitsluitend de twee open reviewbevindingen hersteld.
Deze ronde wijzigt `backend/src/aimm/evidence/completeness.py`,
`backend/tests/test_evidence_volledigheid.py` en dit verslag. De bestaande
todo-verwijzing naar dit verslag blijft geldig; F2.7 blijft onafgevinkt.

- **R1-F1:** vóór selectie en conflictbeoordeling toetst de controle de waarde.
  Numerieke invoer moet een eindige `Decimal` zijn; NaN (ook signaling NaN),
  positieve/negatieve oneindigheid en strings voor numerieke scalaire begrippen
  geven ongeldig, zonder resultaatwaarde. Geen parsing of vervangende nul.
  Niet-lege tekst blijft bruikbaar voor `tekst`, `volgens_maatstaf` en de al
  bestaande verwijzing naar een volledige reeks. Lege of alleen uit witruimte
  bestaande tekst/verwijzingen zijn ongeldig. Eindige decimalen behouden hun
  waarde, inclusief nul en negatieve getallen; aanvullende teken-/broncriteria
  vallen nog steeds onder de hierboven beschreven begrenzing van deze proef.
- **R1-F2:** bij het ene vereiste reeksbereik van een begrip blijven alle aanwezige
  periodewaarnemingen kandidaat. De bestaande validatie toetst daarna soort en
  dekking. Een slotkoersreeks met `kind='boekjaar'` geeft daardoor ongeldig met
  reden `periodesoort boekjaar, verwacht reeks`, zonder waarde. Datumwaarnemingen
  blijven afzonderlijk gekoppeld aan hun datum.
- **Regressies:** acht onbruikbare numerieke waarden, behoud van legitieme tekst
  en reeksverwijzingen en de verkeerde periodesoort van de slotkoersreeks.
  De twee bestaande synthetische snapshotuitkomsten blijven ongewijzigd.

### Uitvoering herstelronde

Logpaden zijn relatief aan de worktree-root; alle commando's zijn hier uitgevoerd.

| Commando/controle | Exit | Waargenomen resultaat | Log |
|---|---|---|---|
| `cd backend && uv run --locked pytest -m 'not integration' -q -k 'onbruikbare_numerieke or tekst_en_reeks or reeks_met_verkeerde'` vóór herstel | 1 | 9 fouten reproduceren R1-F1/R1-F2; tekstgeval slaagt | `artifacts/f2-7-repair-red.log` |
| `cd backend && uv run --locked pytest -m 'not integration' -v -k volledigheid` na herstel | 0 | 27 geslaagd, inclusief beide oorspronkelijke snapshotuitkomsten | `artifacts/f2-7-repair-volledigheid.log` |
| `sh scripts/check.sh` na formattering en herstel van één lintpunt | 0 | `LAAG 1 GESLAAGD`; 65 tests geslaagd, 8 integration uitgesloten; lint, typen, importgrenzen, frontend en API-typedrift groen | `artifacts/f2-7-repair-layer1.log` |
| `docker compose run --build --rm test` | 0 | 8 integratietests geslaagd, inclusief 4 bestaande Evidence-tests | `artifacts/f2-7-repair-compose.log` |
| `sh scripts/verify-f2.6.sh` | 1 | Stap 0 weigert de niet-gecommitte werkstand; deze afzonderlijke verificatie blijft open | `artifacts/f2-7-repair-verify-f2.6.log` |
| `python3`-invariantencontrole tegen broncommit `c20fa43a4537abb4a19941c0da9f154a3967382e` | 0 | Frozen spec-hash, beschermde paden, migraties, F2.6-code/contracten, canonical §2/§5 en open voorwaarde behouden; todo onafgevinkt | `artifacts/f2-7-repair-invariants.log` |
| `git diff --check` | 0 | Geen witruimtefouten; het log bevat tevens de gelezen herstel-diff (`diff -u`: exit 1 wegens de verwachte wijzigingen) | `artifacts/f2-7-repair-selfcheck.log` |

### Zelfcontrole en overdracht herstelronde

Zelfcontrole: geen aanvullende bevindingen na herstel (Correct, Consistent,
Compleet, DRY, YAGNI, KISS). De herstel-diff is gelezen tegenover de bij aanvang
in `artifacts/f2-7-repair-before-*.py` bewaarde bestanden, ook omdat de F2.7-code
nog niet gevolgd is in Git. Normaal geval: eindige gekozen numerieke waarden,
tekst en reeksverwijzingen geven beschikbaar; het volledige snapshot blijft
volledig. Faalgeval: onbruikbare omzet geeft één ongeldige combinatie zonder
waarde en onvolledig; verkeerde reekssoort geeft ongeldig in plaats van
ontbrekend. Ongeldige decimalen bereiken ook de vergelijking voor conflicten
niet. Geen opslag, netwerk, transactie of resource-opruiming toegevoegd.

De bestaande open voorwaarden uit dit verslag blijven staan: aparte F2.6-verificatie,
expliciete import-linterdekking van de twee nieuwe rekenkernmodules en de
jaarverslagaansluiting/eigenaarsacceptatie. Broncriteria en spec zijn niet aangepast.
De gewijzigde werkstand wordt overgedragen voor een nieuwe onafhankelijke review;
deze bouwstap heft het huidige FAIL niet op. Geen commit, push, merge, release of deploy.

## Run #93: validatie op main

Uitgevoerd door Claude op 5 november 2026 in worktree `delivery/run-93-f2-7`, vanaf
broncommit `f5f8e92`. De F2.7-code van run #92 was al gemerged; de branch was bij
aanvang gelijk aan `main`. De hele F2.7-eindstand (contracten, catalogus, controle,
tests) is opnieuw tegen de spec gelegd. Eerdere claims in dit verslag zijn niet als
bewijs gebruikt.

**Wijziging:** alleen de moduledocstring van `backend/src/aimm/evidence/catalog.py`.
Bij het naast elkaar leggen van `CATALOG` en canonical-validatie §2 (alle 52 begrippen:
periode, eenheid/valuta, bron, V/V*/O) bleek één afwijking niet vastgelegd: §2 vraagt
voor guidance de laatste en vorige versie, de catalogus vraagt één waarneming op de
peildatum. Geen inhoudelijke catalogswijziging, dus `CATALOG_VERSION` bleef 1. De
overige afwijkingen stonden al in docstring of verslag (zie Cataloguskeuzes en grenzen).
*Gecorrigeerd:* deze vergelijking zag de leaseaflossingen (bron D) als conform §2 en
miste dat de spec voor dit begrip documentbevestiging eist; zie Herstel R1-F1.

**Guidance-afwijking tegen de acceptatie.** De beoordeelbare acceptatie staat
afwijkingen van §2 toe als ze met reden in code of verslag staan. De eerste
formulering van de reden ("versies vragen opslag") klopte niet: de controle krijgt
gewone waarden, dus opslag is niet de beperking. De werkelijke reden is dat de invoer
die de spec voorschrijft (periode of datum, waarde, eenheid, valuta, bron, gekozen)
geen publicatiedatum kent; twee versies op de peildatum zouden als conflict tellen.
De docstring noemt nu die reden. Guidance is O; volgens de spec verandert een
ontbrekend O-begrip de samenvatting niet, dus de afwijking raakt geen meetbare
acceptatie. Een publicatiedatum op `Observation` toevoegen valt buiten de spec.

**Rekenkern infrastructuurvrij.** `catalog.py` importeert alleen `datetime` en
Evidence-contracten; `completeness.py` alleen standaardbibliotheek, de catalogus en
de contracten. `contracts.py` staat al in het bestaande import-linter-contract. Een
tijdelijke import-linter-configuratie buiten `pyproject.toml` met hetzelfde verbod
(plus `aimm.evidence.adapters`, `aimm.evidence.api`, `aimm.application`) voor beide
modules is KEPT; een negatieve controle met `aimm.evidence.adapters.postgres` als bron
breekt dat contract wel (exit 1), dus de controle onderscheidt. Na `import
aimm.evidence.completeness` in een schone interpreter is geen infrastructuurmodule
geladen. De bescherming tegen toekomstige regressie ontbreekt nog in `check.sh`; zie
Open punten.

**Logica nagelopen, geen fout gevonden:** volgorde van de statusregels, E→D-bevestiging
(leverancier en handmatig), conflict zonder keuze, uitvouwing met 53-wekenjaar en
samenvallende jaar-/Q4-ultimo (12 datums voor de aandelenstand), kalenderweigering,
onbruikbare waarden, het ontbreken van een waarde bij elke niet-beschikbare status.
Een niet-gekozen geldige waarneming zonder alternatief geeft ontbrekend met reden
"geen gekozen waarneming" (plan, regel 6); een datumwaarneming voor een periodebegrip
wordt niet gekoppeld en telt als ontbrekend.

### Uitvoering run #93

Logpaden relatief aan de worktree-root; alle commando's na de laatste docstringwijziging.

| Commando/controle | Exit | Waargenomen resultaat | Log |
|---|---|---|---|
| `sh scripts/check.sh` | 0 | `LAAG 1 GESLAAGD`; 65 geslaagd, 8 integration uitgesloten | `artifacts/f2-7-run93b-layer1.log` |
| `docker compose run --build --rm test` | 0 | 8 integratietests geslaagd | `artifacts/f2-7-run93b-compose.log` |
| `cd backend && uv run --locked pytest -m "not integration" -v -k volledigheid` | 0 | 27 geslaagd | `artifacts/f2-7-run93b-volledigheid.log` |
| `uv run --locked lint-imports --config ../artifacts/f2-7-run93-rekenkern.importlinter.ini` en importcontrole in schone interpreter | 0 | Contract KEPT; geen verboden modules geladen | `artifacts/f2-7-run93-rekenkern-imports.log` |
| Negatieve controle: hetzelfde contract met `aimm.evidence.adapters.postgres` als bron | 1 | Contract BROKEN, zoals bedoeld | — |
| `sh scripts/verify-select.sh main` | 0 | Alleen `sh scripts/check.sh`; HEAD is gelijk aan `main`, dus de selectie ziet de ongecommitte docstring niet. Voor alleen `catalog.py` volgt geen ander verify-script | — |
| `git diff --check`; diff van beschermde paden en `backend/migrations` tegen `main`; SHA-256 van `spec.md` | 0 | Geen witruimtefouten, geen wijziging aan beschermde paden of migraties; spec-hash gelijk aan het frozen manifest | — |

Eerdere runs in deze ronde (`artifacts/f2-7-run93-layer1*.log`,
`artifacts/f2-7-run93-compose*.log`, `artifacts/f2-7-run93-volledigheid.log`, alle
exit 0) draaiden vóór de laatste docstringwijziging en tellen niet als eindbewijs.

### Zelfcontrole run #93

Zelfcontrole: 1 punt hersteld (Correct).

| Vraag | Bevinding |
|---|---|
| Correct | De eerder in deze run toegevoegde reden voor de guidance-afwijking was onjuist (opslag); vervangen door de werkelijke reden (geen publicatiedatum in de invoer). Normaal geval (volledig snapshot) en faalgeval (onvolledig snapshot, valuta USD) door de code gelopen; geen fout. |
| Consistent | Niets. Plan, contracten, ARCHITECTURE.md, besluit 5 in canonical-validatie en de onafgevinkte todo passen bij de code. |
| Compleet | Niets. Alle meetbare acceptatiepunten hebben een test of een gedraaid commando; geen termen verwijderd of hernoemd. |
| DRY | Niets. De afwijking staat één keer in de docstring; het verslag verwijst ernaar. |
| YAGNI | Niets. Geen code toegevoegd; de tijdelijke importconfiguratie staat alleen in `artifacts/`. |
| KISS | Niets. |

### Open punten

- `catalog.py` en `completeness.py` staan niet in het import-linter-contract
  "Publieke contracten en operaties importeren geen infrastructuur". Ze zijn nu
  aantoonbaar infrastructuurvrij (zie hierboven), maar `check.sh` vangt een
  toekomstige regressie niet. Aanvullen vraagt een wijziging aan het beschermde
  `backend/pyproject.toml`; die beslissing ligt bij de eigenaar.
- De aansluiting op het jaarverslag (D&A, schuld met/zonder leases, capex,
  leaseaflossingen) blijft open; F2.7 blijft onafgevinkt in de todo.
- `sh scripts/verify-f2.6.sh` is niet gedraaid: `verify-select.sh` selecteert hem niet
  voor deze diff en F2.6-code is ongewijzigd. De eigenaarscontrole van F2.6 op
  aimm-dev na release blijft staan.
- Geen reviewuitspraak; de eindstand gaat naar onafhankelijke review.
- Niet gecommit, gepusht, gemerged, gereleased of gedeployd; dat doet de server.

## Herstel R1-F1 (run #93)

Uitgevoerd door Claude op 5 november 2026 in dezelfde worktree, na de validatie
hierboven. Spec en beschermde paden zijn niet gewijzigd.

**Bevinding (geldig).** `leaseaflossingen` stond als bron D in de catalogus.
`_unconfirmed` dwingt documentbevestiging alleen af bij E→D, dus een gekozen
leveranciers- of handmatige leaseaflossing zonder `document_confirmed` werd beschikbaar
met waarde. De spec (Acceptatietest eigenaar) eist dat leaseaflossingen tot de
aansluiting op het jaarverslag niet beschikbaar zijn zonder documentbevestiging.

**Herstel.**

- `backend/src/aimm/evidence/catalog.py`: `leaseaflossingen` heeft nu bron E→D;
  `CATALOG_VERSION` is 2 (inhoudelijke wijziging). De moduledocstring legt de
  afwijking van canonical-validatie §2 (daar bron D) met reden vast. De controle zelf is
  niet gewijzigd: E→D geeft al precies het gevraagde gedrag.
- `backend/tests/test_evidence_volledigheid.py`: nieuwe geparametriseerde test
  `test_volledigheid_leaseaflossingen_vragen_documentbevestiging`. Een gekozen
  onbevestigde leveranciers- of handmatige waarneming geeft ongeldig zonder waarde; een
  bevestigde leverancierswaarneming en een documentwaarneming geven beschikbaar met
  waarde. Vóór de catalogswijziging faalden de twee onbevestigde gevallen (beschikbaar
  in plaats van ongeldig); daarna slagen alle vier.
- De testsnapshots zijn ongewijzigd. De fixture maakt van een E→D-begrip een bevestigde
  leverancierswaarneming, dus het volledige snapshot blijft volledig en het onvolledige
  snapshot houdt precies dezelfde twee afwijkingen.

### Uitvoering herstel R1-F1

Logpaden relatief aan de worktree-root; alle commando's na de laatste codewijziging.

| Commando/controle | Exit | Waargenomen resultaat | Log |
|---|---|---|---|
| Nieuwe test vóór de catalogswijziging (`pytest -k leaseaflossingen`) | 1 | 2 gefaald (leverancier en handmatig onbevestigd), 2 geslaagd | — |
| `sh scripts/check.sh` | 0 | `LAAG 1 GESLAAGD`; 69 geslaagd, 8 integration uitgesloten | `artifacts/f2-7-run93-r1f1-layer1.log` |
| `docker compose run --build --rm test` | 0 | 8 integratietests geslaagd | `artifacts/f2-7-run93-r1f1-compose.log` |
| `cd backend && uv run --locked pytest -m "not integration" -v -k volledigheid` | 0 | 31 geslaagd, waaronder de vier leaseaflossingengevallen | `artifacts/f2-7-run93-r1f1-volledigheid.log` |
| `sh scripts/verify-select.sh main` | 0 | Alleen `sh scripts/check.sh`; de wijzigingen zijn nog niet gecommit, dus de selectie ziet ze niet. Voor `catalog.py` en de testmodule volgt geen ander verify-script | — |
| `git diff --check`; diff tegen `main` van migraties, `backend/pyproject.toml`, `scripts`, CI en hooks; SHA-256 van `spec.md` | 0 | Geen witruimtefouten, geen wijziging aan die paden; spec-hash gelijk aan het frozen manifest | — |

De eerdere run-#93-logs (`artifacts/f2-7-run93b-*`) draaiden vóór dit herstel en tellen
niet als eindbewijs.

### Zelfcontrole herstel R1-F1

Zelfcontrole: 1 punt hersteld (Consistent).

| Vraag | Bevinding |
|---|---|
| Correct | Normaal geval (documentwaarneming, bevestigde leverancier) en faalgeval (onbevestigde leverancier/handmatig) zijn de testgevallen; geen waarde bij ongeldig. |
| Consistent | De validatie hierboven noemde `CATALOG_VERSION` 1 en geen catalogswijziging; gemarkeerd als gecorrigeerd. `contracts.py` beschrijft E→D al passend. |
| Compleet | Geen termen hernoemd; `CATALOG_VERSION` wordt alleen via de constante gebruikt. |
| DRY | De reden staat één keer, in de docstring; het verslag verwijst ernaar. |
| YAGNI | Eén catalogusregel, één versieverhoging, één test. |
| KISS | Geen wijziging aan de controle; de bestaande E→D-regel volstaat. |

### Open punten na herstel

- De open punten van run #93 hierboven blijven staan (import-linter-contract voor
  `catalog.py`/`completeness.py`, jaarverslagaansluiting, F2.6-eigenaarscontrole).
- Na de jaarverslagaansluiting beslist de eigenaar of `leaseaflossingen` terug naar D
  gaat; dat is dan opnieuw een nieuwe catalogusversie.
- Geen reviewuitspraak; niet gecommit, gepusht, gemerged, gereleased of gedeployd.

## Run #94: validatie op main

Uitgevoerd door Claude op 6 november 2026 in worktree `delivery/run-94-f2-7`, vanaf
broncommit `99d011f`. De F2.7-code met het herstel van R1-F1 was al gemerged; de branch
was bij aanvang gelijk aan `main`. Deze ronde kreeg geen open bevindingen mee.
Er is geen code gewijzigd; alleen dit verslag.

**Nagelopen tegen de spec.** `completeness.py` opnieuw gelezen: statusvolgorde,
E→D-bevestiging, waarde alleen bij beschikbaar, kalenderweigering en uitvouwing. De
aanname in `_matches` dat een begrip ten hoogste één vereist reeksbereik heeft, klopt
met de catalogus: geen begrip combineert `series_from` en `series_years`. De
uitkomst van de twee snapshots is ook buiten de testasserties om waargenomen:

- volledig snapshot: `volledig`, catalogusversie 2, 507 combinaties, geen V-afwijking;
- onvolledig snapshot: `onvolledig`, precies `capex_totaal` 2022 ontbrekend en
  `aandelen_uitstaand` op 2025-11-05 conflicterend (handmatig, leverancier), beide
  zonder waarde; een tweede aanroep met dezelfde invoer gaf een gelijk resultaat.

### Uitvoering run #94

Logpaden relatief aan de worktree-root.

| Commando/controle | Exit | Waargenomen resultaat | Log |
|---|---|---|---|
| `sh scripts/check.sh` | 0 | `LAAG 1 GESLAAGD`; 69 geslaagd, 8 integration uitgesloten | `artifacts/f2-7-run94-layer1.log` |
| `docker compose run --build --rm test` | 0 | 8 integratietests geslaagd | `artifacts/f2-7-run94-compose.log` |
| `cd backend && uv run --locked pytest -m "not integration" -v -k volledigheid` | 0 | 31 geslaagd | `artifacts/f2-7-run94-volledigheid.log` |
| Snapshotuitkomst via `check_completeness` op beide fixtures | 0 | Zie hierboven | `artifacts/f2-7-run94-demo.log` |
| `sh scripts/verify-select.sh main` | 0 | Alleen `sh scripts/check.sh` | — |
| SHA-256 van `spec.md` | — | Gelijk aan het frozen manifest | — |

Zelfcontrole: geen (alleen het verslag gewijzigd).

### Open punten run #94

Ongewijzigd ten opzichte van run #93: het import-linter-contract voor `catalog.py`
en `completeness.py` (vraagt een wijziging aan het beschermde
`backend/pyproject.toml`, besluit van de eigenaar), de jaarverslagaansluiting (F2.7
blijft onafgevinkt) en de F2.6-eigenaarscontrole op aimm-dev na release. Niet
gecommit, gepusht, gemerged, gereleased of gedeployd.

### Zelfcontrole run #94 (op de bestaande implementatie)

Uitgevoerd op `catalog.py`, `completeness.py`, de F2.7-typen in `contracts.py` en
`test_evidence_volledigheid.py` tegen de spec. Uitkomst: geen concrete tekortkoming;
geen code gewijzigd. Randgevallen nagelopen met `check_completeness` op varianten van de
testsnapshots (`artifacts/f2-7-run94-zelfcontrole.log`, exit 0).

| Vraag | Bevinding |
|---|---|
| Correct | Normaal geval: `aandelen_uitstaand` (E→D) uit een document op de peildatum is beschikbaar met waarde. Faalgeval: een gekozen leverancierswaarde zonder documentbevestiging is ongeldig zonder waarde en maakt het snapshot onvolledig. Twee geldige waarden zonder keuze naast een ongeldige USD-waarneming geven conflicterend, zonder waarde. Statusvolgorde komt overeen met het plan. Kalenderuitvouwing van capex: vijf boekjaren 2020–2024 (2020 met 53 weken) en acht kwartalen 2023-Q4 t/m 2025-Q3. Onvolledig snapshot: precies capex 2022 ontbrekend en aandelenstand 2025-11-05 conflicterend, beide zonder waarde. Kalenderweigering (omgekeerd, dubbel, overlap, te kort) zit in `_closed` en is getest. |
| Consistent | Catalogusdekking: §2 telt 51 rijen, de catalogus 52 begrippen; het verschil is de gedocumenteerde splitsing van rentelasten. Leaseaflossingen D→E→D staat met reden in de docstring (versie 2). De E→D-regel in `_unconfirmed` past bij de docstring van `Observation`. |
| Compleet | Alle onderdelen van de spec aanwezig: catalogusvelden, invoer zonder opslag, vier statussen, samenvatting per begrip en verplichting, `blocked_calculations`, catalogusversie, twee synthetische snapshots. Geen hernoemde termen. |
| DRY | Niets gevonden. |
| YAGNI | Niets gevonden; geen opslag, route of migratie. |
| KISS | Niets gevonden. |

**Toekomstige verbeteringen (geen tekortkoming tegen de spec):**

- Een waarneming met een periode voor een datumbegrip (bijvoorbeeld `aandelen_uitstaand`)
  koppelt aan geen combinatie en geeft daarom ontbrekend in plaats van ongeldig. De
  uitkomst blijft veilig: geen waarde, niet beschikbaar, snapshot onvolledig. De spec
  bepaalt niet aan welke datum zo'n waarneming hoort; de koppeling hoort bij de invoer
  van F2.9.
- Import-linterdekking: `aimm.evidence.catalog` en `aimm.evidence.completeness`
  staan niet in het contract "Publieke contracten en operaties importeren geen
  infrastructuur". Vandaag importeren ze alleen `datetime`, `decimal`,
  `collections.abc` en Evidence-contracten; een toekomstige regressie vangt
  `check.sh` niet. Toevoegen vraagt een wijziging aan het beschermde
  `backend/pyproject.toml` en blijft een besluit van de eigenaar.

Geen testruns herhaald: deze ronde wijzigde alleen dit verslag; de controles in de
tabel hierboven gelden voor dezelfde code. F2.7 blijft onafgevinkt in de todo tot de
jaarverslagaansluiting er is.
