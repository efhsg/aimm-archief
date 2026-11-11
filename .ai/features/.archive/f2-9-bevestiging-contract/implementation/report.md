# Verslag run 118 — F2.9 bevestiging: contract

De kern van deze spec staat al op `main` sinds run 116 (`382729f`, herstelronde R4-F1):
`SourceListings`, `ConfirmationState`, `CombinationKey` in `evidence/contracts.py`,
`Evidence.confirmation`, het lezen van bronwaarden in Evidence, `_source_listings` in
Application, het importcontract en de documentatie. Deze run voegt de twee open
integratietests toe (Meetbare acceptatie 5 en 7). Productiecode, migraties, frontend en
`scripts/verify-f2.9-live.sh` zijn niet gewijzigd.

## Wijzigingen

- `backend/tests/test_kalender_integration.py`:
  `test_twee_noteringen_elk_met_een_bron_geven_beide_bronwaarden_in_het_snapshot`
  (acceptatie 5). ESEF-identifier op de ene notering, EODHD op de andere. De bevestiging
  toont beide bronnen en geen ontbrekende bron; het snapshot bewaart `netto_omzet` als
  `bevestigd` met `("esef", "25", "25 ifrs-full:Revenue …")` en
  `("eodhd", <leverings-ID van de import>, "Financials.Income_Statement.yearly.2025-12-31.totalRevenue")`.
  Nul requests na de import.
- `backend/tests/test_waarneming_integration.py`:
  `test_ambigue_eodhd_bron_weigert_alleen_een_correctie_zonder_request` (acceptatie 7). Twee
  geldige EODHD-identifiers, kalender en actief document: zonder `--corrigeert` exit 0 en de
  waarneming wordt teruggelezen; met `--corrigeert eodhd` exit 1 met
  `heeft 2 geldige eodhd-identifiers; verwacht precies één`, en de tellingen blijven gelijk.
  Nul requests.

Bestaande tests zijn niet gewijzigd (alleen toevoegingen en één import).

## Controles

| Acceptatie | Commando | Exit | Beslissende uitvoer |
|---|---|---|---|
| 1 (deel) | `uv run --locked ruff format tests/`, `ruff check tests/`, `mypy` | 0 | `All checks passed!`; `Success: no issues found in 81 source files` |
| 2 | de drie `grep`s uit de spec op `backend/src/aimm/application` | 1 (elk) | geen uitvoer |
| 3 | `uv run --locked lint-imports` | 0 | `Application gebruikt alleen de voordeur van Evidence KEPT`; `Contracts: 7 kept, 0 broken.` |
| 3 (proef, teruggezet) | `import aimm.evidence.completeness` in `use_cases.py`, `lint-imports` | 1 | `Application gebruikt alleen de voordeur van Evidence BROKEN`; `aimm.application.use_cases -> aimm.evidence.completeness (l.11)` |
| 4, 5, 7, 8 | `docker compose run --build --rm test pytest -m integration tests/test_kalender_integration.py tests/test_waarneming_integration.py tests/test_keuze_snapshot_integration.py tests/test_bevestiging.py tests/test_snapshot.py tests/test_bevestiging_http_integration.py -q` | 0 | `30 passed, 23 deselected` |
| 5, 7 (mutatie, teruggezet) | EODHD leest van de ESEF-notering, en noteringen ook zonder correctie; dezelfde twee tests | 1 | beide nieuwe tests `FAILED` |
| 6, 9 | `git diff main...HEAD -- backend/src frontend backend/migrations scripts/verify-f2.9-live.sh` | 0 | leeg |
| Selectie | `sh scripts/verify-select.sh` | 0 | `sh scripts/check.sh`, `docker compose run --build --rm test` (draait de server) |

Acceptatie 6 is op deze branch triviaal: `completeness.py` en `evidence/adapters/postgres.py`
wijzigen hier niet. De verhuizing van `CombinationKey` zat in run 116.

## Open punten

- `sh scripts/check.sh` en de volledige integratiesuite zijn niet door de bouwer gedraaid;
  die draait de server (`.ai/loop.json`).
- De Acceptatietest eigenaar (`verify-f2.9-live.sh`) vraagt `EODHD_API_KEY` en een betaalde
  request en is niet gedraaid.
- Zelfcontrole: 1 punt hersteld (Correct: de controle op een ontbrekende bron matchte eerst
  ook de filingcontrole "kostprijs ontbreekt"; nu op "geen geldige").

## Herstelronde P1-F1

Start van de ronde: `5e34f7d`. Geen code- of scriptwijziging; P1-F1 is in deze branch niet
op te lossen zonder de spec te schenden. Het herstel ligt bij de eigenaar van `spec.md`.

**Oorzaak.** De verwachte regels in Acceptatietest eigenaar stap 2 (`; corrigeert eodhd
89357000000.00 — levering `, de geweigerde keuze met alleen ESEF en `gekozen: document
89356000000 EUR`) komen uit de live-proef vóór `616686f` (esef-leidend-1, op `main` vóór de
broncommit `c4660a5`). Controle:

- `git show 616686f^:scripts/verify-f2.9-live.sh | grep -n "corrigeert eodhd\|gekozen: document\|alleen ESEF"`
  → treffers op regel 13, 204, 207, 220, 257-262 en 274-275.
- Dezelfde `grep` op de huidige `scripts/verify-f2.9-live.sh` → geen treffers. Sinds ESEF
  leidend doorloopt de proef een documentcorrectie op ESEF met 2895000001 EUR (regel 292-341)
  en weigert een keuze bij `leidend` (regel 380-384).
- `git diff --stat main...HEAD -- scripts/verify-f2.9-live.sh` → leeg. Stap 1 en Keuze 3
  eisen dat de proef ongewijzigd blijft.

Het script aanpassen zou stap 1 doen falen. De oude EODHD-correctie terugbrengen zou het op
`main` vrijgegeven gedrag van ESEF leidend terugdraaien. Beide vallen buiten deze spec.

**Snapshot na het intrekken.** De proef verwacht een *ander* ID dan het keuzesnapshot
(regel 365-367: `nieuw` of `bestaand`, en `!= $snapshot_id`). Het waargenomen
`4e65aeb5 (bestaand)` is het eerste snapshot: na het intrekken zijn de gegevens weer gelijk
aan die van het eerste snapshot. Dat volgt de beschermde invariant "voor ongewijzigde
gegevens geeft `snapshot maken` het bestaande snapshot terug". Het is geen fout in de code.

**Gevolg.** De waargenomen run (exit 0, `VERIFICATIE GESLAAGD`, bronversie gelijk, werkboom
schoon, zelfde snapshot-ID na de herimport) voldoet aan het akkoordcriterium "stap 1 geen
uitvoer en stap 2 exit 0". Alleen de opsomming van verwachte logregels in stap 2 is
verouderd. Voorstel voor de eigenaar: vervang in stap 2 die opsomming door de huidige regels,
bijvoorbeeld `; corrigeert esef 2895000000.0 — filing `, de geweigerde keuze bij `leidend`,
`keuze $choice_id: Proef: documentcorrectie`, hetzelfde snapshot-ID na de herimport en na
het intrekken een ander ID dan het keuzesnapshot.

Zelfcontrole: geen (alleen dit verslag gewijzigd). Geen testruns: alleen Markdown gewijzigd.

## Herstelronde P2-F1

Start van de ronde: `1446546`. Geen code- of scriptwijziging. P2-F1 (en review R2-F1) is
dezelfde tegenstrijdigheid als P1-F1: stap 2 van Acceptatietest eigenaar noemt regels van de
proef vóór `616686f`, terwijl stap 1 en Keuze 3 eisen dat de proef ongewijzigd blijft. Alleen
de eigenaar van `spec.md` kan dit oplossen.

Controle in deze ronde:

- `git show c4660a5:scripts/verify-f2.9-live.sh | diff -q - scripts/verify-f2.9-live.sh` →
  geen verschil; de proef is gelijk aan de broncommit van de spec.
- `git log --oneline -- scripts/verify-f2.9-live.sh` → laatste wijzigingen `a373011` en
  `616686f` (ESEF leidend), beide op `main` vóór `c4660a5`.
- Log `artifacts/verify-f2.9-live-20261111T042500Z.log`: regel 3156
  `Snapshot 9b1c340e-… (nieuw)` (eerste snapshot, vóór de correctie), regel 7639 `eb9f88db-…
  (nieuw)` (met keuze), regel 8003 `eb9f88db-… (bestaand)` (na herimport), regel 11039
  `9b1c340e-… (bestaand)` (na intrekken). Na het intrekken zijn de gegevens gelijk aan die
  van het eerste snapshot, dus geeft `snapshot maken` dat snapshot terug: de beschermde
  invariant "voor ongewijzigde gegevens het bestaande snapshot". Het ID verschilt van het
  keuzesnapshot, zoals de proef toetst.

Mogelijke routes, alle buiten het mandaat van de bouwer:

1. De eigenaar vervangt in stap 2 de opsomming door de regels van de huidige proef (voorstel
   onder Herstelronde P1-F1). De run van 04:25 voldoet daar al aan.
2. De proef aanpassen: stap 1 faalt dan.
3. De oude EODHD-correctie terugbrengen: draait het vrijgegeven ESEF leidend terug.

Zelfcontrole: geen (alleen dit verslag gewijzigd). Geen testruns: alleen Markdown gewijzigd.

## Herstelronde P3-F1

Start van de ronde: `47f4f32`. Geen code- of scriptwijziging. P3-F1 (en review R3-F1) is
voor de derde keer dezelfde tegenstrijdigheid als P1-F1 en P2-F1. Stap 2 van Acceptatietest
eigenaar verwacht regels van de proef vóór `616686f`. Stap 1 en Keuze 3 eisen dat de proef
ongewijzigd blijft. Een herhaalde herstelronde van de bouwer lost dit niet op; alleen de
eigenaar van `spec.md` kan dat.

Controle in deze ronde:

- `git show c4660a5:scripts/verify-f2.9-live.sh | diff -q - scripts/verify-f2.9-live.sh` →
  geen verschil.
- `grep -c "corrigeert eodhd\|gekozen: document" scripts/verify-f2.9-live.sh` → `0`.
- `git show 616686f^:scripts/verify-f2.9-live.sh` regel 295-303: de oude proef eiste na het
  intrekken `(nieuw)`. De huidige proef (regel 363-367) accepteert `nieuw` of `bestaand`, mits
  anders dan het keuzesnapshot. Het waargenomen `5b5ed0c2 (bestaand)` voldoet daaraan.

Het besluit ligt bij Erwin: stap 2 van de spec herzien naar de huidige proef (voorstel onder
Herstelronde P1-F1), of de proef als bewust gewijzigd toestaan in stap 1. De run van 04:30
(`artifacts/verify-f2.9-live-20261111T043012Z.log`, exit 0) voldoet al aan de huidige proef.

Zelfcontrole: geen (alleen dit verslag gewijzigd). Geen testruns: alleen Markdown gewijzigd.

## Herstelronde P4-F1

Start van de ronde: `02df49d`. Geen code- of scriptwijziging. P4-F1 (en review R4-F1) is
voor de vierde keer de tegenstrijdigheid uit Herstelronde P1-F1. Stap 2 verwacht regels van de
proef vóór `616686f`. Stap 1 en Keuze 3 eisen een ongewijzigde proef.

Controle in deze ronde:

- `git show c4660a5:scripts/verify-f2.9-live.sh | diff -q - scripts/verify-f2.9-live.sh` →
  exit 0, geen verschil.
- `grep -c "corrigeert eodhd\|gekozen: document\|alleen ESEF" scripts/verify-f2.9-live.sh` → `0`.
- `git diff --stat HEAD...main` → leeg; `main` heeft spec en proef niet herzien.
- Waargenomen run (`artifacts/verify-f2.9-live-20261111T043524Z.log`, exit 0): na het intrekken
  `3e97d191-… (bestaand)`, het snapshot van vóór de correctie. Dat volgt de beschermde
  invariant voor ongewijzigde gegevens en voldoet aan regel 365-367 van de proef.

Het besluit ligt bij Erwin: stap 2 herzien naar de huidige proef (voorstel onder Herstelronde
P1-F1), of de proef als bewust gewijzigd toestaan in stap 1. Een volgende herstelronde van de
bouwer verandert hier niets aan.

Zelfcontrole: geen (alleen dit verslag gewijzigd). Geen testruns: alleen Markdown gewijzigd.

## Herstelronde P5-F1

Start van de ronde: `480d8a9`. Geen code- of scriptwijziging. P5-F1 (en review R5-F1) is
voor de vijfde keer de tegenstrijdigheid uit Herstelronde P1-F1. Stap 2 verwacht regels van de
proef vóór `616686f`. Stap 1 en Keuze 3 eisen een ongewijzigde proef.

Controle in deze ronde:

- `git show c4660a5:scripts/verify-f2.9-live.sh | diff -q - scripts/verify-f2.9-live.sh` →
  exit 0, geen verschil.
- `grep -c "corrigeert eodhd\|gekozen: document\|alleen ESEF" scripts/verify-f2.9-live.sh` → `0`.
- `git log --oneline HEAD..main` → leeg; `main` heeft spec en proef niet herzien.
- `sha256sum spec.md` → `71ed8634…`, gelijk aan de geaccepteerde spec.
- Waargenomen run (`artifacts/verify-f2.9-live-20261111T044031Z.log`, exit 0): na het intrekken
  `db34dc1d-… (bestaand)`, het snapshot van vóór de correctie, en anders dan het keuzesnapshot
  `b7968a08-…`. Dat volgt de beschermde invariant voor ongewijzigde gegevens.

Het besluit ligt bij Erwin: stap 2 herzien naar de huidige proef (voorstel onder Herstelronde
P1-F1), of de proef als bewust gewijzigd toestaan in stap 1. Zonder dat besluit levert een
volgende herstelronde hetzelfde resultaat.

Zelfcontrole: geen (alleen dit verslag gewijzigd). Geen testruns: alleen Markdown gewijzigd.

## Herstelronde P6-F1

Start van de ronde: `b52bcf9`. Geen code- of scriptwijziging. P6-F1 (en review R6-F1) is
voor de zesde keer de tegenstrijdigheid uit Herstelronde P1-F1. Stap 2 verwacht regels van de
proef vóór `616686f`. Stap 1 en Keuze 3 eisen een ongewijzigde proef.

Controle in deze ronde:

- `git show c4660a5:scripts/verify-f2.9-live.sh | diff -q - scripts/verify-f2.9-live.sh` →
  exit 0, geen verschil.
- `grep -c "corrigeert eodhd\|gekozen: document\|alleen ESEF" scripts/verify-f2.9-live.sh` → `0`.
- `git log --oneline HEAD..main` → leeg; `main` heeft spec en proef niet herzien.
- `sha256sum spec.md` → `71ed8634…`, gelijk aan de geaccepteerde spec.
- Waargenomen run (`artifacts/verify-f2.9-live-20261111T044540Z.log`, exit 0): de herimport
  geeft hetzelfde snapshot (`8bb4525a-… (bestaand)`); na het intrekken volgt
  `ad8de57a-… (bestaand)`, het snapshot van vóór de correctie. Dat volgt de beschermde
  invariant voor ongewijzigde gegevens.

Het besluit ligt bij Erwin: stap 2 herzien naar de huidige proef (voorstel onder Herstelronde
P1-F1), of de proef als bewust gewijzigd toestaan in stap 1. Zonder dat besluit levert een
volgende herstelronde hetzelfde resultaat.

Zelfcontrole: geen (alleen dit verslag gewijzigd). Geen testruns: alleen Markdown gewijzigd.

## Herstelronde R7-F1 en P7-F1: eigenaarsbesluit

Start van de ronde: `b5fcfef`. Erwin heeft besloten: Keuze 3 en stap 2 van Acceptatietest
eigenaar sluiten aan op de bestaande ESEF-proef (route 1 uit Herstelronde P2-F1). Op zijn
opdracht is in deze ronde `spec.md` zelf gewijzigd. Productiecode, tests, beschermde paden en
`scripts/verify-f2.9-live.sh` zijn niet gewijzigd.

**Wijziging in `spec.md`.**

- Keuze 3 beschrijft de proef sinds ESEF leidend (`616686f`): een documentcorrectie op ESEF,
  een geweigerde en een gebonden keuze, een herimport en het intrekken, met snapshots.
- Stap 2 noemt nu de regels van de huidige proef: tweemaal `Bronversie <sha>, werkboom schoon`
  met dezelfde `<sha>`, de correctie `document 2895000001 EUR — … corrigeert esef
  2895000000.0 — filing 23719`, de regel `KEUZE resultaat_voor_belasting 2025: 2895000001 EUR;
  document; …`, `HERIMPORT: zelfde snapshot-ID`, `HERSTEL …`, `HISTORIE …` en `WEIGERING
  leidend: …`. Na het intrekken verschilt het snapshot-ID van het keuzesnapshot; het eerste
  snapshot terugkrijgen (`(bestaand)`) is toegestaan. Exit 0, `VERIFICATIE GESLAAGD` en het
  akkoordcriterium blijven gelijk.

**Aansluiting op de bevindingen.** R7-F1 en P7-F1 eisten `corrigeert eodhd 89357000000.00`
en `gekozen: document 89356000000 EUR`; die regels bestaan niet meer in de proef. De nieuwe
stap 2 noemt alleen regels die de ongewijzigde proef afdrukt. Stap 1 blijft dus geldig.

**Controle zonder nieuwe betaalde aanroep.** Elke nieuwe regel uit stap 2 is met `grep -cF`
gezocht in het log van de acceptatierun van P7-F1
(`artifacts/verify-f2.9-live-20261111T045113Z.log`, exit 0 op `b5fcfef`):

| Tekst | Treffers |
|---|---|
| `, werkboom schoon` (beide `b5fcfefc…`) | 2 |
| `; corrigeert esef 2895000000.0 — filing 23719` (regel 3714, met `document 2895000001 EUR — waarneming …`) | 1 |
| `KEUZE resultaat_voor_belasting 2025: 2895000001 EUR; document; Proef: documentcorrectie` | 1 |
| `HERIMPORT: zelfde snapshot-ID` | 1 |
| `HERSTEL resultaat_voor_belasting 2025: 2895000000 EUR; ESEF automatisch` | 1 |
| `HISTORIE: eerder snapshot ongewijzigd` | 1 |
| `WEIGERING leidend: geen keuze nodig; niets opgeslagen` | 1 |
| `VERIFICATIE GESLAAGD: ESEF leidend met filing 23719, ` | 1 |

Snapshots in dat log: `5a3aefe2 (nieuw)`, met keuze `5342ba1c (nieuw)`, na de herimport
`5342ba1c (bestaand)` en na het intrekken `5a3aefe2 (bestaand)`. Dat voldoet aan de herziene
stap 2.

Open: de eigenaar draait stap 2 opnieuw ter acceptatie; de bouwer heeft geen nieuwe betaalde
request gedaan. Zelfcontrole: 1 punt hersteld (Correct: de documentregel staat in stap 2 nu
als tekstfragment, want in het log volgt na `filing 23719` nog de bronverwijzing). Geen
testruns: alleen Markdown gewijzigd.

<!-- promptmanager-loop-run-trace run=118 -->
## Runspoor looprun #118

Dit runspoor vat het opgeslagen bewijs van looprun #118 in PromptManager samen. Het detailbewijs staat bij die run in PromptManager, met het runnummer als sleutel, voor zover bewaard en toegankelijk. Het spoor bevat geen controlelogs, prompts of streamuitvoer, bevat geen nieuw AI-oordeel en beoordeelt of wijzigt eerdere tekst in dit verslag niet.

### Run

- Runnummer: 118
- Keten: `Implementation loop`
- Branch: `delivery/run-118-f2-9-bevestiging-contract` (bronbranch `main`)
- Gecontroleerde versie van de geaccepteerde release: inhoud `2dd717bcd559`, spec `5161c6476fd5`

### Release

- Releasecommit: `864e755e6369`
- Mergecommit: `2bdeceb72fee`
- Gedeployde commit: `2bdeceb72fee`
- Back-upverwijzing: `[pad weggelaten] (hostpad van de Docker Engine)`
- Eerdere releases, afwijzingen en terugdraaiingen in deze run: geen

### Controles

- Opdracht `sh scripts/check.sh`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `2dd717bcd559`, spec `5161c6476fd5`
- Opdracht `docker compose run --build --rm test`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `2dd717bcd559`, spec `5161c6476fd5`
- Eerdere controlerondes: 7

### Reviews

- Reviewronde 1: rol `[Loop] Review`, provider `codex`, model aangevraagd `gpt-6.1-sol`, uitgevoerd gpt-6.1-sol, oordeel PASS, score 8, gecontroleerde versie inhoud `bb9a038a4b0a`, spec `71ed8634e977`, bevindingen: 1
  - middel: De genoemde live-proef dekt de voorgeschreven EODHD-correctie, geweigerde keuze met alleen ESEF en documentkeuze van 89356000000 EUR niet: scripts/verify-f2.9-live.sh:291-335 doorloopt een ESEF-correctie en documentkeuze van 2895000001 EUR, waardoor ook een geslaagde uitvoering deze onderdelen van …
- Reviewronde 2: rol `[Loop] Review`, provider `codex`, model aangevraagd `gpt-6.1-sol`, uitgevoerd gpt-6.1-sol, oordeel PASS, score 8, gecontroleerde versie inhoud `ba02b538cbb2`, spec `71ed8634e977`, bevindingen: 1
  - middel: De voorgeschreven EODHD-correctie, geweigerde keuze met alleen ESEF en documentkeuze van 89356000000 EUR blijven ontoetsbaar via de genoemde live-proef, omdat scripts/verify-f2.9-live.sh:292-335 een ESEF-correctie en documentkeuze van 2895000001 EUR doorloopt; het herstelverslag verklaart deze disc…
- Reviewronde 3: rol `[Loop] Review`, provider `codex`, model aangevraagd `gpt-6.1-sol`, uitgevoerd gpt-6.1-sol, oordeel PASS, score 8, gecontroleerde versie inhoud `dd97cc3d7274`, spec `71ed8634e977`, bevindingen: 1
  - middel: De voorgeschreven EODHD-correctie, geweigerde keuze met alleen ESEF en documentkeuze van 89356000000 EUR blijven ontoetsbaar via de genoemde live-proef, omdat scripts/verify-f2.9-live.sh:292-335 een ESEF-correctie en documentkeuze van 2895000001 EUR uitvoert; het herstelverslag verklaart deze tegen…
- Reviewronde 4: rol `[Loop] Review`, provider `codex`, model aangevraagd `gpt-6.1-sol`, uitgevoerd gpt-6.1-sol, oordeel PASS, score 8, gecontroleerde versie inhoud `6f42d37ae21c`, spec `71ed8634e977`, bevindingen: 1
  - middel: De eigenaaracceptatie blijft gedeeltelijk ontoetsbaar: scripts/verify-f2.9-live.sh:292-367 doorloopt een ESEF-correctie met documentwaarde 2895000001 EUR en accepteert een bestaand snapshot na intrekken, waardoor de voorgeschreven EODHD-correctie, documentkeuze van 89356000000 EUR en het nieuwe sna…
- Reviewronde 5: rol `[Loop] Review`, provider `codex`, model aangevraagd `gpt-6.1-sol`, uitgevoerd gpt-6.1-sol, oordeel PASS, score 8, gecontroleerde versie inhoud `5a6ed650ee89`, spec `71ed8634e977`, bevindingen: 1
  - middel: De eigenaaracceptatie blijft gedeeltelijk ontoetsbaar: scripts/verify-f2.9-live.sh:292-399 toetst een ESEF-correctie met documentwaarde 2895000001 EUR, weigering bij leidend en eventueel hergebruik van een snapshot, waardoor de voorgeschreven EODHD-correctie, documentkeuze van 89356000000 EUR, weig…
- Reviewronde 6: rol `[Loop] Review`, provider `codex`, model aangevraagd `gpt-6.1-sol`, uitgevoerd gpt-6.1-sol, oordeel PASS, score 8, gecontroleerde versie inhoud `aba703f93a8a`, spec `71ed8634e977`, bevindingen: 1
  - middel: De eigenaaracceptatie blijft gedeeltelijk ontoetsbaar: scripts/verify-f2.9-live.sh:292-399 toetst een ESEF-correctie met documentwaarde 2895000001 EUR, weigering bij leidend en eventueel hergebruik van een snapshot, waardoor de voorgeschreven EODHD-correctie, documentkeuze van 89356000000 EUR, weig…
- Reviewronde 7: rol `[Loop] Review`, provider `codex`, model aangevraagd `gpt-6.1-sol`, uitgevoerd gpt-6.1-sol, oordeel PASS, score 8, gecontroleerde versie inhoud `bc54470056c3`, spec `71ed8634e977`, bevindingen: 1
  - middel: De voorgeschreven EODHD-correctie en documentkeuze van 89356000000 EUR blijven ontoetsbaar via de genoemde live-proef, omdat scripts/verify-f2.9-live.sh:292-335 een ESEF-correctie en documentkeuze van 2895000001 EUR uitvoert; het herstelverslag verklaart deze tegenstrijdigheid maar lost haar niet o…
- Reviewronde 8: rol `[Loop] Review`, provider `codex`, model aangevraagd `gpt-6.1-sol`, uitgevoerd gpt-6.1-sol, oordeel PASS, score 9, gecontroleerde versie inhoud `2dd717bcd559`, spec `5161c6476fd5`, bevindingen: geen bevindingen

### Acceptatieproeven

- Versie `5e34f7dad941`: AFKEUREN
  - P1-F1: Expected: Exit 0 en VERIFICATIE GESLAAGD. Het log bevat de bronversie, begin en einde gelijk en de werkboom schoon. Het log bevat ook '; corrigeert eodhd 89357000000.00 — levering ', de geweigerde keuze met alleen ESEF en 'gekozen: document 89356000000 EUR'. Na de herimport volgt hetzelfde snapshot…
- Versie `144654601b1b`: AFKEUREN
  - P2-F1: Expected: Exit 0 en 'VERIFICATIE GESLAAGD'. Het log bevat de bronversie (begin en einde gelijk, werkboom schoon). Het log bevat ook de bestaande regels: '; corrigeert eodhd 89357000000.00 — levering ', de geweigerde keuze met alleen ESEF, 'gekozen: document 89356000000 EUR', hetzelfde snapshot-ID n…
- Versie `47f4f3264b31`: AFKEUREN
  - P3-F1: Expected: Exit 0 en VERIFICATIE GESLAAGD. Het log bevat de bronversie aan begin en einde, gelijk en met schone werkboom. Het log bevat ook '; corrigeert eodhd 89357000000.00 — levering ', de geweigerde keuze met alleen ESEF, 'gekozen: document 89356000000 EUR', hetzelfde snapshot-ID na de herimport…
- Versie `02df49dd8c6b`: AFKEUREN
  - P4-F1: Expected: Exit 0 en VERIFICATIE GESLAAGD. Het log bevat de bronversie (begin en einde gelijk, werkboom schoon). Het log bevat ook '; corrigeert eodhd 89357000000.00 — levering ', de geweigerde keuze met alleen ESEF en 'gekozen: document 89356000000 EUR'. Na de herimport volgt hetzelfde snapshot-ID,…
- Versie `480d8a918d3c`: AFKEUREN
  - P5-F1: Expected: Exit 0 en 'VERIFICATIE GESLAAGD'. Het log bevat de bronversie: begin en einde gelijk, werkboom schoon. Het log bevat ook '; corrigeert eodhd 89357000000.00 — levering ', de geweigerde keuze met alleen ESEF, 'gekozen: document 89356000000 EUR', hetzelfde snapshot-ID na de herimport en een …
- Versie `b52bcf987ba9`: AFKEUREN
  - P6-F1: Expected: Exit 0 en 'VERIFICATIE GESLAAGD'. Het log bevat de bronversie (begin en einde gelijk, werkboom schoon) en de regels '; corrigeert eodhd 89357000000.00 — levering ', de geweigerde keuze met alleen ESEF en 'gekozen: document 89356000000 EUR'. Na de herimport volgt hetzelfde snapshot-ID. Na …
- Versie `b5fcfefc243c`: AFKEUREN
  - P7-F1: Expected: Exit 0 en 'VERIFICATIE GESLAAGD'. Het log moet bevatten: de bronversie (begin en einde gelijk, werkboom schoon), '; corrigeert eodhd 89357000000.00 — levering ', de geweigerde keuze met alleen ESEF, 'gekozen: document 89356000000 EUR', hetzelfde snapshot-ID na de herimport en een nieuw sn…
- Versie `864e755e6369`: AKKOORD

### Eigenaarsbesluiten

- 2026-11-11 11:34:17: release geaccepteerd, archiveren gekozen

Onveilig detail, zoals een geheime waarde of een absoluut lokaal pad, is weggelaten.
