# Documenten alleen als laatste middel voor een verplicht gat

**Status:** open
**Doel:** documenten zoeken, downloaden, bewaren en lezen is duur en ingewikkeld. AIMM doet het alleen nog
als de analyse een verplicht gegeven mist dat ESEF, SEC en EODHD niet leveren. Niets meer, niets minder.
**Vereiste kwaliteit:** de [principes](../../../CLAUDE.md#principes), [codestandaard](../../../.claude/rules/coding-standards.md)
en [testing.md](../../../.claude/rules/testing.md). KISS en YAGNI: eerst weghalen. Eén definitie van "gat"
voor zoeken en lezen; geen nieuwe UI, provider, tabel of instelling.
**Methode met bron:** geen rekenwerk. De bronvolgorde ESEF > SEC > document > EODHD (besluit D2) en de
0,5%-regel (`_confirms`, `evidence/completeness.py:717`) blijven gelden voor waarden die er zijn.
**Vastgelegd:** 15 december 2026. Besluiten Erwin: documenten zijn het laatste middel; alleen verplichte
gegevens tellen; geen automatisch nalezen, ook niet bij EODHD; een EODHD-waarde is genoeg.

## Symptoom

- Een gat telt nu voor elke leesregel in `LEESBEHOEFTE` (`analytics/leesbehoefte.py:30`), ook de niet-
  verplichte: rentelasten, leaserente, de tussentijdse opening op de peildatum en de tekstbegrippen
  `guidance`, `kapitaalbeleid` en `hoofdrisicos`. `open_requirements` krijgt `GELEZEN`
  (`application/bootstrap.py:165`), alle begrippen.
- Elk toegevoegd jaarverslag of kwartaalbericht krijgt na de extractie een AI-beurt. `Evidence.figure_request`
  (`evidence/api.py:4278`) vraagt ook nalezen (`single_source_requirements`, `completeness.py:2565`),
  verouderde eigen waarden, kwartaalopeningen (`_opening_questions`) en altijd de tekstbegrippen
  (`_text_questions`).
- Rapporten zoeken vraagt met peildatum ook perioden zonder document (`search_labels`,
  `evidence/actualiteit.py:229`) en eerder gevraagde perioden (`with_open_periods`), los van een gat.

## Resultaat

1. **Gat.** Een gat is een verplichte leesregel (begrip en periode, `verplicht=True`) zonder bruikbare
   waarde. Een waarde uit ESEF, SEC of EODHD is bruikbaar, ook als ze uit één bron komt. Eén functie
   bepaalt de gaten; zoeken en lezen gebruiken haar allebei.
2. **Zoeken.** Rapporten zoeken vraagt alleen perioden met een gat; zonder gat eindigt het met "niets te
   zoeken". Het weegt de gestructureerde bronnen zoals ze op dat moment zijn opgeslagen.
3. **Lezen.** Een document krijgt alleen vragen voor de gaten in zijn perioden, plus wat de broncontrole
   vraagt (`extra`). Zonder vraag geen AI-beurt; het document blijft bewaard. Dat geldt voor elk document,
   ook een upload.
4. **Weghalen.** Nalezen, de lus voor verouderde eigen waarden, de kwartaalopeningsvragen, de automatische
   tekstvragen, `search_labels` en `with_open_periods` gaan weg met hun tests, voor zover ze alleen dit
   dienden. De broncontrole blijft.

**Wat Erwin daarna ziet:** bij een aandeel waarvan ESEF, SEC of EODHD de verplichte gegevens leveren, zoekt
en leest AIMM geen documenten. `aimm verbruik` toont minder `cijfers lezen` en `rapporten zoeken`. De
eerste analyse werkt zonder citaten uit tekstbegrippen.

## Meetbare acceptatie

Tests zonder database en zonder echte beurt, per regel één normaal en één faalgeval:

- **Gat:** een verplichte leesregel zonder bruikbare waarde is een gat; met alleen een EODHD-waarde of
  een niet-verplichte regel niet.
- **Zoeken:** een periode met een gat wordt gezocht; een periode zonder gat niet, ook niet met peildatum.
- **Lezen:** een document over een periode zonder gat geeft een vraag zonder combinaties en teksten, dus
  geen beurt; met één gat bevat de vraag alleen dat gat.
- `sh scripts/check.sh` slaagt, net als de integratietests die `sh scripts/verify-select.sh main` noemt.

## Beoordeelbare acceptatie

- Het verslag noemt per weggehaalde vraagsoort welke code en tests verdwenen en waarom het oordeel niet
  verandert.

## Beschermde invarianten

- Een verplicht gat wordt nog steeds gezocht en gelezen; een snapshot wordt niet vaker onvolledig.
- Bronvolgorde, 0,5%-regel, broncontrole en het vastleggen van het verbruik (`evidence.ai_turns`) blijven.
- Bestaande waarnemingen, citaten en snapshots blijven staan; alleen een volgende run volgt de nieuwe regel.
- Geen AI-beurt binnen een open transactie; geen extra beurt, poging of wachttijd.

## Acceptatietest eigenaar

Erwin opent in de acceptatieomgeving Documenten van een seedaandeel zonder verplicht gat en klikt
Documenten zoeken. Hij ziet "niets te zoeken" en `aimm verbruik` telt geen nieuwe beurt.
