# Verify-versnelling — smallere selectie en minder Laag 1 in verify-release

**Sluit:** geen productacceptatie-ID; onderhoud van de ontwikkelwerkwijze.
**Status:** afgerond op de branch; reviewherstel en beide specificatiebesluiten verwerkt. Eigenaarakkoord, merge en deploy open.
Zie het [verslag](implementation/report.md).
**Afhankelijkheid:** start pas nadat Loop #167 (`delivery/run-167-rapporten-zoeken-nazorg`)
op `main` staat. Die branch voegt `keep_project` toe aan `scripts/verify-lib.sh`.

## Aanleiding

In Loop #167 draaiden alle acht niet-live verify-scripts tegelijk, ruim een kwartier.
De oorzaak is de regel in `scripts/verify-select.sh`: een wijziging aan `verify-lib.sh`
selecteert alle niet-live scripts plus `verify-cleanup`. De branch wijzigde in
`verify-lib.sh` alleen `keep_project`, die uitsluitend live-scripts gebruiken.
De functionele wijziging zelf selecteerde alleen `verify-f2.6` en `verify-invoerbehoud`.

Gemeten duur (start 14:02 UTC, 17 november 2026, alle acht tegelijk):

| Script | Duur | Door de functionele wijziging geselecteerd |
|--------|------|--------------------------------------------|
| verify-release | 15+ min | nee |
| verify-deploy | 9,5 min | nee |
| verify-backup | 5,5 min | nee |
| verify-1b | 5 min | nee |
| verify-f2.6 | 4 min | ja |
| verify-invoerbehoud | 1,5 min | ja |
| verify-compose-setup | 20 s | nee |
| verify-cleanup | 4 s | ja (eigen wijziging) |

`verify-release.sh` draait daarnaast drie keer de echte Laag 1 (`check.sh`, met
pnpm install en de pytest-suite) op een mergeresultaat: in de scenario's "Geslaagde
release", "Herhaalde aanroep na een merge zonder push" en "Revert van de eerste merge".
Voor het gedrag van `release.sh` telt alleen de exitstatus van de gecommitte `check.sh`.
Het scenario "check.sh rood" gebruikt al een gecommitte stub.

## Resultaat

1. **Eigen bibliotheek voor live-scripts.** `keep_project` en wat alleen de live-scripts
   gebruiken, staan in een eigen bestand, bijvoorbeeld `scripts/verify-live-lib.sh`.
   Alleen `verify-*-live.sh` laadt dat bestand. `verify-lib.sh` bevat alleen wat
   niet-live scripts of `verify-cleanup.sh` nodig hebben.
2. **Selector.** `scripts/verify-select.sh` selecteert bij een wijziging aan het nieuwe
   bestand naast `check.sh` alleen `verify-cleanup` (tonende run), omdat live-scripts
   nooit automatisch draaien. Een wijziging aan `verify-lib.sh` selecteert zoals nu
   alle niet-live scripts.
   `verify-select.sh --check` kent het nieuwe bestand als uitzondering, net als
   `verify-lib.sh`.
3. **Eén echte Laag 1 in verify-release.** Alleen het scenario "Geslaagde release" draait
   de echte `check.sh` op het mergeresultaat. De andere scenario's die nu Laag 1 draaien,
   gebruiken in de wegwerprepository een gecommitte `check.sh` met de exitstatus die het
   scenario nodig heeft, zoals "check.sh rood" al doet.
4. `.claude/rules/testing.md` noemt het nieuwe bestand bij de uitzonderingen van de
   selector, in dezelfde zin als `verify-lib.sh` en `verify-cleanup.sh`.

## Meetbare acceptatie

- `sh scripts/verify-select.sh <base>` met als enige wijziging het nieuwe live-bestand
  drukt uitsluitend `check.sh` en `verify-cleanup` af.
- Met als enige wijziging `scripts/verify-lib.sh` drukt het alle niet-live scripts af,
  zoals nu.
- `sh scripts/verify-select.sh --check` slaagt.
- `verify-release.sh` slaagt en het log bevat precies één `test session starts`.
  Op 17 november waren dat er drie.
- Alle live-scripts laden het nieuwe bestand en `--keep` werkt zoals na Loop #167:
  het log bevat `BEWAARD: wegwerpproject <project>;` en `verify-cleanup.sh --apply`
  ruimt het project en het env-bestand op.
- Leg de duur van `verify-release.sh` vóór en na vast in het rapport.

## Beoordeelbare acceptatie

- Een lezer van `verify-lib.sh` en het nieuwe bestand ziet zonder uitleg welke functie
  bij welke soort script hoort.
- Elk scenario in `verify-release.sh` dat een stub gebruikt, zegt in één regel waarom
  de echte Laag 1 daar niets toevoegt.

## Beschermde invarianten

- `release.sh` en `deploy.sh` krijgen geen testvlag, omgevingsvariabele of andere
  omweg om `check.sh` over te slaan. De stub staat alleen in de wegwerprepository en
  is gecommit, zodat "de gecommitte check.sh telt" blijft gelden.
- Een lokale, niet-gecommitte `check.sh` met exit 0 vervangt de gecommitte niet;
  het bestaande scenario blijft dat bewijzen.
- `verify-select.sh` selecteert nooit een `verify-*-live.sh`.
- Wijzigingen aan de gedeelde kern van `verify-lib.sh` (claim, poorten, opruimen,
  `source_commit`) blijven alle niet-live scripts selecteren.
- Geen ander verify-script verliest een scenario.

## Acceptatietest eigenaar

1. Draai `sh scripts/verify-select.sh main` op de branch. Verwacht: `check.sh` en alle
   acht niet-live controles, omdat deze eenmalige splitsing `verify-lib.sh` wijzigt.
   De smallere selectie bij alleen de live-bibliotheek is afzonderlijk bewezen onder
   Meetbare acceptatie.
2. Open het log van `verify-release.sh` uit de bouwronde. Verwacht: geslaagd, één
   pytest-sessie en een kortere duur dan de 15+ minuten van 17 november.
3. Draai één live-script met `--keep` en daarna `sh scripts/verify-cleanup.sh --apply --max-age 0`.
   Verwacht: het project blijft eerst staan en is daarna volledig opgeruimd.

## Budget

Herstelrondes: 3
