# Kasbrugtoets eist leasebetalingen ook als die binnen CFO vallen

**Status:** open
**Vastgelegd:** 29 november 2026 (beoordeling van de generieke werking van kasbrug-kruistoets)
**Herkomst:** code-inspectie op `141808d`; geen run of data.
**Git-basis bij onderzoek:** `141808d`
**Spec:** [Kasbrugtoets](../../../features/.archive/kasbrug-kruistoets/spec.md), Resultaat 2 en 3

## Symptoom

Een aandeel waarvan de leasebetalingen binnen CFO vallen (`leasebetalingen_buiten_cfo` is onwaar) en dat geen
aparte leaseregel in het kasstroomoverzicht heeft, krijgt de toets ‘niet van toepassing’ met de reden
‘leasebetalingen ontbreekt’. Dat geldt bijvoorbeeld voor een US GAAP-onderneming met alleen operationele leases.
Volgens Resultaat 2 telt het bedrag dan niet mee, dus de toets had bruikbaar moeten zijn.

## Oorzaak

`gerealiseerd` in `backend/src/aimm/analytics/kasbrug.py` (regel 31) eist alle vier begrippen, `leasebetalingen`
ook, vóórdat het kijkt of leasebetalingen buiten CFO vallen. `toets` leest `leasebetalingen` al alleen als ze
buiten CFO vallen.

## Gewenst gedrag

- `leasebetalingen` is alleen vereist, en mag alleen dan niet negatief zijn, als `leasebetalingen_buiten_cfo`
  waar is.
- Vallen de leasebetalingen binnen CFO, dan is de gerealiseerde vrije kasstroom `operationele_kasstroom` −
  `capex_totaal` − `betaalde_rente_buiten_cfo`, met of zonder `leasebetalingen` in het snapshot. De rij ‘Rente en
  leases’ bevat dan alleen de rente.
- Verder blijven de toets en de huidige rekenversie (8) gelijk. Geen migratie, geen catalogus- of rekenversiewijziging.

## Acceptatie

- **Eenheidstest in `backend/tests/test_kasbrug.py`:**
  - leases binnen CFO zonder `leasebetalingen` geeft dezelfde bruikbare waarde als met;
  - leases buiten CFO zonder `leasebetalingen` geeft ‘niet van toepassing’ met ‘leasebetalingen ontbreekt’.
- `sh scripts/check.sh` slaagt. `aimm analyse herhaal` geeft 0 verschillen op de v8-run van de
  ketenproef.

Erwin hoeft niets te openen: Ahold heeft een leaseregel buiten CFO, dus zijn rapport verandert niet. De
servercontroles leveren het bewijs.

## Reparatie

**Oorzaak:** `gerealiseerd` in `backend/src/aimm/analytics/kasbrug.py` controleerde `leasebetalingen` altijd op
aanwezigheid en teken, ook als `leasebetalingen_buiten_cfo` onwaar is.

**Wijziging:** `gerealiseerd` voegt `leasebetalingen` alleen aan de vereiste begrippen toe als ze buiten CFO
vallen. De waarde is `operationele_kasstroom` − `capex_totaal` − `betaalde_rente_buiten_cfo` − de eventuele
leasebetalingen. `toets` was al juist: die leest leases alleen buiten CFO, dus ‘Rente en leases’ bevat binnen CFO
alleen de rente. Geen migratie, catalogus- of rekenversiewijziging.

**Test:** `test_leases_in_cfo_niet_nogmaals_aftrekken_en_ontbrekend_is_geen_nul` toetst nu dat leases binnen CFO
zonder `leasebetalingen` dezelfde bruikbare waarde geven als met. Het faalgeval (buiten CFO, ontbrekend →
‘leasebetalingen ontbreekt’) stond al in `test_onbruikbare_invoer`.

**Controles (in `backend/`):**
- `uv run pytest -q tests/test_kasbrug.py`: 10 passed.
- Dezelfde test met de oude `kasbrug.py`: 1 failed (de nieuwe bewering), 9 passed.
- `uv run ruff check` en `ruff format --check` op beide bestanden: geslaagd; `uv run mypy` op `kasbrug.py`:
  geen fouten.
- `sh scripts/check.sh` en `aimm analyse herhaal` op de ketenproef heb ik niet gedraaid.

**Herstel rode `check.sh` (mypy):** de testvariabele `binnen` werd als `dict[str, object]` afgeleid, terwijl
`gerealiseerd` een `Json` vraagt (regels 165–166). Ik heb haar als `Document` geannoteerd, zoals `BASIS`.
- `uv run --locked mypy` (in `backend/`): `Success: no issues found in 191 source files`, exit 0.
- `uv run pytest -q tests/test_kasbrug.py`: 10 passed.
- `ruff check` en `ruff format --check` op `tests/test_kasbrug.py`: geslaagd.

<!-- promptmanager-loop-run-trace run=248 -->
### Runspoor looprun #248

Dit runspoor vat het opgeslagen bewijs van looprun #248 in PromptManager samen. Het detailbewijs staat bij die run in PromptManager, met het runnummer als sleutel, voor zover bewaard en toegankelijk. Het spoor bevat geen controlelogs, prompts of streamuitvoer, bevat geen nieuw AI-oordeel en beoordeelt of wijzigt eerdere tekst in dit verslag niet.

#### Run

- Runnummer: 248
- Keten: `Bugfixlus`
- Branch: `delivery/run-248-03-kasbrug-leasevereiste` (bronbranch `main`)
- Gecontroleerde versie van de geaccepteerde release: inhoud `bd43ac2c08e2`, spec `2d21c6604ac8`

#### Release

- Releasecommit: `ed997fac1dcf`
- Mergecommit: `08e75a37c45d`
- Gedeployde commit: `08e75a37c45d`
- Back-upverwijzing: `[pad weggelaten] (hostpad van de Docker Engine)`
- Eerdere releases, afwijzingen en terugdraaiingen in deze run: geen

#### Controles

- Opdracht `sh scripts/check.sh`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `bd43ac2c08e2`, spec `2d21c6604ac8`
- Opdracht `docker compose run --build --rm test`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `bd43ac2c08e2`, spec `2d21c6604ac8`
- Eerdere controlerondes: 1

#### Reviews

- Reviewronde 1: rol `Bugfix: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel FAIL, score 8, gecontroleerde versie inhoud `f9dd78c6c100`, spec `2d21c6604ac8`, bevindingen: 1
  - hoog: Bij leases buiten CFO moet de bestaande toetsuitkomst gelijk blijven, maar met CFO van 100 miljoen, nul capex en rente, en leasebetalingen van 100 miljoen plus 10⁻²⁶ rondt 'sum' het leasebedrag bij 34 significante cijfers vóór de aftrek af, waardoor de eerdere vrije kasstroom van −10⁻²⁶ nul wordt e…
  - Tegelijk met de controles (item #4092): controles red in 77 s, review in 96 s
- Reviewronde 2: rol `Bugfix: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel PASS, score 9, gecontroleerde versie inhoud `bd43ac2c08e2`, spec `2d21c6604ac8`, bevindingen: 1
  - middel: De vereiste uitkomst ‘0 verschillen’ voor de Ahold-v8-run is in de acceptatieomgeving niet verifieerbaar, omdat de acceptatiehook bij dit dossier alleen fictieve data laadt (.promptmanager/acceptance-start.sh:124) en de gerapporteerde servercontroles de Ahold-ketenproef niet uitvoeren.
  - Tegelijk met de controles (item #4099): controles green in 103 s, review in 75 s

#### Acceptatieproeven

- Versie `ed997fac1dcf`: ONVOLLEDIG

#### Eigenaarsbesluiten

- 2026-11-30 12:02:39: release geaccepteerd

Onveilig detail, zoals een geheime waarde of een absoluut lokaal pad, is weggelaten.
