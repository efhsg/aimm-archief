# Bronnamen uit één lijst

**Status:** open
**Doel:** de eigenaar krijgt van elke analyse een rapport, ook als het snapshot SEC-waarden bevat. Nu weigert het
rapport van de Apple-analyse: "Geen rapport: Onvolledige of ongeldige invoer: veld 'sec' ontbreekt in de opgeslagen
run". Dat geldt voor elk Amerikaans aandeel met SEC-waarden (Apple, Fiserv, Nvidia).
**Vereiste kwaliteit:** de [principes](../../../CLAUDE.md#principes); KISS, YAGNI en DRY. Eén lijst met bronnamen bij
de eigenaar van `SourceKind` (Evidence); rapport en CLI gebruiken die. Geen nieuwe bron, geen nieuw scherm.
**Vastgelegd:** 8 december 2026, na de eerste Apple-analyse op aimm-dev (besluit Erwin: "Ja, schrijven").

## Symptoom

Analyse gemaakt voor Apple; het rapport toont "Geen rapport: Onvolledige of ongeldige invoer: veld 'sec' ontbreekt in
de opgeslagen run". De run is in orde.

## Oorzaak

Run 358 (SEC-feiten) voegde bronsoort `sec` toe aan `SourceKind` en aan `_SOURCE_NAMES` in
`backend/src/aimm/evidence/api.py`. Het rapport (`_oorsprong` in `application/rapport_schema.py`, r.233) en de CLI
(`_ORIGIN` en `_SOURCE_NAME` in `application/cli.py`, r.631–632) hebben eigen kopieën zonder `sec`. Bij een
snapshotwaarde met SEC-bron geeft het rapport een `KeyError`, die `rapport_pdf` meldt als "veld … ontbreekt in de
opgeslagen run".

## Gewenst gedrag

1. **Eén lijst.** `_SOURCE_NAMES` wordt een publieke, getypeerde constante naast `SourceKind` in
   `evidence/contracts.py` (bijvoorbeeld `SOURCE_NAMES`), met "SEC" voor `sec`. `evidence/api.py`,
   `_source_name` in `evidence/completeness.py`, het rapport en de CLI gebruiken die; hun eigen naamlijsten vervallen.
   Het rapport volgt de lijst ("document" in kleine letters).
2. **CLI.** `_ORIGIN` in `cli.py` krijgt een woord voor `sec` (bijvoorbeeld "10-K") en is getypeerd op
   `SourceKind`. `--bron` (`_source`, r.276) neemt ook `sec` aan, zoals Evidence een SEC-keuze al aanneemt.
3. **Rekenkern.** `analytics/broncontrole.py` importeert Evidence niet; `_BRONNAAM` krijgt alleen `"sec": "SEC"`.
4. **Wat Erwin daarna ziet:** het rapport van de bestaande Apple-analyse opent als PDF, met SEC als bron in de
   bronnenlijst. Een nieuwe analyse is niet nodig.

## Acceptatie

- `backend/tests/test_rapport.py`, één test:
  - normaal geval: een rapport uit de bestaande rapportfixture met één snapshotwaarde met bron `sec` slaagt en noemt
    "SEC" in de bronnen;
  - faalgeval: elke waarde van `get_args(SourceKind)` heeft een naam in `SOURCE_NAMES` en een woord in `_ORIGIN`
    van de CLI; een ontbrekende waarde laat de test falen.
- `sh scripts/check.sh` slaagt, net als de integratietests die `sh scripts/verify-select.sh main` noemt.
- Geen live-proef: het rapport leest alleen opgeslagen data en doet geen webrequest; de fixturetest dekt het gedrag,
  en een proefanalyse kost een AI-run zonder extra bewijs. Na de release opent Erwin het rapport van de bestaande
  Apple-analyse op aimm-dev.

## Beschermde invarianten

- Rapporten zonder SEC-waarden veranderen niet, behalve "Document" dat "document" wordt.
- De run en het snapshot veranderen niet; het rapport leest alleen.

## Buiten deze opdracht

- De algemene melding "veld … ontbreekt in de opgeslagen run" voor echte gaten in een run blijft.

## Reparatie

De lokale namenlijst in `Bronnen._oorsprong` kende `sec` niet. Daardoor ging de bronregistratie
mis met een `KeyError`, die `rapport_pdf` als een ontbrekend veld in de run meldde.

`SOURCE_NAMES` staat nu naast `SourceKind` en levert de bronnamen aan Evidence, het rapport en de
CLI. Het rapport toont `SEC` voor SEC-waarden en `document` voor documentwaarden. De CLI accepteert
`--bron sec` en gebruikt `10-K` als oorsprongswoord. De rekenkern toont `SEC` via `_BRONNAAM`.

`test_rapport_met_sec_en_volledige_bronnamen` geeft één snapshotwaarde uit de rapportfixture een
SEC-bron en controleert de bronnenlijst en de PDF. Dezelfde test controleert of elke `SourceKind`
een bronnaam en een oorsprongswoord heeft. Ruff, mypy en de importcontrole slaagden.
