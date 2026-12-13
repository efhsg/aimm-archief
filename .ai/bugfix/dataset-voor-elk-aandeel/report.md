# Dataset voor elk aandeel: fundamentals van de hoofdnotering en brutoschuld uit het jaarverslag

**Status:** open
**Methode met bron:** geen rekenwerk. De fundamentals horen bij de uitgevende onderneming, niet bij een notering;
EODHD noemt per notering de hoofdnotering in `General.PrimaryTicker`. Bij bronverschillen geldt besluit D2.
**Doel:** elk aandeel binnen de modelvorm krijgt de verplichte begrippen uit de beste beschikbare bron, ongeacht via
welke notering Erwin het inricht en ongeacht of EODHD de brutoschuld levert.
**Vereiste kwaliteit:** de [principes](../../../CLAUDE.md#principes),
[codestandaard](../../../.claude/rules/coding-standards.md) en [testing.md](../../../.claude/rules/testing.md).
Hergebruik de fundamentals-import (`evidence/api.py`, `ProviderRequest` met `v1.1/fundamentals/{code}`) en de
documentvraag van cijfers lezen. Geen nieuw begrip, geen nieuwe bron, geen migratie.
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

1. **Fundamentals van de hoofdnotering.** Bij een afwijkende `General.PrimaryTicker` legt de import beide codes
   vast en gebruikt hij de fundamentals van de hoofdnotering. Alleen bij succes melden Bevestiging
   en de activiteit "fundamentals van hoofdnotering <code>". Bij mislukking meldt de import de fout en blijft de
   actuele dataset staan (bij de eerste import die van de eigen code). Koersen, dividend en splitsingen blijven
   van de gekozen notering.
2. **Brutoschuld uit het jaarverslag.** Cijfers lezen vraagt `bruto_schuld_totaal` alleen aan het jaarverslag
   als geen gestructureerde waarde telt. De ESEF-delenroute blijft gelijk.
3. **Wat Erwin daarna ziet:** bij Novo Nordisk op aimm-dev toont Bevestiging na import en cijfers lezen de vier begrippen
   en vijf boekjaren, met de melding over de hoofdnotering, en kan hij een snapshot en analyse maken.

## Acceptatie

`sh scripts/verify-dataset-voor-elk-aandeel-live.sh --acceptatie` richt Novo Nordisk in op 0QIU.IL,
importeert EODHD en ESEF en leest het jaarverslag voor onder meer `leasebetalingen`.
De proef slaagt als de fundamentals-import NOVO-B.CO als code vastlegt, Bevestiging voor 2025 de vier begrippen niet
als ontbrekend meldt, er minstens vijf afgesloten boekjaren zijn en het snapshot alle verplichte begrippen heeft.
- Tests, per regel één normaal en één faalgeval:
  - **Regel 1:** een levering met een andere `PrimaryTicker` geeft een tweede opvraging bij die code; een levering
    waarin `PrimaryTicker` de eigen code is, geeft er geen.
  - **Regel 2:** zonder EODHD- en ESEF-waarde vraagt cijfers lezen `bruto_schuld_totaal` aan het document; met een
    EODHD-waarde telt die zoals nu.
- `sh scripts/check.sh` slaagt, net als de integratietests die `sh scripts/verify-select.sh main` noemt.

## Beschermde invarianten

- Op de hoofdnotering blijven alle opvragingen gelijk behalve de documentvraag uit regel 2.
- Cijfers lezen laat een geteld gestructureerd schuldtotaal ongemoeid (keuze 4). De afleiding zonder leases uit één EODHD-levering blijft werken (Ahold).
- Bestaande snapshots, waarnemingen en analyses veranderen niet.
- De SEC-koppeling via de CIK uit de fundamentals blijft werken; de CIK komt uit de gebruikte levering.

## Buiten deze opdracht

- **De keuze van de notering bij het inrichten:** de zoekresultaten zetten de primaire notering al voorop; met regel 1
  doet de keuze er voor de fundamentals niet meer toe.
- **Oorzaken uit de ketenproef over de proefset** (run 519): eigen opdrachten zodra het verslag er is.

## Reparatie

**Oorzaak.** Zoals in het rapport: `import_eodhd` vroeg de fundamentals alleen met de code van de
gekozen notering op, en `bruto_schuld_totaal` had in de catalogus bron `"E"`, waardoor
`open_requirements` het nooit aan een document vroeg.

**Wijziging.**

- Regel 1: `primary_listing_request` (`evidence/api.py`) leest `General.PrimaryTicker` uit een
  geslaagde fundamentals-levering en geeft bij een andere code hetzelfde request voor die code.
  `import_eodhd` vraagt die dan op (buiten de transactie) en legt die levering vast met de
  hoofdnotering als `provider_code` en de eigen code in de parameter `listing_code`
  (`PRIMARY_LISTING_OF`). Alleen bij de eerste import legt hij eerst ook de eigen levering vast,
  zodat een mislukte hoofdnotering de actuele dataset laat staan. Koersen, dividend en
  splitsingen veranderen niet. Bevestiging (`ConfirmationOverview.primary_listing`, API, één
  regel in het scherm en de CLI) en de activiteit (`ImportPoging.hoofdnotering`) melden
  "fundamentals van hoofdnotering <code>" alleen als de laatste geslaagde import die
  hoofdnotering had.
- Regel 2: `bruto_schuld_totaal` krijgt bron `"E→D"` (`CATALOG_VERSION` 27). `open_requirements`
  vraagt het dan alleen als geen bronwaarde telt. `single_source_requirements` neemt alleen
  perioden mee en geen stand, dus een geteld schuldtotaal blijft ongemoeid. De ESEF-delenroute en
  de afleiding zonder leases veranderen niet.
- Acceptatie: `scripts/verify-dataset-voor-elk-aandeel-live.sh` doorloopt Novo Nordisk op
  0QIU.IL met de stappen van de ketenproef (`proefset-proef.py`) en toetst daarna de vier punten
  uit Acceptatie.

**Bewijs.**

- `test_fundamentals_van_de_hoofdnotering` (`tests/test_evidence_integration.py`): een andere
  `PrimaryTicker` geeft een tweede opvraging, en die levering telt met beide codes; dezelfde code
  geeft er geen. Zonder de wijziging in `import_eodhd` faalt de test
  (`['VRZN.AS'] == ['VRZN.AS', 'VRZNP.CO']`).
- `test_bruto_schuld_totaal_alleen_zonder_getelde_bronwaarde_aan_het_document`
  (`tests/test_wachtende_begrippen.py`): zonder bronwaarde staat het jaareinde open, met een
  getelde EODHD-waarde niet. Met bron `"E"` faalt de test. De oude bewering dat bron E nooit open
  staat, gebruikt nu `contractverplichtingen`.
- Niet gedraaid: de live-proef (EODHD en Claude op aanvraag).

### Herstel R1-F2

**Geschonden regel.** De beschermde invariant "cijfers lezen laat een geteld gestructureerd
schuldtotaal ongemoeid". Met bron `"E→D"` liet `source_check_target` `bruto_schuld_totaal` door.
De broncontrole-opdracht vroeg een al geteld EODHD-totaal dan via `extra` aan het document, zonder
bruikbaarheidscontrole. Daarna kon een afwijkende documentwaarde volgens D2 voorrang krijgen.

**Wijziging.** `source_check_target` (`evidence/api.py`) geeft voor `bruto_schuld_totaal` geen
opdracht, zoals vóór de fix onder bron `"E"`. Het schuldtotaal gaat alleen nog via
`open_requirements` naar een document, dus alleen als geen bronwaarde telt. Een opdracht voor een
ander begrip blijft gelijk.

**Bewijs.** In `test_broncontrole_opdracht_leest_de_eerste_bronpost_na_ook_als_ze_bruikbaar_is`
(`tests/test_documentcijfers_integration.py`) staat een faalgeval bij het bestaande geval van
`liquide_middelen`: `source_check_target` voor `bruto_schuld_totaal` op het boekjaareinde geeft
geen vragen en geen documenten. Zonder de wijziging faalt de test, omdat er een vraag en een
document terugkomen.
