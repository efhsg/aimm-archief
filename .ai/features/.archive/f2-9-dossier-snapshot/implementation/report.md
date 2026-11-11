# F2.9 dossier: snapshot — Uitvoering (run 121)

**Spec:** [spec.md](../spec.md), SHA-256 `85824b35…0c838`, broncommit `2ad6e51`.
**Branch:** `delivery/run-121-f2-9-dossier-snapshot`. Dit verslag beschrijft alleen de bouwstap.

## Resultaat

- **HTTP** (`application/http.py`, `_snapshot_router`): `POST`, `GET` en `GET /{snapshot_id}`
  onder `/api/v1/securities/{security_id}/snapshots`, met dezelfde toegang als de andere
  routes (`/snapshots` staat bij de schrijvende routes met JSON-body, dus `403`/`415`). De
  routes roepen `make_snapshot`, `snapshots` en `snapshot` aan en vertalen alleen:
  `SnapshotMade.created` wordt `201` of `200`; `InvalidSnapshotError` bij maken wordt `422`
  en bij lezen `404`; onbekend effect `404`; de lijst wordt omgedraaid (nieuwste eerst).
  Modellen: `SnapshotRequest`, `SnapshotSummaryResponse` (met `deviations`),
  `SnapshotValueResponse` en `SnapshotResponse` (waarden, `source_rule` of `null`,
  `completeness`). Geen contract-, use-case- of schemawijziging; geen migratie.
- **Frontend**: nieuw onderdeel `security-snapshots.tsx` na Bevestiging in het dossier.
  Datumveld (standaard vandaag in UTC, zoals de API rekent) met de uitleg, **Snapshot
  maken** met "nieuw" of "bestond al", uitkomst en aantal afwijkingen; weigering als melding
  bij het formulier. Lijst nieuwste eerst; een klik op de peildatum opent het detail. Detail:
  waarden met herkomst en dragende bronwaarden met vindplaats als tekst, **ESEF automatisch**
  bij bronregel `esef-leidend-1` en een bevestigde opname met ESEF vooraan,
  documentonderbouwing apart; bronregel met controles (uitkomst, verschil, tolerantie,
  reden); volledigheidscontrole per status, alleen afwijkingen open. Geen bewerk- of
  verwijderknop. API-client: `makeSnapshot`, `listSnapshots`, `getSnapshot` met
  antwoordcontrole; typen gegenereerd uit OpenAPI.
- **Weergave van waarden**: cijfergroepering op de tekst (`groupDigits`); in het
  snapshotscherm vallen alleen nullen aan het eind van de fractie weg (`89356000000.0` wordt
  `89.356.000.000`), zoals stap 2.5 verwacht. Geen omzetting naar een JavaScript-getal.
- **Live-proef** `scripts/verify-f2.9-live.sh`: na de bestaande stappen een nieuwe stap via
  de API: `POST` geeft `200` met het ID van het laatste CLI-snapshot; `GET` gelijk aan de
  CLI-lijst, nieuwste eerst (regel voor regel, zonder vast aantal); detail van het laatste
  en van het correctiesnapshot met kop, uitkomst en bronregel letterlijk gelijk aan
  `aimm snapshot toon`, plus de verwachte waarden; toekomstige peildatum `422` met lijst
  ongewijzigd; onbekend ID `404`. Geen extra leveranciersrequest.
- **Documentatie**: README (Snapshots in het dossier, tabel verify-scripts), ARCHITECTURE.md
  (snapshotroutes bij Evidence).

## Tests

`tests/test_snapshot_http_integration.py` (PostgreSQL, 3 tests, nepregister en
nepleverancier): maken `201`, opnieuw `200` met hetzelfde ID, toekomst `422` zonder
snapshot, lijst nieuwste eerst, detail met waarden, herkomst, bronregel, controles en
volledigheid; een automatische ESEF-waarde zonder documentbron; een gekozen documentwaarde
`9007199254740993.25` met alle cijfers, ook als bronwaarde; lezen via effect B van dezelfde
onderneming geeft hetzelfde detail, via effect C van een andere onderneming en met een
onbekend ID of effect `404`; alles met geblokkeerd netwerk (nul aanroepen). Een oud
snapshot zonder bronregel blijft leesbaar. Toegang: `401` op elke route, `403` zonder of
met verkeerde Origin, `415` zonder JSON, telkens zonder snapshot; GET met sessiecookie en
Bearer zonder Origin slagen.

## Bewijs

| Controle | Commando | Exit | Relevante uitvoer |
|---|---|---|---|
| Laag 1 | `sh scripts/check.sh` op de werkboom van `66aeb0d` | 0 | `263 passed, 107 deselected`; `Contracts: 7 kept, 0 broken`; `API-typen actueel`; `LAAG 1 GESLAAGD` |
| Frontend na `36f8041` | `pnpm exec tsc --noEmit`, `pnpm exec eslint .` | 0 | geen meldingen |
| Gerichte integratie | `docker compose run --build --rm test pytest -m integration tests/test_snapshot_http_integration.py tests/test_keuze_snapshot_integration.py tests/test_bevestiging_http_integration.py tests/test_esef_leidend_integration.py -q` | 0 | `19 passed` |
| Selectie | `sh scripts/verify-select.sh` | 0 | `check.sh`, `test`, `verify-1b.sh`, `verify-f2.1.sh` |
| `verify-1b.sh` | op `36f8041` | 0 | `ALLE CONTROLES GESLAAGD`, werkboom schoon begin en einde |
| `verify-f2.1.sh` | op `36f8041` | 0 | `F2.1 VERIFICATIE GESLAAGD` |

De eerste ronde van beide verify-scripts faalde met "werkboom is tijdens de proef
gewijzigd": ik wijzigde het snapshotscherm tijdens de run. Na de commit `36f8041` slaagden
ze. `check.sh` en de volledige integratiesuite draait de lus zelf na de bouwstap.

## Browsercontrole (stap 2 van de Acceptatietest eigenaar)

In het Compose-project van de werkboom (`.promptmanager/acceptance-start.sh`,
`ACCEPTANCE_URL=http://pm36-wt165-fc06e7.localhost:8509`), op `36f8041`, met een eenmalige
Playwright-proef in Chromium (`artifacts/browser-f2.9-snapshot/`, niet gecommit). De
inrichting (stap 2.1) liep via API en CLI: effect Ahold Delhaize met esef-identifier
`724500C9GNBV20UYRX36`, `aimm import esef … --filing 23719` (`gepubliceerd, 39
waarnemingen`), boekjaren 2025 en 2024, jaarverslag vanaf URL (`gereed`, 111 pagina's).
Het effect ontstond via `POST /securities` met de identifier, niet via de zoekflow van de
rapportage-identiteit. Uitkomst per handeling:

| Stap | Uitkomst |
|---|---|
| 2.2 | Waarneming 2895000001 EUR p. 3 vastgelegd; `conflict`; documentwaarde gekozen: `gekozen: document 2.895.000.001 EUR — Proef` |
| 2.3 | Uitleg bij het datumveld zichtbaar; `Snapshot nieuw: peildatum 2026-11-11, onvolledig, 152 afwijkingen.` |
| 2.4 | `Snapshot bestond al: …, 152 afwijkingen.`; lijst één regel |
| 2.5 | `netto_omzet` 2024 `89.356.000.000 EUR — herkomst bevestigd · ESEF automatisch · geen documentonderbouwing`, bron `ESEF 89.356.000.000 EUR`; `resultaat_voor_belasting` 2025 `2.895.000.001 EUR — herkomst keuze … : Proef`; bronregel `esef-leidend-1`, controles 2024 en 2025 `geslaagd · verschil 0 · tolerantie 1.500.000`; volledigheid `ontbrekend (152)` open, `beschikbaar (38)` dicht |
| 2.6 | Melding `Peildatum 2999-12-31 ligt in de toekomst`; lijst één regel |
| 2.7 | `financial-statements-and-sustainability-notes.pdf is ingetrokken: een waarneming verwijst ernaar. Het blijft in het dossier en te lezen.`; `Ingetrokken op 11 nov 2026, 15:34`; geen knop Verwijderen; leesweergave opent |
| 2.8 | Detailtekst gelijk aan 2.5; vindplaats als tekst `financial-statements-and-sustainability-notes.pdf p. 3`, zonder link |

In dezelfde omgeving draaide ik de nieuwe API-hulpcommando's van de live-proef (`lijst`,
`detail`, `post`, `get`) tegen `aimm snapshot toon`: lijstregel en kopregels letterlijk
gelijk, `POST` `200` met hetzelfde ID, toekomst `422`, onbekend ID `404`. Daarna is de
data van het project opgeruimd (`docker compose --profile tools down --volumes`) en de
e2e-image verwijderd.

## Open punten

- Stap 1 van de Acceptatietest eigenaar (`verify-f2.9-live.sh`) is niet gedraaid: die doet
  een betaalde EODHD-request, en `testing.md` laat een live-proef alleen op verzoek draaien.
  De nieuwe stap is dus nog niet live beproefd; alleen de hulpcommando's zijn lokaal getoetst.
- Het weglaten van nullen aan het eind van de fractie geldt alleen in het snapshotscherm;
  Bevestiging toont `89.356.000.000,0` voor dezelfde ESEF-waarde.
- Zelfcontrole: 1 punt hersteld (Correct: weergave `89.356.000.000,0` week af van stap 2.5).

## Herstelronde: R1-F1

Start van de ronde: `753f348`. Geen code- of scriptwijziging; alleen dit verslag.

- **R1-F1** (inrichting van stap 2.1 buiten de seed): niet door de bouwer te herstellen.
  De oorzaak zit in de tekst van `spec.md`, niet in `.promptmanager/acceptance-start.sh`.
  Stap 2.1 schrijft voor dat de eigenaar het dossier inricht zoals stap 2.1 tot en met 2.4
  van [bevestiging in het dossier](../../f2-9-dossier-bevestiging/spec.md#acceptatietest-eigenaar):
  het aandeel in de browser, `aimm import esef … --filing 23719` uit het openbare register,
  twee boekjaren via `aimm kalender` en het jaarverslag vanaf de URL. Die inrichting hoort bij
  de test; een seed die het aandeel al maakt, laat stap 2.1 op een bestaand aandeel stuiten.
  Een fictieve seed kan de vereiste waarden niet leveren: `89.356.000.000 EUR`, filing 23719
  en het jaarverslag zijn echte brondata. Een echte filing of het jaarverslag hoort niet in
  Git (zie [ESEF-import, R7-F2](../../esef-import/implementation/report.md#eigenaarsakkoord-r7-f1-r7-f2)).
  Alleen Erwin kan `spec.md` wijzigen.
- **Uitvoerbaarheid.** De inrichting gebruikt geen sleutel en geen betaalde request. De
  acceptatie van bevestiging in het dossier liep met dezelfde inrichting in de eigen omgeving.
  Deze run voerde stap 2.1 tot en met 2.8 al uit in het Compose-project van de werkboom (zie
  Browsercontrole); sinds `36f8041` is geen code gewijzigd. Beide bronnen zijn op 11 november
  2026 bereikbaar: `curl -I` op `https://filings.xbrl.org/api/filings/23719` en op de URL van
  het jaarverslag gaf `200`.
- **Besluit van Erwin nodig**, een van beide:
  1. stap 2.1 houden zoals de spec hem beschrijft, met de inrichting uit gratis openbare
     bronnen in de acceptatieomgeving, zoals bij bevestiging in het dossier;
  2. de spec laten wijzigen, bijvoorbeeld de inrichting via een live verify-script of
     stap 2 op fictieve data met andere verwachte waarden.

Zelfcontrole herstel: geen.

## Herstelronde: R2-F1

Start van de ronde: `31d28aa`. Eigenaarsbesluit: optie 2, de inrichting van stap 2.1 via
een live verify-script; echte brondata en verwachte waarden blijven.

- **`scripts/verify-f2.9-acceptance-live.sh`** (nieuw). Richt in de acceptatieomgeving van
  de werkboom (het Compose-project uit `.env`) het dossier in met gratis openbare bronnen:
  effect Ahold Delhaize via `POST /securities`, LEI via zoeken (GLEIF) en bevestigen van de
  rapportage-identiteit, `aimm import esef … --filing 23719`, boekjaren 2025 en 2024 via
  `aimm kalender vastleggen`, en het jaarverslag vanaf de URL (SHA-256 en 111 pagina's
  gecontroleerd). Het weigert in de hoofdmap, voor `aimm-dev`, `aimm-verify-*` en het
  project van de hoofdmap, zonder draaiende api en als het effect al bestaat. Het controleert
  aan het eind dat er nog geen snapshot is en drukt `DOSSIER=<url>` af. Geen sleutel, geen
  EODHD-request. Als `verify-*-live.sh` selecteert `verify-select.sh` het nooit.
- **`spec.md`** stap 2.1: alleen de inrichting verwijst nu naar dit script; stap 2.2 tot en
  met 2.8 en alle verwachte waarden zijn ongewijzigd.
- **README**: regel in de tabel met scripts.

### Bewijs

| Controle | Commando | Exit | Relevante uitvoer |
|---|---|---|---|
| Koppeling | `sh scripts/verify-select.sh --check` | 0 | `Koppeling volledig: 7 verify-scripts` |
| Schone omgeving | `docker compose --profile tools down --volumes`, daarna `sh .promptmanager/acceptance-start.sh pm36-wt165-fc06e7` | 0 | volume `db-data` verwijderd; `ACCEPTANCE_URL=http://pm36-wt165-fc06e7.localhost:8509` |
| Inrichting | `sh scripts/verify-f2.9-acceptance-live.sh` op `a002470` | 0 | zie hieronder |
| Weigering | hetzelfde script nogmaals op de ingerichte omgeving | 1 | `BESTAAND 1`; `AFWIJKING in stap 2: verwacht in uitvoer: BESTAAND 0` |
| Browser | Playwright-proef `artifacts/browser-f2.9-snapshot/snapshot-check.spec.ts` in de e2e-container van het project | 0 | `1 passed (8.8s)` |

Beslissende regels uit `artifacts/verify-f2.9-acceptance-live-20261111T155249Z.log`:

```
Doelproject pm36-wt165-fc06e7; project van de hoofdmap: aimm-dev
BESTAAND 0
AANMAKEN 201
ZOEKEN 200
KANDIDAAT 724500C9GNBV20UYRX36 gevonden Koninklijke Ahold Delhaize N.V. ACTIVE/ISSUED
BEVESTIGEN 200
IDENTIFIER XAMS AD esef 724500C9GNBV20UYRX36
Import esef filing 23719 (boekjaar tot 2025-12-28): gepubliceerd, 39 waarnemingen, 1 request(s), …
Vastgelegd: boekjaar 2025: 2024-12-30 t/m 2025-12-28 (364 dagen), bron: ESEF filing 23719
Vastgelegd: boekjaar 2024: 2024-01-01 t/m 2024-12-29 (364 dagen), bron: ESEF filing 23719
STATUS 201
SHA256 b4f2e280c883925ef8f6650f40832d53bb51363a495fcc40198ffe5d90fdae91
EXTRACTIE gereed 111
SNAPSHOTS 200 0
DOCUMENTEN 200 1
Bronversie a002470392293227b43c353fe29c1c371a49e26a, werkboom schoon
INRICHTING GESLAAGD: effect 152aec6a-f9a8-4854-8290-8cf0913128e3 in pm36-wt165-fc06e7; …
DOSSIER=http://pm36-wt165-fc06e7.localhost:8509/aandelen/152aec6a-f9a8-4854-8290-8cf0913128e3
```

### Browserstappen 2.2 tot en met 2.8 na deze inrichting

| Stap | Uitkomst |
|---|---|
| 2.2 | `conflict — esef 2895000000.0, document 2895000001`; `gekozen: document 2.895.000.001 EUR — Proef` |
| 2.3 | Uitleg bij het datumveld zichtbaar; `Snapshot nieuw: peildatum 2026-11-11, onvolledig, 152 afwijkingen.` |
| 2.4 | `Snapshot bestond al: peildatum 2026-11-11, onvolledig, 152 afwijkingen.`; lijst één regel |
| 2.5 | `netto_omzet` 2024 `89.356.000.000 EUR — herkomst bevestigd · ESEF automatisch · geen documentonderbouwing`, bron `ESEF 89.356.000.000 EUR`; `resultaat_voor_belasting` 2025 `2.895.000.001 EUR — herkomst keuze · …: Proef`; bronregel `esef-leidend-1`, controles 2024 en 2025 `geslaagd · verschil 0 · tolerantie 1.500.000`; `ontbrekend (152)` open, `beschikbaar (38)` dicht |
| 2.6 | `Peildatum 2999-12-31 ligt in de toekomst`; lijst één regel |
| 2.7 | `financial-statements-and-sustainability-notes.pdf is ingetrokken: een waarneming verwijst ernaar. Het blijft in het dossier en te lezen.`; `Ingetrokken op 11 nov 2026, 15:54`; geen knop Verwijderen; leesweergave opent |
| 2.8 | Detailtekst gelijk aan 2.5 (25090 tekens); vindplaats als tekst `financial-statements-and-sustainability-notes.pdf p. 3`, zonder link |

De Playwright-proef draaide met `docker compose --profile tools run --rm -T -e
E2E_SECURITY_ID=… e2e sh -c 'cat > tests/snapshot-check.spec.ts && pnpm exec playwright
test …'`, met de spec via stdin, zodat de werkboom schoon blijft. Daarna zijn de e2e-image
en de data van het project opgeruimd (`docker compose --profile tools down --volumes`).

### Open punten

- De weigering in de hoofdmap en voor `aimm-dev` is niet uitgevoerd: een run in de hoofdmap
  valt buiten deze werkboom. De controle staat in stap 1 van het script.
- Het script hangt af van drie externe bronnen (GLEIF, filings.xbrl.org en de PDF van
  Ahold Delhaize). Wijzigt de PDF, dan faalt de proef op de SHA-256.
- Stap 1 van de Acceptatietest eigenaar (`verify-f2.9-live.sh`) blijft open: betaalde
  EODHD-request.

Zelfcontrole herstel: 1 punt hersteld (Correct: kopcommentaar beloofde `DOSSIER=` als
laatste regel, maar verify-lib drukt daarna nog het logpad af).

<!-- promptmanager-loop-run-trace run=121 -->
## Runspoor looprun #121

Dit runspoor vat het opgeslagen bewijs van looprun #121 in PromptManager samen. Het detailbewijs staat bij die run in PromptManager, met het runnummer als sleutel, voor zover bewaard en toegankelijk. Het spoor bevat geen controlelogs, prompts of streamuitvoer, bevat geen nieuw AI-oordeel en beoordeelt of wijzigt eerdere tekst in dit verslag niet.

### Run

- Runnummer: 121
- Keten: `Implementation loop`
- Branch: `delivery/run-121-f2-9-dossier-snapshot` (bronbranch `main`)
- Gecontroleerde versie van de geaccepteerde release: inhoud `d7bc2314b9d8`, spec `65ef5a6947c3`

### Release

- Releasecommit: `1cdafb808059`
- Mergecommit: `37849ac8e772`
- Gedeployde commit: `37849ac8e772`
- Back-upverwijzing: `[pad weggelaten] (hostpad van de Docker Engine)`
- Eerdere releases, afwijzingen en terugdraaiingen in deze run: geen

### Controles

- Opdracht `sh scripts/check.sh`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `d7bc2314b9d8`, spec `65ef5a6947c3`
- Opdracht `docker compose run --build --rm test`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `d7bc2314b9d8`, spec `65ef5a6947c3`
- Eerdere controlerondes: 2

### Reviews

- Reviewronde 1: rol `[Loop] Review`, provider `codex`, model aangevraagd `gpt-6.1-sol`, uitgevoerd gpt-6.1-sol, oordeel FAIL, score 8, gecontroleerde versie inhoud `8a4992f2c8d7`, spec `85824b35b111`, bevindingen: 1
  - hoog: De acceptatieomgeving roept uitsluitend 'aimm seed' aan, dat alleen het demo-effect maakt ('application/use\_cases.py:127'), terwijl eigenaarstest 2 ESEF-filingdata, boekjaren en een jaarverslag vereist; deze testdata ontbreken in de seed en worden volgens het uitvoeringsverslag via externe bronnen …
- Reviewronde 2: rol `[Loop] Review`, provider `codex`, model aangevraagd `gpt-6.1-sol`, uitgevoerd gpt-6.1-sol, oordeel FAIL, score 8, gecontroleerde versie inhoud `572ad869eba6`, spec `85824b35b111`, bevindingen: 1
  - hoog: De acceptatieomgeving seedt nog steeds uitsluitend het demo-effect via seed\_demo\_security, terwijl eigenaarstest 2 ESEF-filingdata, boekjaren en een jaarverslag vereist; de herstelronde wijzigt alleen het verslag en blijft afhankelijk van echte openbare bronnen buiten een live verify-script, zodat …
- Reviewronde 3: rol `[Loop] Review`, provider `codex`, model aangevraagd `gpt-6.1-sol`, uitgevoerd gpt-6.1-sol, oordeel PASS, score 9, gecontroleerde versie inhoud `d7bc2314b9d8`, spec `65ef5a6947c3`, bevindingen: geen bevindingen

### Acceptatieproeven

- Versie `1cdafb808059`: ONVOLLEDIG

### Eigenaarsbesluiten

- 2026-11-11 17:06:50: release geaccepteerd, archiveren gekozen

Onveilig detail, zoals een geheime waarde of een absoluut lokaal pad, is weggelaten.
