# F2.7 — Uitvoering en overdracht

Actuele herstelronde: R1-F1 en R1-F2 zijn hieronder onder
**Herstel R1-F1 en R1-F2** verantwoord. De eerdere bouwresultaten hieronder zijn
historie; het onafhankelijke reviewverdict blijft FAIL in afwachting van nieuwe review.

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
