# Verslag F2.1 Twee echte aandelen

## Bouw

Startcommit: `7ab483b`. Codecommit: `64613c5`.

### Wat er is gebouwd

Eén herstel: de open reviewbevinding uit run 122, een vindplaatslink die te vroeg scrolt.

- Oorzaak: `SecurityDocuments` scrolde naar de lezer zodra de documentenlijst geladen was,
  terwijl de lezer nog "Pagina laden…" toonde. Kwam de tekst daarna binnen, dan hield de
  scrollverankering van de browser het onderdeel ónder de lezer op zijn plek, waardoor de
  lezerkop omhoog uit beeld schoof. Daarnaast hield de lezer geen ruimte voor de vaste
  sectienavigatie.
- `frontend/src/components/document-reader.tsx`: nieuwe prop `reveal`. De lezer scrolt
  zichzelf eenmalig in beeld zodra de eerste passage geladen of mislukt is, direct
  (`behavior: "instant"`), zodat de vloeiende scroll van de pagina niet door een latere
  verschuiving wordt afgebroken.
- `frontend/src/components/security-documents.tsx`: de scroll-effect en de `scrolled`-ref
  zijn weg; de lijst geeft `reveal` door als de lezer op een gevraagde positie opent (link
  in de URL of een treffer). Dat is de ene plek voor alle vier de bronnen van zo'n link:
  Bevestiging, snapshotdetail, treffers in documenten en bronverwijzingen in notities.
- `frontend/src/app/globals.css`: `.document-reader` krijgt dezelfde `scroll-margin-top`
  als de dossieronderdelen (`--section-nav-h` plus `--s3`).
- Foutafhandeling ongewijzigd: mislukt de eerste passage, dan scrolt de lezer naar de
  bestaande foutmelding met **Opnieuw proberen**.
- Geen nieuwe dependency; backend, migraties en API-typen ongewijzigd.

### Browserproef (Meetbare acceptatie 2)

`artifacts/f2-1-vindplaats.mjs`, in de e2e-image (Chromium, 375 × 812 px) tegen de eigen
stack van de worktree (`docker compose build`, `migrate`, `aimm seed`, `up --wait`):
`docker compose run --rm -T e2e node --input-type=module - < artifacts/f2-1-vindplaats.mjs`.
De proef voegt bij het geseede aandeel een synthetische PDF van vier pagina's toe, laat die
uitlezen, maakt een notitie met een bronverwijzing naar pagina 3 en vertraagt elke passage
met 1,5 s. Gemeten na het laden: bovenkant lezerkop ≥ onderkant sectienavigatie en binnen het
venster, paginabediening geheel binnen het venster, invoerveld op 3.

Vóór het herstel (`7ab483b`), exit 1, log `artifacts/f2-1-vindplaats-voor.log`:

```
GOED bronverwijzing in notitie (nieuw tabblad): {"navBottom":165,"headTop":635.0,"controlsBottom":777.0,"scrollY":2186,"value":"3"}
FOUT treffer in documenten: {"navBottom":165,"headTop":-1047.5,"controlsBottom":-905.5,"scrollY":4686,"value":"3"}
FOUT geopende link ?document=…&positie=3: {"navBottom":165,"headTop":-489.0,"controlsBottom":-347.0,"scrollY":3310,"value":"3"}
PROEF MISLUKT
```

De notitielink slaagde daar alleen doordat de pagina onderaan tegen het einde liep.

Na het herstel (`64613c5`, `web` opnieuw gebouwd), exit 0, log `artifacts/f2-1-vindplaats-na.log`:

```
GOED bronverwijzing in notitie (nieuw tabblad): {"navBottom":165,"headTop":194.4,"controlsTop":221.9,"controlsBottom":336.4,"height":812,"value":"3"}
GOED treffer in documenten: {"navBottom":165,"headTop":194.4,"controlsTop":221.9,"controlsBottom":336.4,"height":812,"value":"3"}
GOED geopende link ?document=…&positie=3: {"navBottom":165,"headTop":194.4,"controlsTop":221.9,"controlsBottom":336.4,"height":812,"value":"3"}
PROEF GESLAAGD
```

Geen horizontale overloop (`scrollWidth` 375 in alle metingen). Na de proef is de stack van
de worktree gestopt met `docker compose down --volumes`, zodat de proefdata niet in de
acceptatieomgeving achterblijft.

### Bewijs

| Commando | HEAD | Exit | Uitkomst |
|---|---|---|---|
| `pnpm exec tsc --noEmit`, `pnpm exec eslint .` (frontend) | werkboom | 0 | geen meldingen |
| Browserproef, zie hierboven | `7ab483b` | 1 | faalt zoals verwacht (kop op −1047 en −489 px) |
| Browserproef, zie hierboven | `64613c5` | 0 | `PROEF GESLAAGD` |
| `sh scripts/verify-select.sh main` | `64613c5` | 0 | `check.sh`, `verify-f2.1.sh` |
| `sh scripts/verify-f2.1.sh` | `64613c5` | 0 | `F2.1 VERIFICATIE GESLAAGD`; log `artifacts/verify-f2.1-20261112T222647Z.log` |

`check.sh` en de integratiesuite draaien als `check_commands` van de server.

### Acceptatietest eigenaar

Niet door de bouwer uitgevoerd: de stappen 1–11, met de twee effect-ID's van Ahold Delhaize
en Micron, horen bij de acceptatiefase van de lus en worden daar vastgelegd.

### Open punten

- De proef meet in Chromium; Safari kent geen scrollverankering, maar de lezer scrolt daar
  eveneens pas na het laden.

Zelfcontrole: geen punten (Compleet: `grep` op `scrolled` en `scrollIntoView` vindt in
`security-documents.tsx` niets meer).

<!-- promptmanager-loop-run-trace run=131 -->
## Runspoor looprun #131

Dit runspoor vat het opgeslagen bewijs van looprun #131 in PromptManager samen. Het detailbewijs staat bij die run in PromptManager, met het runnummer als sleutel, voor zover bewaard en toegankelijk. Het spoor bevat geen controlelogs, prompts of streamuitvoer, bevat geen nieuw AI-oordeel en beoordeelt of wijzigt eerdere tekst in dit verslag niet.

### Run

- Runnummer: 131
- Keten: `Implementation loop`
- Branch: `delivery/run-131-f2-1-twee-aandelen` (bronbranch `main`)
- Gecontroleerde versie van de geaccepteerde release: inhoud `31508a073b7a`, spec `7b3b69c88196`

### Release

- Releasecommit: `85ab0d1361ed`
- Mergecommit: `bbf16b761904`
- Gedeployde commit: `bbf16b761904`
- Back-upverwijzing: `[pad weggelaten] (hostpad van de Docker Engine)`
- Eerdere releases, afwijzingen en terugdraaiingen in deze run: geen

### Controles

- Opdracht `sh scripts/check.sh`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `31508a073b7a`, spec `7b3b69c88196`
- Opdracht `docker compose run --build --rm test`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `31508a073b7a`, spec `7b3b69c88196`
- Eerdere controlerondes: 0

### Reviews

- Reviewronde 1: rol `[Loop] Review`, provider `codex`, model aangevraagd `gpt-6.1-sol`, uitgevoerd gpt-6.1-sol, oordeel PASS, score 8, gecontroleerde versie inhoud `31508a073b7a`, spec `7b3b69c88196`, bevindingen: 1
  - middel: De echte EODHD-zoekcontrole voor Ahold en Micron vereist een betaalde sleutel, maar heeft geen genoemd live verify-script voor uitvoering in een eigen wegwerpproject; de standaardacceptatieomgeving krijgt geen leverancierssleutel en verify-f2.1.sh gebruikt nagemaakte zoekresultaten, waardoor stappe…

### Acceptatieproeven

- Versie `85ab0d1361ed`: AKKOORD

### Eigenaarsbesluiten

- 2026-11-12 23:50:07: release geaccepteerd, archiveren gekozen

Onveilig detail, zoals een geheime waarde of een absoluut lokaal pad, is weggelaten.
