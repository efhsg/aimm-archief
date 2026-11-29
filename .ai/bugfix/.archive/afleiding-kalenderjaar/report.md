# Afgeleide perioden van een kalenderjaar verschuiven na een schrikkeljaar

**Status:** open
**Vastgelegd:** 29 november 2026 (beoordeling van de generieke werking van documenten-actueel)
**Herkomst:** code-inspectie op `bf8241a`; geen run of data.
**Git-basis bij onderzoek:** `bf8241a`
**Spec:** [Actuele documenten op de peildatum](../../../features/.archive/documenten-actueel/spec.md), Resultaat 2

## Symptoom

Bij een aandeel met een kalenderjaar en 2024 als laatste boekjaar in de kalender leidt AIMM 2025-Q1 af als
1 januari t/m 1 april 2025, in plaats van t/m 31 maart. Elk afgeleid periode-einde valt een dag te laat. Daardoor
schuiven ook de publicatietermijn en het twaalfmaandenvenster een dag op. Bij meer dan één jaar vooruit stapelt
de afwijking zich op over elk schrikkeljaar. De Ahold-test ziet dit niet, want een boekjaar van 52 weken heeft
geen schrikkeldag.

## Oorzaak

`periods_until` in `backend/src/aimm/evidence/actualiteit.py` (regel 38) verschuift elke periode met
`length * offset`, waarbij `length` de lengte in dagen van het laatste boekjaar is. Na een schrikkeljaar is dat
366 dagen. Voor een kalenderjaar is een vast aantal dagen geen jaar.

## Gewenst gedrag

- Heeft het laatste boekjaar 364 dagen (52 weken), dan blijft de verschuiving 364 dagen per jaar, zoals nu.
- Anders verschuift elke periodegrens met 12 kalendermaanden per jaar. Een grens op de laatste dag van een maand
  blijft op de laatste dag van de doelmaand. Zo wordt 28 februari 2027 dus 29 februari 2028.
- Labels, venster, termijnen en voorganger blijven gelijk. Geen migratie, geen wijziging aan de kalender.
- 53-weekse boekjaren blijven buiten deze reparatie, zoals in de spec.

## Acceptatie

- **Eenheidstest in `backend/tests/test_documenten_actueel.py`:**
  - kalenderjaar met 2024 als laatste boekjaar: 2025-Q1 loopt van 1 januari t/m 31 maart 2025, en 2028-Q1
    eindigt op 31 maart 2028;
  - een boekjaar dat eindigt op 28 februari 2027 levert 2028 met einde 29 februari 2028;
  - de bestaande Ahold-afleiding blijft gelijk.
- `sh scripts/check.sh` slaagt.

Erwin hoeft niets te openen: de regel heeft geen schermuitvoer, en de servercontroles leveren het bewijs.

## Reparatie

**Oorzaak:** `periods_until` verschoof elke periodegrens met de lengte in dagen van het laatste boekjaar. Na
een schrikkeljaar (366 dagen) viel daardoor elk afgeleid einde een dag te laat, en dat stapelde per
schrikkeljaar op.

**Wijziging:** `backend/src/aimm/evidence/actualiteit.py`, `periods_until`. Een lokale `shift` verschuift een
grens met 364 dagen per jaar als het laatste boekjaar 364 dagen telt (52 weken, ongewijzigd). Anders schuift
de grens 12 kalendermaanden per jaar op, en blijft een maandeinde een maandeinde (`calendar.monthrange`).
De lusvoorwaarde gebruikt dezelfde `shift`. Labels, venster, termijnen, voorganger en kalender blijven
ongewijzigd. Een 53-weeks laatste boekjaar valt nu in de kalendermaandtak; dat geval blijft buiten deze
reparatie, zoals in de spec.

**Tests:** `backend/tests/test_documenten_actueel.py` kreeg twee tests: kalenderjaar 2024 → 2025-Q1 loopt van
1 januari t/m 31 maart 2025 en 2028-Q1 eindigt op 31 maart 2028; boekjaar t/m 28 februari 2027 → 2028
eindigt op 29 februari 2028. De bestaande Ahold-test bleef ongewijzigd.

**Controles (waargenomen):**
- Met de oude `actualiteit.py` falen beide nieuwe tests (2 failed, 8 passed); met de reparatie slagen alle 10.
- `sh scripts/verify-select.sh main` noemt `sh scripts/check.sh` en `docker compose run --build --rm test`.
- `sh scripts/check.sh`: exitstatus 0, `LAAG 1 GESLAAGD`, backend 706 passed, 207 deselected
  (log `artifacts/check-run242.log`, buiten Git).
- De integratiesuite (`docker compose run --build --rm test`) heb ik niet gedraaid; die draait de server in
  de lus.

### Herstel R1-F1 en R1-F2

**R1-F1 (gedekte periode met eerder vastgelegde grens):** dekking werd op de volledige periode gematcht,
inclusief begin- en einddatum. Een zoekrun van vóór deze reparatie legde 2025-Q1 vast tot 1 april; de nieuwe
afleiding eindigt op 31 maart, dus telde het document niet meer mee. Een nieuwe `_current` in
`actualiteit.py` koppelt de dekking per soort en label aan de actueel afgeleide perioden. `actualiteit` en
`search_labels` gebruiken die. `coverage` matcht kandidaten al op label, dus het begrip blijft gelijk; er is
geen migratie.

**R1-F2 (53-weeks boekjaar):** de vaste verschuiving gold alleen voor 364 dagen. `shift` houdt nu de vaste
lengte van het laatste boekjaar aan bij 364 of 371 dagen, zoals vóór de reparatie. Een boekjaar van 3 januari
2022 t/m 8 januari 2023 levert weer 2023 van 9 januari 2023 t/m 14 januari 2024. De zin hierboven dat een
53-weeks boekjaar in de kalendermaandtak valt, geldt daarmee niet meer.

**Tests:** twee tests in `backend/tests/test_documenten_actueel.py`: het 53-weekse boekjaar hierboven; en een
kalenderjaar 2024 met gedekte 2024-Q1 en een vastgelegde 2025-Q1 tot 1 april: status `actueel` met einde
31 maart, zonder die dekking ontbreekt 2025-Q1, en `search_labels` vraagt niets meer.

**Controles (waargenomen):**
- Met de `actualiteit.py` van `0b1ca87` falen beide nieuwe tests (2 failed, 10 passed); met het herstel slagen
  alle 12.
- `sh scripts/verify-select.sh main` noemt `sh scripts/check.sh` en `docker compose run --build --rm test`.
- `sh scripts/check.sh`: eerste poging exitstatus 1 (mypy: `current.period` kan `None` zijn in de nieuwe
  test); na een `is not None`-controle exitstatus 0, `LAAG 1 GESLAAGD`, backend 708 passed, 207 deselected
  (log `artifacts/check-run242-r1.log`, buiten Git).
- De integratiesuite heb ik niet gedraaid; die draait de server in de lus.

### Herstel R2-F1

**Geschonden regel:** een eerder vastgelegde grens telt alleen als dekking waar de oude dagenafleiding die
grens zelf maakte. `_current` matchte elke vastgelegde periode op soort en label, dus ook een afwijking die de
schrikkeljaarbug niet veroorzaakte (2025-Q1 tot 30 maart gaf `actueel`).

**Wijziging:** `periods_until` kreeg `legacy=True`: dezelfde afleiding met de vaste dagenlengte van vóór de
reparatie. `_current` neemt een vastgelegde periode alleen nog mee als die exact gelijk is aan een huidige of
aan een oude afgeleide periode, en koppelt die dan op soort en label aan de huidige. `search_labels` leidt
de oude perioden zelf af; `actualiteit` krijgt ze als vierde argument (standaard leeg, dan alleen exacte
grenzen), en `Evidence.document_actualiteit` in `api.py` geeft ze mee.

**Tests:** de bestaande test `test_eerder_vastgelegde_periodegrens_blijft_dekken` geeft de oude perioden mee en
kreeg het faalgeval: 2025-Q1 vastgelegd van 1 januari t/m 30 maart 2025 ontbreekt op 1 juli 2025, en
`search_labels` vraagt 2025-Q1 weer op. Het normale geval (tot 1 april) blijft `actueel`.

**Controles (waargenomen):**
- `uv run pytest -q tests/test_documenten_actueel.py`: 12 passed. Met de `actualiteit.py` van `e677858` faalt
  de aangepaste test (TypeError op het nieuwe argument); een los script met dat oude bestand gaf voor de
  periode tot 30 maart `actueel`, met het herstel `verouderd`.
- `sh scripts/verify-select.sh main` noemt `sh scripts/check.sh`, `docker compose run --build --rm test` en
  `sh scripts/verify-f2.6.sh` (nieuw door de wijziging in `api.py`).
- `sh scripts/check.sh`: exitstatus 0, `LAAG 1 GESLAAGD`, backend 708 passed, 207 deselected
  (log `artifacts/check-run242-r2.log`, buiten Git).
- `sh scripts/verify-f2.6.sh`: exitstatus 1 in stap 0, omdat het script een gecommitte werkboom eist; het
  draaide dus niet inhoudelijk (log `artifacts/verify-f2.6-20261129T202527Z.log`). Het moet na de commit nog
  draaien, net als de integratiesuite, die ik niet heb gedraaid.

<!-- promptmanager-loop-run-trace run=242 -->
### Runspoor looprun #242

Dit runspoor vat het opgeslagen bewijs van looprun #242 in PromptManager samen. Het detailbewijs staat bij die run in PromptManager, met het runnummer als sleutel, voor zover bewaard en toegankelijk. Het spoor bevat geen controlelogs, prompts of streamuitvoer, bevat geen nieuw AI-oordeel en beoordeelt of wijzigt eerdere tekst in dit verslag niet.

#### Run

- Runnummer: 242
- Keten: `Bugfixlus`
- Branch: `delivery/run-242-afleiding-kalenderjaar` (bronbranch `main`)
- Gecontroleerde versie van de geaccepteerde release: inhoud `fdfba06e08dc`, spec `dddce218c3f1`

#### Release

- Releasecommit: `8fe292c6231f`
- Mergecommit: `90c1c2046afe`
- Gedeployde commit: `90c1c2046afe`
- Back-upverwijzing: `[pad weggelaten] (hostpad van de Docker Engine)`
- Eerdere releases, afwijzingen en terugdraaiingen in deze run: geen

#### Controles

- Opdracht `sh scripts/check.sh`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `fdfba06e08dc`, spec `dddce218c3f1`
- Opdracht `docker compose run --build --rm test`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `fdfba06e08dc`, spec `dddce218c3f1`
- Eerdere controlerondes: 2

#### Reviews

- Reviewronde 1: rol `Bugfix: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel FAIL, score 6, gecontroleerde versie inhoud `c6da9259ee82`, spec `dddce218c3f1`, bevindingen: 2
  - hoog: Bij kalenderjaar 2024 als laatste boekjaar moet een eerder gevonden, actief document voor 2025-Q1 ook na de correctie blijven meetellen, maar de opgeslagen dekking heeft nog 1 april als einddatum en komt daardoor niet overeen met de opnieuw afgeleide periode tot 31 maart, zodat het kwartaal bij een…
  - hoog: Een laatste boekjaar van 53 weken moet buiten de reparatie blijven, maar de voorwaarde behoudt alleen de vaste verschuiving voor 364 dagen, waardoor een boekjaar van 3 januari 2022 tot en met 8 januari 2023 nu een volgend einde op 8 januari 2024 krijgt in plaats van op 14 januari 2024 volgens de be…
  - Tegelijk met de controles (item #3891): controles green in 93 s, review in 52 s
- Reviewronde 2: rol `Bugfix: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel FAIL, score 7, gecontroleerde versie inhoud `b563dfa99575`, spec `dddce218c3f1`, bevindingen: 1
  - hoog: Bij kalenderjaar 2024 als laatste boekjaar en een gedekt 2024-Q1 moet 2025-Q1 op 1 juli 2025 als ontbrekend gelden als het enige actieve document is vastgelegd voor 1 januari t/m 30 maart en het kwartaal inmiddels is bevestigd t/m 31 maart, maar '\_current' controleert alleen soort en label en geeft…
  - Tegelijk met de controles (item #3900): controles green in 83 s, review in 66 s
- Reviewronde 3: rol `Bugfix: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel FAIL, score 7, gecontroleerde versie inhoud `fdfba06e08dc`, spec `dddce218c3f1`, bevindingen: 1
  - hoog: Met kalenderjaar 2024 als laatste boekjaar, een gedekt 2024-Q1 en een bevestigd 2025-Q1 t/m 30 maart moet dat bevestigde kwartaal op 1 juli 2025 als ontbrekend gelden als het enige 2025-Q1-document is vastgelegd t/m 1 april, maar '\_current' koppelt die oude afleiding op soort en label aan zowel de …
  - Tegelijk met de controles (item #3910): controles green in 83 s, review in 90 s

#### Acceptatieproeven

- Versie `8fe292c6231f`: AKKOORD

#### Eigenaarsbesluiten

- 2026-11-29 21:31:40: release geaccepteerd

Onveilig detail, zoals een geheime waarde of een absoluut lokaal pad, is weggelaten.
