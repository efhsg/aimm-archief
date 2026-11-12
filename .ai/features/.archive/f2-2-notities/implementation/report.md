# Verslag F2.2 Notities

## Vervolgbouw loop 124 — nieuwe notitie begint leeg

Startcommit: `56ce5ca`. Commit: `aea783e`.

Erwin besloot na loop 123 dat een nieuwe notitie leeg begint (spec, besluit 6 en Resultaat §3).

- `frontend/src/components/note-editor.tsx`: `NEW_NOTE` is één lege alinea; de vier
  startkoppen en `START_HEADINGS` zijn vervallen.
- `README.md`: de alinea over de start van een notitie beschrijft de lege start.
- Backend, API en browsertests hingen niet af van de startkoppen; de testfixture in
  `backend/tests/test_note_content.py` gebruikt "Voorlopig antwoord" alleen als koptekst.

| Commando | HEAD | Exit | Uitkomst |
|---|---|---|---|
| `pnpm exec tsc --noEmit`, `pnpm exec eslint .` (frontend) | werkboom | 0 | geen meldingen |
| `sh scripts/verify-select.sh main` | `aea783e` | 0 | alleen `sh scripts/check.sh`, die de server draait |

Geen verify-script geselecteerd; `check.sh` en de integratiesuite draaien als
`check_commands` van de server. De lege start is niet in een browser getoond; dat dekt
stap 2 van de Acceptatietest eigenaar.

Zelfcontrole: geen punten (Compleet: `grep` op `START_HEADINGS` en "startkoppen" geeft
geen treffers meer in code, README en ARCHITECTURE.md).

## Herstelronde R3-F1 — onopgeslagen tekst bij vergrendeling vanuit elk dossieronderdeel

Startcommit van de ronde: `9872cc2`. Commits: `2cb385f0`, `2ffeca7`.

### Oorzaak

Elk dossieronderdeel meldt een 401 aan `SecurityDossier`, dat daarna de hele pagina door het
ontgrendelformulier vervangt. Daardoor werd ook `SecurityNotes` ontkoppeld en ging de tekst in
de editor verloren. De vorige reparatie ving alleen 401's uit Notities zelf op. Een 401 uit de
automatische Documenten-poll liep nog via de globale vergrendeling.

### Reparatie

- `frontend/src/components/security-dossier.tsx`: een 401 uit een onderdeel van het geladen
  dossier zet `locked`. Het dossier toont dan kop, ontgrendelformulier en Notities. Notities
  houdt een vaste key en blijft dus dezelfde instantie. De overige onderdelen worden ontkoppeld
  (hun polls stoppen) en laden opnieuw na ontgrendelen. Een 401 bij het laden van het effect
  zelf gebruikt het bestaande ontgrendelscherm.
- `frontend/src/components/security-notes.tsx`: de lokale vergrendeling met een eigen
  ontgrendelformulier is vervallen; elke 401 gaat naar het dossier. Met `locked` laadt Notities
  geen lijst of documenten, is Opslaan uitgeschakeld en toont het bij onopgeslagen tekst een
  melding. Na ontgrendelen laden lijst en documenten opnieuw. Tekst, titel en
  "Niet opgeslagen" blijven staan, net als de bescherming bij verlaten van de pagina.
- Toegang blijft dicht: alle onderdelen behalve Notities verdwijnen uit beeld, de API weigert
  elk verzoek zonder sessie en opslaan kan pas na ontgrendelen.

### Bewijs

Nieuwe browsercontrole `frontend/tests/notes-lock.ts`, met een nagebootste API, als stap in de
smoketest. Deze controle is toegevoegd omdat dit dataverliespad twee keer terugkwam.

1. Een nieuwe notitie met titel en tekst. Daarna verloopt de sessie terwijl een extractie
   `bezig` is. De Documenten-poll krijgt een 401. Het ontgrendelformulier verschijnt,
   Documenten verdwijnt, en tekst, titel en "Niet opgeslagen" blijven staan. Opslaan is
   uitgeschakeld. Na ontgrendelen blijft dat zo en is Documenten terug.
2. Extra tekst, de sessie verloopt en Opslaan krijgt een 401. Dezelfde controles volgen.
   Na ontgrendelen slaat Opslaan de tekst op.

| Commando | HEAD | Exit | Uitkomst |
|---|---|---|---|
| `pnpm exec tsc --noEmit`, `pnpm exec eslint .` (frontend) | werkboom | 0 | geen meldingen |
| `sh scripts/verify-select.sh 9872cc2` | `2cb385f0` | 0 | `verify-f2.1.sh`, `verify-browser.sh` (plus `check.sh` en de testsuite, die de server draait) |
| `sh scripts/verify-f2.1.sh` | `2cb385f0` | 0 | `F2.1 VERIFICATIE GESLAAGD`; `artifacts/verify-f2.1-20261112T044341Z.log` |
| `sh scripts/verify-browser.sh` | `2cb385f0` | 1 | fout in de nieuwe test zelf: de tweede klik zette de cursor elders, dus de woorden stonden niet aaneen; het poll-pad was al geslaagd. Hersteld in `2ffeca7`. |
| `sh scripts/verify-browser.sh` | `2ffeca7` | 0 | `✓ 1 tests/smoke.spec.ts:7:5 … (24.1s)`, `1 passed`, `BROWSER VERIFICATIE GESLAAGD`; `artifacts/verify-browser-20261112T044509Z.log` |
| Tegenproef: `sh scripts/verify-browser.sh` met de componenten van `9872cc2` in een tijdelijke commit, daarna teruggezet naar `2ffeca7` | tijdelijk | 1 | faalt op `notes-lock.ts:74` (`kept` direct na de poll-401): `element(s) not found` voor Onderzoeksvraag. De editor is dus weg, wat R3-F1 reproduceert. `artifacts/verify-browser-20261112T044633Z.log` |

`sh scripts/check.sh` en de integratiesuite draaien als `check_commands` van de server en zijn
hier niet door de bouwer gedraaid.

### Zelfcontrole

Zelfcontrole: 1 punt hersteld (Correct: de nieuwe test hing af van de cursorpositie). Verder is
gecontroleerd dat de status `locked` van Notities en het eigen ontgrendelformulier nergens meer
voorkomen (Compleet). In de code doorgelopen, niet apart getest: een eerste lading van het effect met 401, een herhaalde
401 tijdens vergrendeling, en een 401 zonder geopende notitie. In dat laatste geval staat alleen
de notitielijst onder het formulier.

### Beperkingen

- Tijdens vergrendeling blijft de notitielijst van Notities zichtbaar onder het
  ontgrendelformulier, ook zonder geopende notitie. Die gegevens waren al geladen; nieuwe
  gegevens komen pas na ontgrendelen.
- De browsercontrole bootst de API na. Een echte verlopen sessie is niet getoond; het
  401-antwoord en het ontgrendelpad zijn dezelfde als in de app.

<!-- promptmanager-loop-run-trace run=124 -->
## Runspoor looprun #124

Dit runspoor vat het opgeslagen bewijs van looprun #124 in PromptManager samen. Het detailbewijs staat bij die run in PromptManager, met het runnummer als sleutel, voor zover bewaard en toegankelijk. Het spoor bevat geen controlelogs, prompts of streamuitvoer, bevat geen nieuw AI-oordeel en beoordeelt of wijzigt eerdere tekst in dit verslag niet.

### Run

- Runnummer: 124
- Keten: `Implementation loop`
- Branch: `delivery/run-124-f2-2-notities` (bronbranch `main`)
- Gecontroleerde versie van de geaccepteerde release: inhoud `8fb696edf63e`, spec `28f1da9fd55d`

### Release

- Releasecommit: `33bfa42b389c`
- Mergecommit: `1fdfb1a9dd0d`
- Gedeployde commit: `1fdfb1a9dd0d`
- Back-upverwijzing: `[pad weggelaten] (hostpad van de Docker Engine)`
- Eerdere releases, afwijzingen en terugdraaiingen in deze run: geen

### Controles

- Opdracht `sh scripts/check.sh`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `8fb696edf63e`, spec `28f1da9fd55d`
- Opdracht `docker compose run --build --rm test`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `8fb696edf63e`, spec `28f1da9fd55d`
- Eerdere controlerondes: 0

### Reviews

- Reviewronde 1: rol `[Loop] Review`, provider `codex`, model aangevraagd `gpt-6.1-sol`, uitgevoerd gpt-6.1-sol, oordeel PASS, score 9, gecontroleerde versie inhoud `8fb696edf63e`, spec `28f1da9fd55d`, bevindingen: geen bevindingen

### Acceptatieproeven

- Versie `33bfa42b389c`: AKKOORD

### Eigenaarsbesluiten

- 2026-11-12 13:56:39: release geaccepteerd, archiveren gekozen

Onveilig detail, zoals een geheime waarde of een absoluut lokaal pad, is weggelaten.
