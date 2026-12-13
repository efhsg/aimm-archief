# Dataset voor elk aandeel: fundamentals van de hoofdnotering en brutoschuld uit het jaarverslag

**Status:** open
**Methode met bron:** geen rekenwerk. De fundamentals horen bij de uitgevende onderneming, niet bij een notering;
EODHD noemt per notering de hoofdnotering in `General.PrimaryTicker`. Brutoschuld volgt dezelfde bronvolgorde als
de andere verplichte begrippen (besluit D2: ESEF > SEC > document > EODHD).
**Doel:** elk aandeel binnen de modelvorm krijgt de verplichte begrippen uit de beste beschikbare bron, ongeacht via
welke notering Erwin het inricht en ongeacht of EODHD de brutoschuld levert.
**Vereiste kwaliteit:** de [principes](../../../CLAUDE.md#principes),
[codestandaard](../../../.claude/rules/coding-standards.md) en [testing.md](../../../.claude/rules/testing.md).
Hergebruik de bestaande fundamentals-import (`evidence/api.py`, `ProviderRequest` met `v1.1/fundamentals/{code}`), de
catalogusbron `"E→D"` en de documentvraag van cijfers lezen. Geen nieuw begrip, geen nieuwe bron, geen migratie.
**Vastgelegd:** 13 december 2026, datadekkingsanalyse van de zeven aandelen op aimm-dev en
[proefset](../../../project/evaluaties/proefset.md) (U8).

## Symptoom

- Novo Nordisk (`56786708`, aimm-dev) staat ingericht op de Londense notering 0QIU.IL en heeft geen snapshot.
  Bevestiging meldt voor 2025 vier ontbrekende verplichte begrippen: `afschrijvingen_amortisatie`,
  `aandelengebaseerde_beloning`, `leasebetalingen` en `bruto_schuld_totaal`, en "3 afgesloten boekjaarperioden, nodig
  5".
- EODHD levert voor 0QIU.IL geen afschrijvingen, geen schuld en geen omzet vóór 2022. Voor NOVO-B.CO, de
  `PrimaryTicker` die 0QIU.IL zelf noemt, levert EODHD 2020–2025 volledig, met afschrijvingen 2025 14.666 mln DKK en
  `shortLongTermDebtTotal` 2025 130.958 mln DKK (opgevraagd 13 december 2026).

## Oorzaak

1. De fundamentals-import vraagt `v1.1/fundamentals/{code}` met de code van de gekozen notering. Een tweede notering
   heeft bij EODHD vaak alleen een deel van de jaarcijfers.
2. `bruto_schuld_totaal` heeft in `evidence/catalog.py` (rond regel 387) als enige verplichte begrip de bron `"E"`.
   Cijfers lezen vraagt het daardoor nooit aan een document. Ontbreekt het in EODHD en lukt de ESEF-delenroute niet,
   dan weigert `analytics/marktinvoer.py` de analyse met "bruto_schuld_totaal ontbreekt voor het laatste afgesloten
   boekjaar".

## Gewenst gedrag

1. **Fundamentals van de hoofdnotering.** Noemt de fundamentals-levering van een notering in `General.PrimaryTicker`
   een andere code, dan haalt de import de fundamentals bij die code en gebruikt ze voor het aandeel. Koersen,
   dividend en splitsingen blijven van de gekozen notering. De import legt beide codes vast; Bevestiging en de
   activiteit melden "fundamentals van hoofdnotering <code>". Lukt de opvraging bij de hoofdnotering niet, dan blijft
   de levering van de eigen code staan, met die melding.
2. **Brutoschuld uit het jaarverslag.** `bruto_schuld_totaal` krijgt de bron `"E→D"`, zoals de andere balansposten.
   Ontbreekt een gestructureerde waarde, dan vraagt cijfers lezen het aan het jaarverslag. De ESEF-delenroute en de
   bronvolgorde blijven gelijk; een document dat afwijkt van EODHD wordt een melding volgens D2.
3. **Wat Erwin daarna ziet:** bij Novo Nordisk op aimm-dev toont Bevestiging na een nieuwe import de vier begrippen
   en vijf boekjaren, met de melding over de hoofdnotering, en kan hij een snapshot en analyse maken.

## Acceptatie

`sh scripts/verify-dataset-voor-elk-aandeel-live.sh --acceptatie` richt Novo Nordisk in op 0QIU.IL en importeert.
De proef slaagt als de fundamentals-import NOVO-B.CO als code vastlegt, Bevestiging voor 2025 de vier begrippen niet
als ontbrekend meldt, er minstens vijf afgesloten boekjaren zijn en het snapshot alle verplichte begrippen heeft.
- Tests, per regel één normaal en één faalgeval:
  - **Regel 1:** een levering met een andere `PrimaryTicker` geeft een tweede opvraging bij die code; een levering
    waarin `PrimaryTicker` de eigen code is, geeft er geen.
  - **Regel 2:** zonder EODHD- en ESEF-waarde vraagt cijfers lezen `bruto_schuld_totaal` aan het document; met een
    EODHD-waarde telt die zoals nu.
- `sh scripts/check.sh` slaagt, net als de integratietests die `sh scripts/verify-select.sh main` noemt.

## Beschermde invarianten

- Een aandeel dat al op zijn hoofdnotering staat, doet precies dezelfde opvragingen als nu.
- Bestaande snapshots, waarnemingen en analyses veranderen niet.
- De SEC-koppeling via de CIK uit de fundamentals blijft werken; de CIK komt uit de gebruikte levering.

## Buiten deze opdracht

- **De keuze van de notering bij het inrichten:** de zoekresultaten zetten de primaire notering al voorop; met regel 1
  doet de keuze er voor de fundamentals niet meer toe.
- **Oorzaken uit de ketenproef over de proefset** (run 519): eigen opdrachten zodra het verslag er is.
