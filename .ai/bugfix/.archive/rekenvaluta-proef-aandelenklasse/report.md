# Live-proef rekenvaluta: ongeldige aandelenklasse en een eis die verloopt

**Status:** open
**Doel:** de live-proef van de rekenvaluta draait door en bewijst met echte ESEF-filings dat de rekenvaluta uit de
jaarfiling komt, ook als er nieuwere tussentijdse filings zijn. De proef blijft geldig als het register verandert.
**Vereiste kwaliteit:** de [principes](../../../../CLAUDE.md#principes). Alleen het script verandert.
**Vastgelegd:** 7 december 2026, na run 341 (besluit Erwin: "Script herstellen"). Specreview 293: review 1
verwerkt.
**Git-basis bij onderzoek:** `c28f45b7`

## Symptoom

De acceptatieproef van run 341 (`artifacts/acceptatie/verify-rekenvaluta-uit-jaarfiling-live.log`, r. 387–393)
stopte bij het aanmaken van Novo Nordisk met HTTP 422. ESEF-import, snapshot en de controle op de rekenvaluta zijn niet
bereikt. De [bugfix rekenvaluta uit de jaarfiling](../rekenvaluta-uit-jaarfiling/report.md) is daardoor
alleen met synthetische data bewezen.

## Oorzaak

`scripts/verify-rekenvaluta-uit-jaarfiling-live.sh` (r. 34) stuurt `"share_class":"B"`. De API accepteert alleen
`SHARE_CLASSES` uit `backend/src/aimm/securities/contracts.py` ("Gewoon", "Preferent", "Klasse A", "Klasse B",
"Certificaat") en weigert een andere waarde met 422. De andere live-scripts sturen "Gewoon".

Daarnaast eist het script dat de nieuwste ESEF-filing van Novo Nordisk tussentijds is. Dat geldt nu (nieuwste filing: juni 2026),
maar niet meer zodra Novo de jaarfiling over 2026 indient; dan faalt de proef terwijl de code klopt.

## Gewenst gedrag

1. Het script stuurt `"share_class":"Klasse B"`: NOVO-B is een B-aandeel en "Klasse B" is een toegestane klasse.
2. "Nieuwste ESEF-filing tussentijds" wordt een vermelding in het log, geen eis: het script logt het periode-einde van
   de nieuwste filing en of die tussentijds is. De eisen blijven: rekenvaluta DKK met het label van het laatste
   boekjaar uit de kalender, en geen combinatie met "rekenvaluta onbekend".
3. De kop van het script beschrijft de eisen zo. Verder verandert er niets.

## Acceptatie

`sh scripts/verify-rekenvaluta-uit-jaarfiling-live.sh --acceptatie`
- Het log bevat "VERIFICATIE GESLAAGD", de twee eisen geslaagd (rekenvaluta DKK met het label van het laatste
  boekjaar, geen combinatie met "rekenvaluta onbekend") en de vermelding van de nieuwste filing, op dit moment
  tussentijds.
- **Wat Erwin daarna ziet:** in de acceptatieomgeving Novo Nordisk → Snapshots met "Rekenvaluta DKK · boekjaar 2025 ·
  ESEF". Op aimm-dev verandert niets.

## Beschermde invarianten

Backend, frontend, tests en de andere scripts blijven gelijk.

## Reparatie

**Oorzaak:** `scripts/verify-rekenvaluta-uit-jaarfiling-live.sh` stuurde `"share_class":"B"`, geen waarde uit
`SHARE_CLASSES`, dus de API weigerde het effect met 422. Daarnaast faalde de proef als de nieuwste ESEF-filing niet
tussentijds was, een eigenschap van het register en niet van de code.

**Wijziging (alleen het script):**
- `share_class` is nu `"Klasse B"`.
- De API-hulp logt `FILING|<periode-einde nieuwste filing>|tussentijds ja/nee` na `BOEKJAAR` en eist het niet meer;
  het script zegt `VERMELDING nieuwste ESEF-filing: <einde>, tussentijds ja/nee`. De eisen rekenvaluta DKK met het
  label van het laatste boekjaar en geen "rekenvaluta onbekend" blijven ongewijzigd.
- De kop en de stapnaam beschrijven de twee eisen en de vermelding.

**Bewijs:** geen nieuwe test (alleen het script verandert; de live-proef zelf is het bewijs). Gecontroleerd:
`sh -n` op het script, `py_compile` op de ingebedde Python-hulp, en de `sed`-extractie van de vermelding op een
voorbeeldregel. `shellcheck` is hier niet geïnstalleerd.

<!-- promptmanager-loop-run-trace run=342 -->
### Runspoor looprun #342

Dit runspoor vat het opgeslagen bewijs van looprun #342 in PromptManager samen. Het detailbewijs staat bij die run in PromptManager, met het runnummer als sleutel, voor zover bewaard en toegankelijk. Het spoor bevat geen controlelogs, prompts of streamuitvoer, bevat geen nieuw AI-oordeel en beoordeelt of wijzigt eerdere tekst in dit verslag niet.

#### Run

- Runnummer: 342
- Keten: `Bugfixlus`
- Branch: `delivery/run-342-rekenvaluta-proef-aandelenklasse` (bronbranch `main`)
- Gecontroleerde versie van de geaccepteerde release: inhoud `91d95765fa34`, spec `d7d18d548841`

#### Release

- Releasecommit: `1b7b2009c2cb`
- Mergecommit: `33e7e159be5c`
- Gedeployde commit: `33e7e159be5c`
- Back-upverwijzing: `[pad weggelaten] (hostpad van de Docker Engine)`
- Eerdere releases, afwijzingen en terugdraaiingen in deze run: geen

#### Controles

- Testdienst gedraaid: `sh scripts/check.sh`
- Opdracht `sh scripts/check.sh e0eb0766b96dcd61adc7e540632cd246ec920097`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `91d95765fa34`, spec `d7d18d548841`
- Eerdere controlerondes: 0

#### Reviews

- Reviewronde 1: rol `Bugfix: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel PASS, score 10, gecontroleerde versie inhoud `91d95765fa34`, spec `d7d18d548841`, bevindingen: geen bevindingen
  - Tegelijk met de controles (item #6331): controles green in 3 s, review in 75 s

#### Acceptatieproeven

- Versie `1b7b2009c2cb`: AKKOORD

#### Eigenaarsbesluiten

- 2026-12-07 16:54:46: release geaccepteerd

Onveilig detail, zoals een geheime waarde of een absoluut lokaal pad, is weggelaten.
