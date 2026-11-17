# Uitvoeringsverslag — verify-versnelling

Datum: 17 november 2026. Opdracht: [spec](../spec.md).
Branch: `feature/verify-versnelling`. Geteste codecommit:
`aeb7e59b61a27653cae1e5f040e37d8fdab86d7d`; alle proeven met `source_commit` begonnen
en eindigden op die SHA met een schone werkboom. De nulmeting draaide op `4f0c517`.

## Implementatie

- `scripts/verify-live-lib.sh` laadt de gedeelde kern en levert `keep_project`.
  Alle zes `verify-*-live.sh` laden deze uitbreiding. De kern blijft eigenaar van
  opruimen en de bestaande bewaarvlag; claim, poorten en `source_commit` zijn ongewijzigd.
- `scripts/verify-select.sh` kent de live-bibliotheek als uitzondering op `--check`.
  Alleen dit bestand wijzigen selecteert Laag 1, de integratiesuite en de tonende
  opruimrun. De gedeelde kern blijft alle niet-live verify-scripts selecteren.
- `scripts/verify-release.sh` draait alleen bij de eerste geslaagde release de echte
  Laag 1. Hervatten en revert gebruiken een gecommitte groene stub in de clone.
  De rode proef gebruikt een gecommitte rode stub op de basis, zodat de proefbranch
  de lokale groene `check.sh` niet overschrijft. Daarna wordt de groene fixture hersteld.
  De bestaande scenario's en controles blijven behouden.
- `scripts/verify-cleanup.sh` verwijst naar de nieuwe locatie van `keep_project`.
  README en `.claude/rules/testing.md` beschrijven de bibliotheek en selectie.

`scripts/release.sh`, `scripts/deploy.sh` en de echte `scripts/check.sh` zijn ongewijzigd.
Er is geen vlag of omgevingsvariabele toegevoegd om productiecontroles over te slaan.
Het genoemde `project/aimm_development_standards.md` bestaat niet; de codestandaard
uit `CLAUDE.md`, `.claude/rules/coding-standards.md`, is gevolgd.

## Uitvoering

Alle logpaden hieronder zijn relatief aan de worktree-root. De geselecteerde
niet-live proeven draaiden tegelijk, eenmaal na de codecommit.

| Commando | Exit | Beslissend resultaat | Log onder `artifacts/` |
|---|---:|---|---|
| `sh scripts/check.sh` | 0 | Laag 1 geslaagd; 432 tests geslaagd | `check-verify-versnelling.log` |
| `sh scripts/verify-select.sh --check` | 0 | Koppeling volledig: 7 verify-scripts | `check-verify-versnelling.log` |
| `sh scripts/verify-select.sh main` | 0 | Laag 1, integratiesuite en alle acht niet-live controles | `verify-selection.log` |
| `docker compose run --build --rm test` | 0 | 150 integratietests geslaagd | `integration-after.console.log` |
| `sh scripts/verify-1b.sh` | 0 | Alle controles geslaagd; 248 s | `verify-1b-20261117T170328Z.log` |
| `sh scripts/verify-deploy.sh` | 0 | Alle controles geslaagd; 599 s | `verify-deploy-20261117T170328Z.log` |
| `sh scripts/verify-release.sh` | 0 | Alle controles geslaagd; 500 s; één pytest-sessie | `verify-release-20261117T170328Z.log` |
| `sh scripts/verify-backup.sh` | 0 | Alle controles geslaagd; 307 s | `verify-backup-20261117T170328Z.log` |
| `sh scripts/verify-compose-setup.sh` | 0 | Alle controles geslaagd; 28 s | `verify-compose-setup-20261117T170328Z.log` |
| `sh scripts/verify-f2.6.sh` | 0 | Alle controles geslaagd; 181 s | `verify-f2.6-20261117T170328Z.log` |
| `sh scripts/verify-invoerbehoud.sh` | 0 | Invoerbehoud geslaagd; 139 s | `verify-invoerbehoud-20261117T170328Z.log` |
| `sh scripts/verify-cleanup.sh` | 0 | Alleen getoond; 2 s | `verify-cleanup-20261117T170328Z.log` |
| `sh scripts/verify-rapporten-zoeken-nazorg-live.sh --keep` | 0 | Echte Codex-zoekrun gereed; project en env-bestand bewaard; 220 s | `verify-rapporten-zoeken-nazorg-live-20261117T170329Z.log` |
| `sh scripts/verify-cleanup.sh --apply --max-age 0` | 0 | Bewaard project en env-bestand verwijderd; lopende proeven behouden | `verify-cleanup-20261117T170819Z.log` |
| `docker compose down --volumes --remove-orphans` | 0 | Eigen teststack opgeruimd | `integration-cleanup.log` |

De integratiesuite meldt één Pydantic `UnsupportedFieldAttributeWarning` over de
alias `security_id`; geen gefaalde tests. Geen nieuwe permanente tests toegevoegd:
de bestaande releaseproef bewaakt de gewijzigde kern. Shellsyntaxis is gecontroleerd
met `sh -n` voor alle verify-bestanden (exit 0; `artifacts/verify-script-syntax.log`).

## Selectie en bewaren

Eenmalige proeven in een losse repository onder `artifacts/`, met de gewijzigde scripts:
`python3 artifacts/verify-selector-cases.py`, exit 0; `artifacts/verify-selector-cases.log`.

- Alleen `verify-live-lib.sh`: `check.sh`, `docker compose run --build --rm test`,
  `verify-cleanup.sh`; geen andere verify-proef.
- Alleen `verify-lib.sh`: `check.sh` en alle acht niet-live controles.
- Alleen een live-script: uitsluitend `check.sh`.
- Een onbekend niet-live verify-script laat `--check` terecht falen met exit 1.

De live-proef gebruikte Codex 0.169.0, zonder EODHD-sleutel of Claude-token.
De zoekrun eindigde `gereed` met vijf kandidaten. Beslissende uitvoer:

```text
BEWAARD: wegwerpproject aimm-verify-20261117t170329z-ac5229;
Geen containers, volumes, netwerken of images van aimm-verify-20261117t170329z-ac5229 meer
Env-bestand .../.verify-rapporten-zoeken-nazorg-live-20261117T170329Z.env verwijderd
```

Vóór opruimen bestonden drie Compose-containers en het env-bestand met modus `600`.
Daarna ontbraken env-bestand, containers, claims, volumes, netwerken en images.
Dit is apart teruggelezen: `artifacts/verify-keep-state-before.log` en
`artifacts/verify-keep-state-after.log`, beide exit 0.

## Duur releaseproef

| Versie | Begin–einde (UTC), inclusief opruimen | Duur | Pytest-sessies | Exit |
|---|---|---:|---:|---:|
| Vóór, `4f0c517` | 16:40:11–16:59:11 | 1140 s (19:00) | 3 | 0 |
| Na, `aeb7e59` | 17:03:28–17:11:48 | 500 s (8:20) | 1 | 0 |

De waargenomen afname is 10 minuten 40 seconden. Dit is geen geïsoleerde benchmark:
de Docker-cache was warmer en de nieuwe proef draaide tegelijk met de andere controles.
De reductie van drie naar één echte Laag 1 staat los daarvan vast in de logs.
Nulmeting: `artifacts/verify-release-20261117T164011Z.log`.
Vergelijking met exitstatus en sessietelling: `artifacts/verify-release-comparison.log`.

## Zelfcontrole en overdracht

Zelfcontrole: 1 punt hersteld (Correct: rode stub eerst op de gecommitte basis;
anders weigert de overlapcontrole de lokale groene `check.sh` vóór de rollbackproef).
Normale afloop, falen, opruimen, verwijzingen en de beschermde invarianten zijn doorgelopen.

De meetbare acceptatie is uitgevoerd. Acceptatietest eigenaar, stap 1, bevat één
tegenstrijdigheid: de eerste splitsing wijzigt noodzakelijk `verify-lib.sh`, terwijl
die stap vraagt om niet alle acht controles te selecteren. Resultaat 2 en de
beschermde invariant eisen juist de brede selectie voor deze kern. Die selectie is
behouden en alle acht controles zijn uitgevoerd. De smallere selectie bij alleen
een wijziging aan de nieuwe live-bibliotheek is afzonderlijk aangetoond. De tekst
van acceptatiestap 1 is niet stilzwijgend aangepast; die formulering blijft open.

Onafhankelijke review in een andere sessie en eigenaarakkoord staan nog open.
