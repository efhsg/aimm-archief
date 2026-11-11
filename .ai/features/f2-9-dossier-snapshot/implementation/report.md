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
  van [bevestiging in het dossier](../../.archive/f2-9-dossier-bevestiging/spec.md#acceptatietest-eigenaar):
  het aandeel in de browser, `aimm import esef … --filing 23719` uit het openbare register,
  twee boekjaren via `aimm kalender` en het jaarverslag vanaf de URL. Die inrichting hoort bij
  de test; een seed die het aandeel al maakt, laat stap 2.1 op een bestaand aandeel stuiten.
  Een fictieve seed kan de vereiste waarden niet leveren: `89.356.000.000 EUR`, filing 23719
  en het jaarverslag zijn echte brondata. Een echte filing of het jaarverslag hoort niet in
  Git (zie [ESEF-import, R7-F2](../../.archive/esef-import/implementation/report.md#eigenaarsakkoord-r7-f1-r7-f2)).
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
