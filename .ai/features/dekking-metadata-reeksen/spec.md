# Identiteit, kalender en reeksen in de volledigheidscontrole

**Doel:** een snapshot van Ahold kan `volledig` worden. Nu blijft elk snapshot `onvolledig`,
omdat acht verplichte begrippen nooit een waarneming krijgen, hoewel AIMM de gegevens al bewaart.
**Vereiste kwaliteit:** elke toegevoegde waarde komt uit opgeslagen AIMM-gegevens, hoort bij de
juiste peildatum of periode en noemt haar herkomst. Ontbreekt een gegeven of is het te oud, dan
blijft de combinatie `ontbrekend`, met een reden die de volgende stap noemt.
**Aanleiding:** een alleen-lezen proef op `aimm-dev` (19 november 2026, `26ee2b3`, catalogusversie
12, peildatum 2026-11-19) gaf: V 244 van 270, V\* 2 van 70, O 99 van 160, uitkomst `onvolledig`.
Van de 26 ontbrekende V-combinaties zijn er 25 van deze acht begrippen, alle met "geen
waarneming". De 26e (`underlying_bedrijfsresultaat` 2021) is een gegevensgat: het Q4 2021-bericht
staat niet in het dossier. Op `aimm-dev` staan 3.840 slotkoersen van 2021-11-17 tot en met
2026-11-17, 40 dividenden vanaf 2016-04-21 (import vanaf 2016-01-01), 30 splitsingen
(1990–2016), 6 boekjaren en 24 kwartalen in de boekjaarkalender, en ESEF-filings voor 2020–2025.
**Sluit:** geen acceptatie-ID; voorwaarde voor "Ahold tot een snapshot".
**Status:** opgesteld op 19 november 2026.
**Cyclus:** [lus van PromptManager](../../../.claude/rules/workflow.md#lus-van-promptmanager).

## Keuzes

1. **Geen wijziging van catalogus of controleregels.** `check_completeness` beoordeelt tekst,
   datums en reeksen al (`_assess`, `_matches`, `_problems`); alleen de invoer ontbreekt.
   `CATALOG_VERSION` en `SOURCE_RULE` blijven gelijk.
2. **Alleen opgeslagen gegevens.** Het snapshot leest koersen, kapitaalhandelingen,
   boekjaarkalender en ESEF-waarnemingen uit Evidence. Identiteit en leverancierscode leest de
   use-case uit Securities en geeft ze als gewoon getypeerd object aan Evidence. Evidence leest
   geen tabellen van Securities.
3. **Een reeks dekt het opgevraagde bereik van haar import**, niet alleen de datums van de
   gebeurtenissen. Een dividendreeks die vanaf 2016-01-01 is opgevraagd, dekt 2016 ook als het
   eerste dividend in april valt. Een reeks zonder gebeurtenissen in een gedekt bereik is een
   geldige waarde: er waren geen splitsingen.
4. **Een stand op de peildatum mag iets ouder zijn.** De slotkoers telt als de laatste slotkoers
   op of vóór de peildatum ten hoogste 7 kalenderdagen oud is. De uitstaande aandelen tellen als
   de laatste EODHD-kwartaalstand op of vóór de peildatum ten hoogste 120 dagen oud is. Die
   stand telt automatisch (`leading`), zoals een EODHD-jaarwaarde zonder andere bron. Het
   snapshot bewaart de werkelijke datum.

## Resultaat

Een nieuw snapshot geeft de volledigheidscontrole deze waarnemingen erbij. Een bestaande
waarneming of keuze voor dezelfde combinatie gaat voor.

| Begrip | Waarde en periode | Bron |
|---|---|---|
| `identiteit` | Op de peildatum: naam, ISIN, beurs (MIC), ticker en noteringsvaluta van het effect, als tekst. | Securities, `handmatig` |
| `leverancierscode` | Op de peildatum: de geldige EODHD-identifier van de notering (bij Ahold `AD.AS`) met de begindatum van de geldigheid. Geen geldige identifier: geen waarneming. | Securities, `handmatig` |
| `boekjaarkalender` | Per vastgelegd boekjaar en kwartaal het aantal weken: (einde − begin + 1 dag) / 7, als decimaal. | Boekjaarkalender, `handmatig` |
| `rapportagevaluta_standaard` | Per boekjaar met een getelde ESEF-waarde van `netto_omzet`: de valuta daarvan en "IFRS", als tekst. | ESEF, `esef` |
| `slotkoers` | De reeks over 5 jaar tot de peildatum en de stand op de peildatum (keuze 4), in de valuta van de notering. | EODHD `eod`, `leverancier` |
| `aangepaste_slotkoers` (O) | Dezelfde reeks met `adjusted_close`. | EODHD `eod`, `leverancier` |
| `dividend_per_aandeel` | De reeks vanaf 2016-01-01 (keuze 3). | EODHD `div`, `leverancier` |
| `splitsingen_kapitaalhandelingen` | De reeks vanaf 2014-01-01 (keuze 3). | EODHD `splits`, `leverancier` |
| `aandelen_uitstaand` | Alleen de peildatum (keuze 4); de jaareinden tellen al. | EODHD `fundamentals`, `leading` |

- Een reekswaarde is een tekst die de reeks eenduidig aanwijst: levering, bereik en aantal
  waarden. Een reeks valt binnen één levering; de nieuwste levering die het hele bereik dekt,
  telt.
- Het snapshot bewaart per toegevoegde combinatie de herkomst: bron, levering of record, en bij
  een stand de werkelijke datum.
- Mist een gegeven, dan blijft de combinatie `ontbrekend` met een reden die de stap noemt,
  bijvoorbeeld "laatste slotkoers 2026-11-03, ouder dan 7 dagen: importeer koersen" of "geen
  dividendimport vanaf 2016-01-01: importeer dividenden".
- **Live-proef.** `scripts/verify-f2.9-live.sh` importeert voor `AD.AS` ook koersen (5 jaar tot
  de peildatum), dividenden vanaf 2016-01-01 en splitsingen, en controleert Meetbare
  acceptatie 7 op het eerste snapshot.

## Meetbare acceptatie

1. Een vastgelegd boekjaar van 2024-01-01 tot en met 2024-12-29 geeft `boekjaarkalender` 52
   weken; een kwartaal van 98 dagen geeft 14.
2. Slotkoersen tot en met 2026-11-17 geven bij peildatum 2026-11-19 een bruikbare `slotkoers` op
   de peildatum, met datum 2026-11-17. Bij peildatum 2026-11-25 blijft hij `ontbrekend`, met
   reden.
3. Een slotkoersreeks die pas 3 maanden na het begin van het vereiste bereik start, is
   `ongeldig` met de bestaande reden "reeks … dekt niet …".
4. Een dividendimport vanaf 2016-01-01 met het eerste dividend op 2016-04-21 geeft een bruikbare
   reeks vanaf 2016. Een splitsingenimport zonder gebeurtenissen na 2014 geeft een bruikbare
   reeks.
5. Een EODHD-kwartaalstand van 2026-09-30 geeft bij peildatum 2026-11-19 bruikbare
   `aandelen_uitstaand` op de peildatum; een stand van 121 dagen oud niet.
6. Een effect zonder geldige EODHD-identifier geeft `leverancierscode` `ontbrekend`. Een boekjaar
   zonder ESEF-omzet geeft `rapportagevaluta_standaard` `ontbrekend`.
7. Live bij Ahold, eerste snapshot van `verify-f2.9-live.sh` (peildatum 2026-03-31): de acht
   begrippen zijn `beschikbaar` voor alle combinaties die de vastgelegde kalender kent.
   `rapportagevaluta_standaard` 2025 is "EUR, IFRS", `boekjaarkalender` 2025 is 52 en
   `leverancierscode` begint met `AD.AS`.

## Beoordeelbare acceptatie

- Een geopend snapshot toont bij de nieuwe combinaties waarde en herkomst zonder ruwe ID's of
  ISO-tijdstempels ([ui.md](../../../.claude/rules/ui.md)).

## Beschermde invarianten

- Een snapshot verandert nooit; bestaande snapshots behouden hun uitkomst.
- Een handmatige waarneming of keuze gaat altijd voor een automatische waarde.
- Geen lees-, analyse- of snapshotpad doet een webrequest.
- Evidence leest geen tabellen van Securities; de rekenkern blijft vrij van database en netwerk.
- Een waarde van een andere periode of datum telt niet, behalve volgens keuze 4.

## Buiten deze opdracht

- `underlying_bedrijfsresultaat` 2021: Erwin voegt het Q4 2021-bericht toe aan het dossier op
  `aimm-dev` en laat de cijfers lezen.
- De telling "x van y waarden tellen" in Bevestiging; die gebruikt een eigen telling.
- V\*- en O-begrippen anders dan `aangepaste_slotkoers`.
- Koersen automatisch importeren bij het maken van een snapshot.

## Acceptatietest eigenaar

1. De agent draait `DOCKER_HOST=unix:///run/pma-docker/docker.sock sh scripts/verify-f2.9-live.sh`
   op de branchcode, met `EODHD_API_KEY` uit de `.env` van de worktree, in de achtergrond.
   Verwacht: exit 0 en de regels van Meetbare acceptatie 7. Het verslag noemt de duur, het aantal
   EODHD-requests en per begrip de status in het snapshot.
