# Documenten alleen zoeken en lezen voor een gat in de analyse

**Status:** open
**Doel:** AIMM zoekt en leest documenten alleen als de analyse daar gegevens uit nodig heeft. Een AI-beurt
die geen gat vult, vervalt. Dat spaart Erwins abonnementen zonder het kwaliteits- of prijsoordeel te raken.
**Vereiste kwaliteit:** de [principes](../../../CLAUDE.md#principes), [codestandaard](../../../.claude/rules/coding-standards.md)
en [testing.md](../../../.claude/rules/testing.md). Eén definitie van "gat" voor zoeken en lezen; geen nieuwe
UI, provider of tabel.
**Methode met bron:** geen rekenwerk. De bronvolgorde ESEF > SEC > document > EODHD (besluit D2) en de
0,5%-regel (`_confirms`, `evidence/completeness.py:717`) blijven gelden.
**Vastgelegd:** 15 december 2026; besluit Erwin: geen automatisch nalezen meer, ook niet bij EODHD.

## Symptoom

- Elk toegevoegd jaarverslag of kwartaalbericht krijgt na de extractie een AI-beurt, ook als de analyse
  niets mist. `Evidence.figure_request` (`evidence/api.py:4278`) vraagt naast de open combinaties:
  - **nalezen**: combinaties die al op ESEF, SEC of EODHD rusten (`single_source_requirements`,
    `completeness.py:2565`; spec [automatisch-nalezen](../../features/.archive/automatisch-nalezen/));
    een document zonder bekende periode krijgt ze allemaal;
  - **verouderde waarden** van dit document, ook als een andere bron de combinatie draagt;
  - **elk tekstbegrip** (`_text_questions`, `api.py:4410`), ook als een nieuwer document het levert.
- Rapporten zoeken met peildatum vraagt ook elke periode zonder document (`search_labels`,
  `evidence/actualiteit.py:229`) en elke eerder gevraagde periode (`with_open_periods`), ook als een
  gestructureerde bron die periode al dekt.

## Resultaat

1. **Eén definitie van een gat.** Een combinatie is een gat als ze zonder de eigen automatische waarden van
   het document open is (`open_requirements`), een ontbrekende kwartaalopening is (`_opening_questions`)
   of door de broncontrole wordt gevraagd (`extra`). Een tekstbegrip is een gat als het ontbreekt of als dit
   document nieuwer is dan het document dat het nu levert (documentketen 4a).
2. **Lezen.** `figure_request` vraagt alleen gaten. Nalezen en de aparte lus voor verouderde waarden
   vervallen: een verouderde waarde die de analyse nodig heeft, is zonder haar eigen waarde al open.
   Zonder gat geen AI-beurt; het document blijft bewaard en uitgelezen.
3. **Zoeken.** Rapporten zoeken vraagt precies de perioden met een gat volgens punt 1, ook een
   kwartaalopening. Een periode die ESEF, SEC of EODHD al dekt, wordt niet gezocht.
4. **Opruimen.** `single_source_requirements` en wat alleen nalezen of het zoeken zonder gat diende, gaan
   weg, met hun tests. De broncontrole blijft zoals ze is.

**Wat Erwin daarna ziet:** documenten zonder gat krijgen geen leesbeurt; `aimm verbruik` toont minder
`cijfers lezen`. Een EODHD-waarde houdt status `één bron`. Analyse, snapshot en oordeel zijn ongewijzigd
waar geen gat was.

## Meetbare acceptatie

Tests zonder database en zonder echte beurt, per regel één normaal en één faalgeval:

- **Lezen:** een document over een periode die ESEF, SEC of EODHD volledig dekt, geeft een vraag zonder
  combinaties en teksten en dus geen beurt. Met één open combinatie bevat de vraag alleen die combinatie.
- **Tekst:** een document dat nieuwer is dan de huidige bron van een tekstbegrip krijgt die vraag; een
  ouder document niet.
- **Zoeken:** een periode met een open combinatie of kwartaalopening wordt gezocht; een periode die alleen
  gestructureerde bronnen dekken niet.
- `sh scripts/check.sh` slaagt, net als de integratietests die `sh scripts/verify-select.sh main` noemt.

## Beoordeelbare acceptatie

- Het verslag noemt per weggehaalde vraagsoort waarom het oordeel niet verandert.
- Eén functie bepaalt de gaten; zoeken en lezen gebruiken haar allebei.

## Beschermde invarianten

- Een open combinatie wordt nog steeds gezocht en gelezen; de analyse mist niets wat ze nu krijgt.
- Bronvolgorde, 0,5%-regel, broncontrole en het vastleggen van het verbruik (`evidence.ai_turns`) blijven.
- Geen extra beurt, poging of wachttijd; geen AI-beurt binnen een open transactie.
- Bestaande waarnemingen en snapshots blijven staan; alleen een volgende run werkt met de nieuwe regel.

## Acceptatietest eigenaar

Erwin voegt in de acceptatieomgeving een jaarverslag toe van een seedaandeel waarvan die periode al gedekt
is. Activiteit toont het document zonder leesbeurt en `aimm verbruik` telt geen nieuwe `cijfers lezen`.
