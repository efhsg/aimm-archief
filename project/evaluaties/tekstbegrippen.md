# Tekstbegrippen voor de analyse (documentketen stap 4)

**Status:** besloten, 11 december 2026, na review; uitvoering in spec 4a.
**Besluit waarop dit bouwt:** [documentketen B4, route A](documentketen.md#besluiten): wat de analyse uit tekst
nodig heeft, wordt een catalogusbegrip met citaat in het snapshot; `aanbevelingspassages` (tot 300.000 tekens), de
300.000-grens en de extra zoekbeurt in het advies vervallen.
**Vraag:** welke tekstbegrippen heeft het kwaliteits- en prijsoordeel nodig, en welke kunnen later?

## Waarom nu

De analyse krijgt naast het snapshot een stapel passages uit de documenten (`evidence/api.py:2450`). Het model haalt
daar zelf uit wat het nodig vindt. Niemand bevestigt die keuze, en Bevestiging toont het niet. Gevolg bij ASML (11
december): Basis rekent jaar 1 met 5% omzetgroei, terwijl de onderneming €43–45 mrd voor 2026 verwacht en de omzet over
de laatste twaalf maanden 22,5% groeide. De verwachting van het bedrijf stond alleen in een passage, niet als anker.

## Wat de analyses nu uit tekst halen

Laatste run per aandeel op aimm-dev, redenen bij de aannames die naar een document verwijzen:

| Aandeel | Redenen | Met documentverwijzing | Bron vooral |
|---|---:|---:|---|
| Apple | 74 | 67 | 10-K 2026 |
| Alphabet | 65 | 55 | 10-Q Q3 2026 |
| Ahold | 34 | 9 | ValueTrust (marktgegevens, al begrippen) |
| Lululemon | 73 | 3 | vrijwel alleen het snapshot; redenen dun |

Per soort aanname:

| Waarvoor | Voorbeeld | Aanname |
|---|---|---|
| Verwachting van het bedrijf | ASML omzetverwachting 2026; capex- en capaciteitsplannen (Alphabet) | groei jaar 1, investeringen, marge |
| Risico’s | Apple: tarieven, componenttekorten, regelgeving (10-K p. 16–18) | kansen, stresspad, kₑ in de eindwaarde |
| Kapitaalbeleid | Apple: kwartaaldividend $0,27, inkoop (p. 28, 36); kasbuffer | uitkering, dividendvloer, kasbuffer, inkoop |
| Financiering | Apple: commercial paper 3,80% (p. 48) | schuldrentevoet |
| Bedrijfsprofiel | diensten tegenover hardware, segmenten | groeipaden; later het kwaliteitsoordeel |

## Voorstel

Drie begrippen nu, elk met citaat (letterlijke tekst en vindplaats) en publicatiedatum, bron D (document):

1. **Guidance** (bestaat, `guidance`): maatstaf, definitie van de onderneming, doelperiode, waarde of bandbreedte;
   laatste en vorige versie. Breed: omzet, marge én capex of capaciteit. Gebruik: anker ‘verwachting bedrijf’ bij groei,
   marge en investeringen.
2. **Kapitaalbeleid** (verbreding van `dividend_inkoopbeleid`, nu eenheid `fractie`): uitkeringsbeleid (bandbreedte of
   dividend per aandeel), inkoopprogramma (bedrag, looptijd), norm voor kas of schuld. Gebruik: uitkering, dividendvloer,
   kasbuffer, inkoop.
3. **Belangrijkste risico’s** (nieuw): de drie tot vijf risico’s die de onderneming zelf het zwaarst noemt. Gebruik:
   anker bij kansen en stresspad.

Later, met het kwaliteitsoordeel uit het [herontwerp](../price_quality_analysis/herontwerp_kwaliteit_prijs.md):
**bedrijfsprofiel** (klanten, segmenten, concurrentie) en **financieringsvoorwaarden** (rente, looptijden).

## Regels die elk tekstbegrip nodig heeft

- **Wat telt:** de laatste publicatie vóór de peildatum; bij guidance ook de vorige versie.
- **Eén bron zonder keuze:** een tekstbegrip heeft geen tweede bron; de controle is het letterlijke citaat
  (documentketen, ‘Gevolgen en risico’s’). Nu telt één bron zonder keuze niet.
- **Verzamelen vóór het snapshot:** de cijferrun leest ze, nooit de analyse.

## Open vragen voor de review

1. Dekken deze drie wat het kwaliteits- en prijsoordeel draagt? Wat mist, wat kan weg?
2. Kan AIMM ze voor elk aandeel leveren, EU (ESEF-jaarverslag, halfjaar- en kwartaalbericht) en VS (10-K Item 1A en 7,
   10-Q), met publicatiedatum?
3. Is ‘drie tot vijf risico’s’ toetsbaar, of moet het begrip anders worden afgebakend?
4. Wat verliest de analyse als de passages verdwijnen en alleen deze drie overblijven?

## Uitkomst review (11 december 2026)

Overgenomen: risico’s worden de eigen samenvatting van de onderneming, alleen uit het jaarverslag (‘de zwaarste’ is
niet toetsbaar); guidance met middellange-termijndoelen, zonder vorige versie; financieringsvoorwaarden vervallen (de
basislijn rekent de schuldrentevoet al); alle drie als letterlijk citaat zonder velden; één citaat telt zonder keuze;
het document met de laatste verslagperiode telt; geen publicatiedatum.

Niet gedaan: consensus als anker. EODHD levert haar ook voor EU-aandelen (ASML 2026 € 44,4 mrd, 36 analisten), maar
guidance geeft hetzelfde anker en Erwins besluit van 4 december houdt consensus in Analistenvisie, buiten de analyse.
