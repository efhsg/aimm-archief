# Cijfers bijwerken start niets zonder AIMM_AI_PROVIDER

**Status:** open
**Vastgelegd:** 5 december 2026 (gevonden na runs 321 en 322: de hogere leesversie las op aimm-dev niets opnieuw)
**Herkomst:** aimm-dev alleen gelezen (figure-runs, omgeving van de api, verouderde documenten via
`outdated_figure_documents`); releaselogs in `artifacts/`; geldt voor elk aandeel.
**Git-basis bij onderzoek:** `7704ef38`
**Specreview:** 293 review_1 verwerkt (R1-F1 tot en met R1-F4)

Doel: na een release die de leesversie of catalogusversie verhoogt, leest aimm-dev de verouderde documenten vanzelf
opnieuw met dezelfde provider als de API. Vereiste kwaliteit: één bron voor de provider; geen nieuwe configuratie.

## Symptoom

Run 321 verhoogde `FIGURE_READ_VERSION` naar 2. De releases van runs 321 en 322 startten `aimm cijfers bijwerken`
(`exit 0`). Daarna draait geen enkele figure-run met leesversie 2: alle 176 runs staan op versie 1. Er wachten 34
verouderde documenten (Ahold 15, Shell 7, ASML 12). Bij ASML zijn de 20-F's 2022 en 2023 daardoor niet opnieuw gelezen;
lease- en schuldposten 2021–2022 blijven open, en Documenten toont daar een "!".

## Oorzaak

`update_figures` in `backend/src/aimm/application/cli.py` stopt als de omgevingsvariabele `AIMM_AI_PROVIDER` leeg
is: "AIMM_AI_PROVIDER is niet gezet; er is niets gestart", met exit 0. De API gebruikt bij een lege variabele de
standaard uit `AiSettings` (`codex`, `config.py`). Op aimm-dev staat de variabele niet in de `.env`, dus de API leest
cijfers met Codex en de CLI start nooit iets. De poort bestaat sinds bugfix 01 (run 245, 30 november).
`scripts/release.sh` start de opdracht met `exec -d`, dus de melding komt in geen enkel log.

## Gewenst gedrag

1. **Eén provider.** `aimm cijfers bijwerken` gebruikt de provider uit `load_ai_settings()`, zoals de API: een lege
   `AIMM_AI_PROVIDER` betekent `codex`. De poort op de omgevingsvariabele vervalt. Een ongeldige waarde stopt de
   opdracht zoals nu, met exit 2 en de reden uit `ConfigurationError`, en start dan niets.
2. **Wat blijft.** De volgorde (één document tegelijk), het herstel van afgebroken runs, de aanroep in
   `scripts/release.sh` (alleen op aimm-dev) en de uitvoer per aandeel blijven zoals ze zijn. Alleen de module
   Application (`cli.py`); geen migratie, geen API-wijziging.
3. **Wat Erwin ziet.** De release van deze bugfix start `aimm cijfers bijwerken` met de nieuwe code. Op de
   achtergrond leest aimm-dev daarna de 34 verouderde documenten van Ahold, Shell en ASML na elkaar opnieuw met
   Codex (op abonnement). In de lezer van elk van die documenten staat dan "gelezen" met de datum van de release.
   Neemt de nieuwe lezing waarden aan, dan gaat bij ASML het "!" bij jaarverslag 2022 en 2023 naar ✓ en krijgt
   Bevestiging waarden voor de lease- en schuldposten 2021–2022; hoeveel, hangt af van wat Codex leest. Erwin hoeft
   niets te starten.

## Acceptatie

- Integratietest in `backend/tests/test_documentcijfers_integration.py`. Normaal geval, via `cli.update_figures`:
  zonder `AIMM_AI_PROVIDER` in de omgeving start de opdracht de run voor het verouderde document, en die eindigt
  `gereed` onder de huidige catalogus- en leesversie. (De standaardprovider zelf komt uit `load_ai_settings`,
  Gewenst gedrag 1; de test gebruikt de testlezer van de fixture.) Faalgeval, via `cli.main(["cijfers",
  "bijwerken"])` (daar laadt de CLI de AI-instellingen): met `AIMM_AI_PROVIDER=onbekend` stopt ze met exit 2,
  stderr noemt `AIMM_AI_PROVIDER` maar niet de waarde, en er ontstaat geen run. De bestaande tests die de variabele
  zetten, blijven slagen. De docstring van `update_figures` in `cli.py` en die van de testmodule noemen niet meer
  "een start zonder `AIMM_AI_PROVIDER`".
- Geen live-proef: de opdracht draait alleen op aimm-dev, na de release. Erwin opent daarna ASML → Documenten
  (Gewenst gedrag 3).

## Buiten deze opdracht

De uitvoer van `aimm cijfers bijwerken` in het releaselog (nu `exec -d`); een andere standaardprovider; het herlezen
zelf versnellen of parallel draaien; `AIMM_AI_PROVIDER` in de `.env` van aimm-dev zetten; het commentaar in
`scripts/release.sh` ("Zonder AIMM_AI_PROVIDER start de opdracht niets"), want dat is een beschermd pad en klopt
na deze fix niet meer (recht te zetten in een opdracht die `release.sh` raakt).

## Reparatie

- **Oorzaak.** `update_figures` in `backend/src/aimm/application/cli.py` stopte met exit 0 als
  `AIMM_AI_PROVIDER` leeg was, terwijl `main` de lezer al bouwt uit `load_ai_settings()` (leeg = `codex`).
- **Wijziging.** De poort op de omgevingsvariabele en de ongebruikte `import os` zijn weg; de opdracht leest met
  `runtime.figure_reader`, dus met dezelfde provider als de API. Een ongeldige waarde stopt al in `main` via
  `ConfigurationError` (exit 2). De docstrings van de module, van `update_figures` en van de testmodule zijn
  bijgewerkt.
- **Bewijs.** In `backend/tests/test_documentcijfers_integration.py`:
  `test_cijfers_bijwerken_leest_zonder_ai_provider_met_de_standaard` (zonder variabele leest de opdracht het
  verouderde document, status `gereed`, niets meer verouderd; faalt op de oude poort) en
  `test_cijfers_bijwerken_met_een_ongeldige_ai_provider_start_niets` (via `cli.main`: exit 2, stderr noemt
  `AIMM_AI_PROVIDER` maar niet de waarde, geen lezing, document blijft verouderd). Ruff format/check en mypy op
  beide bestanden: groen. Tests zelf niet gedraaid in deze stap.

### Herstel R1-F1

- **Geschonden regel.** Acceptatie, faalgeval: "er ontstaat geen run". De test keek alleen naar de testlezer en naar
  `outdated_figure_documents`, die een nieuwe run op `bezig` of `mislukt` niet zien.
- **Wijziging.** `test_cijfers_bijwerken_met_een_ongeldige_ai_provider_start_niets` leest nu vóór en na
  `cli.main(["cijfers", "bijwerken"])` alle rijen in `evidence.figure_runs` van het document, elke status
  (`_scalar` uit `test_waarneming_integration`). Vooraf staat er precies één run op `gereed`; na exit 2 is dat
  ongewijzigd. Geen productcode gewijzigd. Ruff format/check op het testbestand en `mypy` over de backend: groen.
  Tests niet gedraaid in deze stap.

<!-- promptmanager-loop-run-trace run=323 -->
### Runspoor looprun #323

Dit runspoor vat het opgeslagen bewijs van looprun #323 in PromptManager samen. Het detailbewijs staat bij die run in PromptManager, met het runnummer als sleutel, voor zover bewaard en toegankelijk. Het spoor bevat geen controlelogs, prompts of streamuitvoer, bevat geen nieuw AI-oordeel en beoordeelt of wijzigt eerdere tekst in dit verslag niet.

#### Run

- Runnummer: 323
- Keten: `Bugfixlus`
- Branch: `delivery/run-323-cijfers-bijwerken-standaardprovider` (bronbranch `main`)
- Gecontroleerde versie van de geaccepteerde release: inhoud `c77c66482e47`, spec `6b667d045d1a`

#### Release

- Releasecommit: `53cb497a5ba6`
- Mergecommit: `0adefaa3e3c6`
- Gedeployde commit: `0adefaa3e3c6`
- Back-upverwijzing: `[pad weggelaten] (hostpad van de Docker Engine)`
- Eerdere releases, afwijzingen en terugdraaiingen in deze run: geen

#### Controles

- Testdienst gedraaid: `sh scripts/check.sh`, `tests/test_document_volledig_verwijderen_integration.py`, `tests/test_documentcijfers_integration.py`
- Testdienst hergebruikt van item #6000 (basis `6abf5c9c48da`): `tests/test_aanbevelingsopdracht_integration.py`, `tests/test_boekjaren_integration.py`, `tests/test_onderbouwing_integration.py`, `tests/test_waarneming_integration.py`, `sh scripts/verify-f2.6.sh`
- Opdracht `sh scripts/check.sh 6abf5c9c48da7c9b98a1b5dbbbfca265855d5cc5`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `c77c66482e47`, spec `6b667d045d1a`
- Opdracht `docker compose run --build --rm test pytest -m integration -n auto -p no:cacheprovider tests/test_document_volledig_verwijderen_integration.py tests/test_documentcijfers_integration.py`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `c77c66482e47`, spec `6b667d045d1a`
- Eerdere controlerondes: 1

#### Reviews

- Reviewronde 1: rol `Bugfix: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel FAIL, score 8, gecontroleerde versie inhoud `702b569543d6`, spec `6b667d045d1a`, bevindingen: 1
  - hoog: Bij 'AIMM\_AI\_PROVIDER=onbekend' moet de test aantonen dat er geen run is aangemaakt, maar 'reader.requests' volgt alleen de testlezer en 'outdated\_figure\_documents()' telt alleen actuele runs op 'gereed' mee, waardoor de test slaagt als 'cli.main' een run op 'bezig' of 'mislukt' opslaat en daarna m…
  - Tegelijk met de controles (item #6000): controles green in 58 s, review in 53 s
- Reviewronde 2: rol `Bugfix: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel PASS, score 10, gecontroleerde versie inhoud `c77c66482e47`, spec `6b667d045d1a`, bevindingen: geen bevindingen
  - Tegelijk met de controles (item #6007): controles green in 28 s, review in 39 s

#### Acceptatieproeven

- Versie `53cb497a5ba6`: ONVOLLEDIG

#### Eigenaarsbesluiten

- 2026-12-05 01:00:06: release geaccepteerd

Onveilig detail, zoals een geheime waarde of een absoluut lokaal pad, is weggelaten.
