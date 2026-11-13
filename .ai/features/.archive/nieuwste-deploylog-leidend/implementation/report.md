# Bouwverslag: nieuwste deploylog leidend

Datum: 13 november 2026. Scope: uitsluitend
`.ai/features/.archive/nieuwste-deploylog-leidend/spec.md` met SHA-256
`56e6c183021e0f18ad50cce7cc1b108b8a77e845ed35a32f8022c0a2f37cb570`.

## Wijzigingen

- `scripts/release.sh`: één gedeeld leespunt voor uitsluitend het nieuwste
  deploylog, op volgorde van de UTC-lognamen. Een ongeldig bestaand log geeft in
  de voorcontrole exit 2 met de voorgeschreven melding. Na de voorcontrole telt
  alleen actueel bewijs met back-up voor een commit die het doel bevat.
- `scripts/verify-release.sh`: vijf nieuwe loggevallen (leeg, mislukt, symlink,
  map, onbekende commit), zowel met een reeds verwerkte als een nog onverwerkte
  branch. Na verwijderen van alleen het synthetische log wordt dezelfde eerdere
  aanroep herhaald, met ongewijzigde toestand en `Al gedeployd`.
- `README.md` en `.claude/skills/merge-deploy.md`: uitsluitend het nieuwste log
  telt; herstel vereist eerst controle van de instantie en daarna een expliciete
  deploy met back-up. Databaseherstel alleen levert geen deploybewijs.
- Dit verslag legt de uitvoering van deze bouwstap vast.

De spec, `deploy.sh`, de succesregel en de todo zijn ongewijzigd. Geen dependency
of migratie toegevoegd.

## Uitvoering

De gerichte proef is vóór de implementatie uitgevoerd:
`python3 artifacts/deploy-log-probe.py`, exit 1,
`artifacts/deploy-log-probe-red.log`. Beslissende uitvoer: de oude implementatie
geeft exit 0 in plaats van 2 en meldt `Al gedeployd` ondanks het nieuwere lege log.

Na de implementatie geeft hetzelfde commando exit 0:
`artifacts/deploy-log-probe-green.log` eindigt met `ALL PROBES PASSED`.
Zeven gevallen weigeren zonder wijziging en hervatten na verwijderen: leeg,
mislukt, symlink, kapotte symlink, map, onbekende commit en ander project.

`python3 artifacts/deploy-log-additional-probe.py`, exit 0,
`artifacts/deploy-log-additional-probe.log`: `ALL ADDITIONAL PROBES PASSED`.
Een lege back-upnotitie, `geen…`, `niet gemaakt…`, geen deploylog en een geldige
commit die het doel mist leiden tot een deploypoging. Een ouder succes verandert
dat niet. Deze proef gebruikt lokale Git-repositories en een deploystub.

`sh scripts/verify-select.sh`, exit 0,
`artifacts/nieuwste-deploylog-verify-select.log`: selecteert `check.sh` en
`verify-release.sh`. Volgens de lusregels zijn `check.sh` en de integratiesuite
niet afzonderlijk door deze bouwstap gestart; die blijven servercontroles.

`sh scripts/verify-release.sh`, exit 0, op bronversie
`75f071b6a5bb3bfa0167c1d42c23057a6374aea1` met schone werkboom vóór en na de
proef. Log: `artifacts/verify-release-20261113T020022Z.log`; consolekopie:
`artifacts/nieuwste-deploylog-verify-console.log`. De vijf nieuwe loggevallen en
alle bestaande gevallen zijn geslaagd. Beslissende uitvoer:

```text
Nieuwste log leeg geweigerd; ouder bewijs pas na verwijderen weer bruikbaar
Nieuwste log mislukt geweigerd; ouder bewijs pas na verwijderen weer bruikbaar
Nieuwste log symlink geweigerd; ouder bewijs pas na verwijderen weer bruikbaar
Nieuwste log map geweigerd; ouder bewijs pas na verwijderen weer bruikbaar
Nieuwste log onbekende-commit geweigerd; ouder bewijs pas na verwijderen weer bruikbaar
Geen van de vier geheimen in 25 releaselogs, de deploylogs of dit log
Bronversie 75f071b6a5bb3bfa0167c1d42c23057a6374aea1, werkboom schoon
ALLE CONTROLES GESLAAGD
Geen containers, volumes, netwerken of images van aimm-verify-20261113t020022z-533038 meer
```

`sh -n scripts/release.sh scripts/verify-release.sh`, exit 0,
`artifacts/nieuwste-deploylog-shell-syntax.log`.
`git diff --check`, exit 0, `artifacts/nieuwste-deploylog-diff-check.log`.

Zelfcontrole: geen aanvullende punten gevonden. Normaal pad, weigering en
opruimen bij falen nagelezen. De documentatie doorzocht met `grep`;
`artifacts/nieuwste-deploylog-documentatie-zoek.log`. Oudere vermeldingen in het
implementatieverslag beschrijven historische uitvoering; de actuele regel staat
in README en merge-deploy. De gewijzigde lokale links en het README-anker bestaan.

## Open controles

De afzonderlijke servercontroles `sh scripts/check.sh` en
`docker compose run --build --rm test` zijn in deze bouwstap niet uitgevoerd.

<!-- promptmanager-loop-run-trace run=133 -->
## Runspoor looprun #133

Dit runspoor vat het opgeslagen bewijs van looprun #133 in PromptManager samen. Het detailbewijs staat bij die run in PromptManager, met het runnummer als sleutel, voor zover bewaard en toegankelijk. Het spoor bevat geen controlelogs, prompts of streamuitvoer, bevat geen nieuw AI-oordeel en beoordeelt of wijzigt eerdere tekst in dit verslag niet.

### Run

- Runnummer: 133
- Keten: `Implementation loop`
- Branch: `delivery/run-133-nieuwste-deploylog-leidend` (bronbranch `main`)
- Gecontroleerde versie van de geaccepteerde release: inhoud `aaf49a98dab0`, spec `56e6c183021e`

### Release

- Releasecommit: `4eef519b645b`
- Mergecommit: `ad95d48d056e`
- Gedeployde commit: `ad95d48d056e`
- Back-upverwijzing: `[pad weggelaten] (hostpad van de Docker Engine)`
- Eerdere releases, afwijzingen en terugdraaiingen in deze run: geen

### Controles

- Opdracht `sh scripts/check.sh`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `aaf49a98dab0`, spec `56e6c183021e`
- Opdracht `docker compose run --build --rm test`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `aaf49a98dab0`, spec `56e6c183021e`
- Eerdere controlerondes: 0

### Reviews

- Reviewronde 1: rol `[Loop] Review`, provider `codex`, model aangevraagd `gpt-6.1-sol`, uitgevoerd gpt-6.1-sol, oordeel PASS, score 10, gecontroleerde versie inhoud `aaf49a98dab0`, spec `56e6c183021e`, bevindingen: geen bevindingen

### Acceptatieproeven

- Versie `4eef519b645b`: AKKOORD

### Eigenaarsbesluiten

- 2026-11-13 03:06:50: beschermde paden geaccepteerd: `scripts/release.sh`
- 2026-11-13 03:14:58: release geaccepteerd, archiveren gekozen

Onveilig detail, zoals een geheime waarde of een absoluut lokaal pad, is weggelaten.
