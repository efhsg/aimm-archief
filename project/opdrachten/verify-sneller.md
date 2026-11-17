# Verify-scripts sneller: scherpere selectie en goedkopere proefcommits

Doel: verify-scripts minder vaak en korter laten draaien, zonder minder te bewijzen.
Aanleiding: op 17 november 2026 selecteerde `verify-select.sh` `verify-release` (6,7 min)
voor alleen een commentaarregel in `scripts/release.sh`. `verify-deploy` duurt 10 minuten;
stap 8 (nieuwe commit) kost 3,5 minuten, omdat de proefcommit `backend/src/aimm/__init__.py`
wijzigt. Daardoor bouwt de backend-image opnieuw vanaf `COPY backend/src` en `uv sync`
(`docker/backend.Dockerfile:114-115`). `verify-release` doet hetzelfde in zijn proefcommits.
Geen acceptatie-ID; dit is onderhoud.

## Eindtoestand

1. **Alleen commentaar of witruimte selecteert niets extra.** Bevat de wijziging aan een
   shell-, Python-, Dockerfile- of YAML-bestand alleen lege regels, witruimte of volledige
   commentaarregels (`#`, maar niet een shebang `#!`), dan selecteert `verify-select.sh` voor
   dat pad alleen `check.sh`. Elke andere wijziging selecteert zoals nu. Ook ongecommitte en
   nieuwe bestanden volgen deze regel; een nieuw bestand selecteert altijd zoals nu.
2. **Goedkopere proefcommits.** De proefcommits in `verify-deploy.sh` (stap "Deploy na een
   nieuwe commit") en `verify-release.sh` (`branch_commit`) wijzigen een bestand dat pas na
   `uv sync` in de image komt, bijvoorbeeld een commentaarregel in `backend/alembic.ini`.
   De stap bewijst nog steeds wat hij nu bewijst: een nieuwe image, de oude weg, en geen resten.
3. `.claude/rules/testing.md` → Welke controles zegt in één regel dat een wijziging van
   alleen commentaar of witruimte niets extra selecteert.

## Beschermde invarianten

- `release.sh` en `deploy.sh` krijgen geen testvlag of omweg; de wijziging zit alleen in de
  verify-scripts en de selector.
- Een gedragswijziging selecteert altijd minstens wat ze nu selecteert.

## Verificatie

- `verify-select.sh` op een proefcommit met alleen een commentaarregel in `scripts/release.sh`
  drukt alleen `sh scripts/check.sh` af. Met een gewijzigde coderegel erbij drukt hij ook
  `sh scripts/verify-release.sh` af.
- De duur van `verify-deploy` en `verify-release` vóór en na, uit de tijdstempels in hun logs,
  staat in het verslag.
- Draai Compose in de runner met `unset COMPOSE_PROJECT_NAME`.
