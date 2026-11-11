# Besluitnotitie: ESEF leidend, bevestiging zonder handwerk

**Status:** voorstel van 10 november 2026; richting voor punten 1, 2, 5 en 6 vastgesteld
in de strategische intake van 11 november. De onderstaande oorspronkelijke voorstellen
zijn historisch; de afbakening en besluiten hieronder gaan voor. De
[canonical-validatie](../../../project/aimm_canonical_validatie.md#4-voorgestelde-eigen-getypeerde-structuur)
bevat de aangepaste besluiten 8 en 9.
**Aanleiding:** de acceptatieproef van run 116 ([bevestiging in het dossier](../.archive/f2-9-dossier-bevestiging/spec.md))
en twee uitspraken van Erwin op 10 november: handmatig vullen door de gebruiker is niet
zinvol, en ESEF is altijd leidend boven EODHD.

## Vastgesteld op 11 november 2026

- ESEF telt automatisch en krijgt voorrang boven EODHD in nieuwe snapshots.
- Mislukte inhoudelijke controles blokkeren alleen afhankelijke berekeningen.
- Een onverklaard documentverschil blijft een conflict; de eigenaar gebruikt de bestaande correctieroute.
- Een geldige documentwaarde gelijk aan eenduidig ESEF, of een expliciete documentcorrectie,
  maakt die combinatie bruikbaar als een ESEF-controle faalt. De controle-uitkomst blijft bewaard.
- Bestaande keuzes en snapshots blijven behouden. De [spec](spec.md) werkt de beperkte stap uit.
- Besluiten 8/9 en het MVP leggen deze richting vóór implementatie vast. De software volgt later.
- Kalenderautomatisering en documentextractie vallen buiten deze stap. De bronregel voor
  automatische documentextractie zonder EODHD blijft onbeslist.

## Regel vóór dit besluit

- **Besluit 8:** een leveranciersbedrag telt pas na een aansluiting per begrip en periode:
  document, pagina of passage, en waarde.
- **Besluit 9:** ESEF is de primaire bron voor jaarcijfers. Een waarde is bevestigd als
  twee onafhankelijke bronsoorten gelijk zijn; een verschil is een conflict voor de eigenaar.
- **Snapshot** ([keuze en snapshot](../.archive/f2-9-keuze-snapshot/spec.md), keuzes 1 en 2):
  `bevestigd` telt vanzelf. Bij `één bron` is alleen een documentwaarde te kiezen; een
  waarde van alleen ESEF telt pas na een handmatige waarneming.

## Probleem

De bevestiging verschuift het werk naar de gebruiker. De acceptatieomgeving van run 116
toonde voor Ahold, met twee boekjaren, 80 combinaties: 38 `één bron` en 42 `ontbrekend`.

- Voor 2024 hebben 18 begrippen alleen een ESEF-waarde. Elk vraagt een handmatige
  waarneming met pagina en reden voordat het in een snapshot telt.
- 21 begrippen tagt ESEF niet, zoals `underlying_bedrijfsresultaat`, `segmentcijfers`,
  `afschrijvingen_amortisatie` en `leaseverplichtingen`. Ook die vragen handwerk.
- De kalender heeft 2 van de 5 benodigde boekjaren. Elk extra jaar brengt een vergelijkbare
  reeks handelingen.

Dat is overtypen uit een jaarverslag dat al als ESEF-filing is ingelezen. De MVP sluit een
spreadsheet- of formulierplatform uit.

## Waarom ESEF leidend kan zijn

- Het ESEF-bestand is het gedeponeerde jaarverslag; de PDF is een weergave daarvan.
- Besluit 8 ontstond door afwijkingen van EODHD, niet van ESEF.
- De ESEF-proef van 8 november (besluit 9): voor 2024 week EODHD vier keer af van het
  jaarverslag, ESEF geen keer.

Het resterende risico is een tagfout: verkeerde schaal, verkeerd teken of een tag met een
andere betekenis dan het begrip. Dat risico vraagt controles op de tag, geen overtypen per
waarde.

## Oorspronkelijk voorstel van 10 november

1. **Een ESEF-waarde telt zonder keuze.** De vindplaats is de filing, de tag en de periode,
   zoals de bronwaarde die nu al bewaart. Een ESEF-waarde gaat zonder handeling van de
   eigenaar in een snapshot.
2. **ESEF wint van EODHD.** Wijkt EODHD af van ESEF, dan telt ESEF. Het verschil is een
   melding in de bevestiging, geen conflict en geen keuze.
3. **EODHD alleen waar ESEF niets heeft:** kwartalen, historie vóór boekjaar 2021 en wat ESEF
   niet tagt. Daar blijft besluit 8 gelden, maar de tweede bron komt uit de
   documentextractie in plaats van van de gebruiker (punt 4).
4. **De documentextractie levert de documentwaarde.** Het systeem zoekt in de passages van
   het jaarverslag de waarde bij begrip en periode en legt die vast als waarneming met
   pagina. Een deterministische controle toetst dat het getal op die pagina staat. Is de
   waarde gelijk aan EODHD, dan is de combinatie `bevestigd`. Vindt de extractie niets, dan
   blijft de combinatie `ontbrekend`.
5. **Tagfouten vangen controles af, niet de gebruiker.** Rekenkundige verbanden binnen één
   filing (brutomarge is omzet min kostprijs, balanstotalen) en het bestaande mappingbesluit
   per begrip (zoals capex bij Ahold). Een mislukte controle wordt een melding bij het begrip.
6. **De bevestiging wordt een uitzonderingslijst.** Het dossier toont standaard alleen wat
   aandacht vraagt: een conflict tussen document en ESEF, een mislukte controle en een
   ontbrekende waarde die een concrete berekening blokkeert. Het volledige overzicht blijft
   bereikbaar.
7. **De kalender volgt ESEF.** `aimm kalender toon` stelt de boekjaren al voor uit de
   ESEF-selectie. De import van alle filings (Ahold: boekjaar 2021–2025) legt die
   boekjaren vast, tenzij de eigenaar al een periode met hetzelfde label vastlegde.

## Wat blijft

- Handmatige waarneming, keuze en intrekken uit run 116 blijven de correctieroute voor
  uitzonderingen.
- Een bestaande keuze en een gepubliceerd snapshot veranderen niet (MVP: een aanvulling
  verandert nooit stilzwijgend een oude uitkomst). De nieuwe regel geldt voor nieuwe
  snapshots.
- EODHD blijft de bron voor koersen, dividenden en splitsingen.

## Oorspronkelijke vragen en hun afhandeling

1. **Verschil tussen ESEF en een documentwaarde:** besloten als conflict onderzoeken.
2. **Documentextractie zonder EODHD:** niet besloten; buiten de beperkte spec gehouden.

## Vervolg

Eerst [ESEF leidend](spec.md), daarna [snapshots in het dossier](../f2-9-dossier-snapshot/spec.md).
De [todo](../../../project/aimm_todo.md) beheert de bouwvolgorde. De kern van
[bevestiging: contract](../f2-9-bevestiging-contract/spec.md) is al gebouwd in run 116;
de daar genoemde open controles blijven zichtbaar.

Punt 7 kan later een kleine kalender-spec krijgen. Punten 3/4 vragen een afzonderlijke
extractiespec; de koppeling van passagetekst aan begrip en periode bestaat nog niet.
Deze mogelijke vervolgstappen zijn geen nieuwe bouwopdracht.
