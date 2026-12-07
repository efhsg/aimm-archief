# Breedteproef Europa — drie aandelen buiten ASML en Ahold

Uitgevoerd op 7 december 2026 door Claude Code (Claude Opus 5.5), op verzoek van Erwin ("Eerst breedteproef"). Code:
`main` op `36fddbc0`. Omgeving: een wegwerpproject op `pma-agent` met een lege database, echte EODHD-, ESEF- en
documentbronnen, en Codex voor zoeken, cijfers lezen en de eerste analyse. Na afloop opgeruimd; aimm-dev is niet
aangeraakt.

**Uitkomst:** geen van de drie aandelen komt tot een eerste analyse. Elke blokkade is generiek: ze raakt elk aandeel
met dezelfde eigenschap, niet alleen deze drie.

## Aandelen en route

| Aandeel | Waarin het verschilt van ASML en Ahold | Notering |
|---|---|---|
| Novo Nordisk | Denemarken, DKK, farmacie, ook kwartaalfilings in ESEF | NOVO-B.CO |
| Diageo | Verenigd Koninkrijk, boekjaar tot 30 juni, rapporteert sinds kort in USD, koers in pence | DGE.LSE |
| Air Liquide | Frankrijk, rapporteert per halfjaar, Franse uitgever | AI.PA |

Route, via de API zoals de UI haar gebruikt: aandeel aanmaken uit de zoekresultaten, rapportage-identiteit bij het
register, EODHD (koersen, dividend, splitsingen, fundamentals) en ESEF importeren, marktimport, Rapportages zoeken
(ophalen, uitlezen, cijfers lezen), snapshot op 7 december 2026 en de eerste analyse met horizon 5.

## Per stap

| Stap | Novo Nordisk | Diageo | Air Liquide |
|---|---|---|---|
| Aanmaken en rapportage-identiteit | werkt | werkt (ook VK) | werkt |
| EODHD en ESEF importeren | werkt; 4 filings, waarvan 3 tussentijds | werkt; 5 jaarfilings | werkt; laatste filing boekjaar 2024 |
| Boekjaren | 2023–2025 | 7, maar gelabeld met het beginjaar | 2020–2024; 2025 ontbreekt |
| Marktimport | **deels mislukt**: "Rekenvaluta onbekend" | werkt | werkt |
| Rapportages zoeken | 11 documenten, waaronder SEC-filings | 9 documenten | 12 documenten, twee in het Italiaans |
| Cijfers lezen | 317 aangenomen, 145 afgewezen | 57 aangenomen, 447 afgewezen | 20 aangenomen, 108 afgewezen |
| Snapshot: verplicht bruikbaar | **2 van 23** | 20 van 23 | 19 van 23 |
| Eerste analyse | **mislukt**: "Wisselkoers ontbreekt" | **mislukt**: aandelen_uitstaand ontbreekt | **mislukt**: aandelen_uitstaand ontbreekt |

## Bevindingen, op gewicht

### Blokkerend: geen analyse mogelijk

1. **Rekenvaluta uit een tussentijdse filing.** `Evidence._calculation` neemt de nieuwste ESEF-filing, ook een
   halfjaar- of kwartaalbericht. Bij Novo Nordisk is dat juni 2026; daar is geen jaarresultaat, dus de rekenvaluta is
   onbekend en telt geen enkel bedrag. Raakt elk aandeel dat tussentijds in ESEF rapporteert.
2. **Geen aandelenstand bij halfjaarrapporteerders.** Diageo en Air Liquide hebben geen kwartaalstand binnen 120
   dagen vóór de peildatum: EODHD heeft voor hen alleen standen op 30 juni en 31 december. De weigering van de eerste
   analyse noemde ten onrechte het laatste afgesloten boekjaar. Raakt de meeste Britse en Franse aandelen. Dit stond
   al als open punt uit de breedteproef van 5 december (spec 41, Buiten deze opdracht).
3. **Boekjaren lopen achter op ESEF.** filings.xbrl.org heeft voor Air Liquide geen filing over 2025, terwijl het
   Universal Registration Document 2025 wel werd opgehaald. Tijdens de proef kwamen boekjaren alleen uit ESEF.
   Daardoor was 2024 het laatste boekjaar en liep de analyse een jaar achter. Dit raakt elk aandeel waarvan het
   register achterloopt.

### Onjuiste of botsende waarden

4. **Omzet inclusief accijns.** Diageo tagt `ifrs-full:Revenue` als omzet inclusief accijns (27,8 mld USD); het
   jaarverslag geeft netto-omzet 19,6 mld. AIMM toont een conflict. Raakt drank, tabak en brandstof.
5. **Valuta als woord.** De valutacontrole van cijfers lezen herkent "EUR" en "€", niet "in millions of euros". Bij
   Air Liquide gaf dat 83 afwijzingen. Raakt elk verslag dat de valuta voluit schrijft.
6. **Boekjaarlabel.** Het boekjaar van Diageo tot 30 juni 2026 heet in AIMM "2025"; Diageo noemt het fiscal 2026. Ook
   de kwartalen volgen dat label. Raakt elk boekjaar dat niet op 31 december eindigt, ook in de VS.
7. **Novo Nordisk:** conflicten op capex 2025 (ESEF 60,1 mld, document 90,1 mld DKK) en handelsvorderingen. Oorzaak
   niet nagekeken.

### Kosten zonder baat

8. **Segmentcijfers:** 435 van de 700 afwijzingen, meestal "meer dan één waarde voor dit begrip en deze periode".
   Geen berekening leest het begrip; de [bugfix begrippen voor het oordeel](../../.ai/bugfix/.archive/begrippen-voor-het-oordeel/report.md)
   haalt het uit de vraag.
9. **Kwartalen bij een halfjaarrapporteerder:** Rapportages zoeken haalde vier trading statements van Diageo op;
   cijfers lezen vond er niets in.
10. **Taal:** voor Air Liquide koos het model twee persberichten van it.airliquide.com.

## Wat werkte

- Inrichten en de rapportage-identiteit, ook voor een Brits aandeel.
- De overstap van Diageo naar USD: AIMM rekent in USD, met de koers in pence.
- Rapportages zoeken vond voor alle drie de jaarverslagen; uitlezen lukte voor elke PDF en SEC-HTML.
- De HTML-filings van Novo Nordisk bij de SEC gaven 900 tot 1.400 passages per bericht: hetzelfde snipperpatroon als
  bij ASML. De voorbewerking uit het [voorstel documentketen](documentketen.md) is dus breder nodig.

## Niet getoetst

De historische K/W en de rest van de analyse: geen aandeel kwam zo ver. PDF-meting voor de documentketen: niet
gedaan.

## Aanbevolen volgorde

1. **Rekenvaluta alleen uit een jaarfiling** (bevinding 1); klein en generiek.
2. **Aandelenstand bij halfjaarrapporteerders** (bevinding 2).
3. **Boekjaren en rekenvaluta als ESEF ontbreekt of achterloopt** (bevinding 3): breidt het bestaande todo-punt
   "Boekjaren en rekenvaluta zonder rapportagebron" uit.
4. **Valuta als woord** en **omzet zonder accijns** (bevindingen 4 en 5).
5. **Boekjaarlabel** (bevinding 6), samen met de spec SEC-XBRL.
6. Daarna de bugfix begrippen voor het oordeel en een tweede proef op dezelfde drie aandelen.
