# Alleen het nieuwste deploylog bewijst wat live staat

**Sluit:** geen acceptatie-ID. Veiligheid van de release.
**Status:** opgesteld op 12 november 2026 uit ongecommit werk in de worktree
`aimm-acceptatie-start-hook` (basis `3b94db8`), die daarna is verwijderd; ter beoordeling
door Erwin.
**Bronnen:** [README → release](../../../../README.md#release-voor-de-lus-van-promptmanager),
[merge-deploy → hervatten](../../../../.claude/skills/merge-deploy.md).
**Cyclus:** [lus van PromptManager](../../../../.claude/rules/workflow.md#lus-van-promptmanager).
Niet tegelijk met [hoofdmap-alleen-conflict](../../hoofdmap-alleen-conflict/spec.md) bouwen: beide
wijzigen `scripts/release.sh`; de tweede start vanaf de `main` met de eerste.

## Aanleiding

Na merge en push bepaalt `release.sh` of de wijziging al live staat. Daarvoor doorzoekt het alle
`artifacts/deploy-*.log` van nieuw naar oud en neemt het eerste log met een succesregel en een
back-up voor een commit die de wijziging bevat. Mislukt een latere deploy, of wordt die
onderbroken, dan vindt het script toch een ouder succes en meldt "Al gedeployd", terwijl de
instantie in een onbekende toestand kan staan: een mislukte deploy kan al diensten hebben
gestart.

## Resultaat

1. **Nieuwste log is leidend.** Alleen het nieuwste `artifacts/deploy-*.log` bewijst de actuele
   deploytoestand. Een ouder succes telt niet als er een later log is.
2. **Vroege weigering.** Bestaat er een deploylog, dan leest `release.sh` het nieuwste al in de
   voorcontrole, vóór merge, push of deploy. Het weigert (exit 2) met
   "actuele deploytoestand onbekend; controleer de instantie vóór hervatting" als dat log:
   - geen succesregel voor dit project heeft (leeg, onderbroken of `DEPLOY MISLUKT`);
   - geen gewoon leesbaar bestand is (bijvoorbeeld een symlink);
   - een commit noemt die niet bestaat of niet te lezen is.
   Zonder deploylog verandert er niets.
3. **Een weigering schrijft geen deploylog.** Een weigering vóór wijzigingen laat eerder geldig
   bewijs dus intact.
4. **Deploycontrole na merge en push.** "Al gedeployd" alleen als het nieuwste log een
   succesregel heeft met een back-up (niet leeg, niet "geen…", niet "niet gemaakt…") voor een
   commit die het doel bevat; anders volgt de deploy. De logica staat op één plek en wordt door
   voorcontrole en deploycontrole gebruikt.
5. **Documentatie.** De README (herhaalde aanroep) beschrijft de regel en het herstel bij een
   onbekende toestand: controleer en herstel eerst de instantie; deploy daarna buiten de lus met
   `sh scripts/deploy.sh --require-backup`; hervat pas als het nieuwste log succes met back-up
   voor dat doel toont. Een databaseherstel via het beheermenu levert dat bewijs niet. In
   `merge-deploy` (tabel "Bewijs / Stap klaar") wordt het het nieuwste deploylog. Zoek met
   `grep` ook andere plekken die het deploybewijs beschrijven en werk ze bij.
6. `scripts/release.sh` is een beschermd pad; de lus legt de diff eerst aan Erwin voor.

## Budget

Herstelrondes: 2

## Meetbare acceptatie

1. `sh scripts/check.sh` eindigt met exit 0; `docker compose run --build --rm test` eindigt met
   exit 0.
2. `sh scripts/verify-release.sh` eindigt met exit 0 en bevat een nieuw geval na de geslaagde
   release en de herhaalde aanroep:
   - een later, leeg deploylog (onderbroken) en een later log met `DEPLOY MISLUKT` laten een
     nieuwe aanroep elk weigeren met exit 2 en "actuele deploytoestand onbekend", zonder
     "RELEASE GESLAAGD" en zonder wijziging van de toestand;
   - na het verwijderen van alleen dat synthetische log geeft dezelfde aanroep exit 0 en
     "Al gedeployd", zonder nieuwe merge, push of deploy.
3. De bestaande gevallen van `verify-release.sh` blijven groen.

## Beoordeelbare acceptatie

- De logregel wordt op één plek gelezen en ontleed.
- Geen nieuwe dependency; geen wijziging buiten `release.sh`, `verify-release.sh` en de documentatie.

## Beschermde invarianten

- Een weigering wijzigt niets: geen merge, push, deploy of nieuw deploylog.
- `deploy.sh` en de vorm van de succesregel (`DEPLOY GESLAAGD: <project> op <sha>; back-up: …`)
  blijven gelijk.
- De beschermde paden uit `.ai/loop.json` wijzigen alleen zoals in Resultaat. Niet testen tegen
  `aimm-dev`.

## Acceptatietest eigenaar

1. Draai in de worktree van de branch `sh scripts/verify-release.sh`. Verwacht: exit 0, en in de
   uitvoer het nieuwe geval uit Meetbare acceptatie 2 als geslaagd.

Akkoord als de stap de verwachte uitkomst heeft.

## Buiten deze opdracht

- Automatisch herstel van een instantie na een mislukte deploy.
- Ongecommitte bestanden in de hoofdmap; die regelt
  [hoofdmap-alleen-conflict](../../hoofdmap-alleen-conflict/spec.md).
