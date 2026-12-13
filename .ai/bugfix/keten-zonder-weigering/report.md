# Keten zonder weigering: rapport meldt in plaats van weigeren, één proef over vier aandelen

**Status:** open
**Methode met bron:** Geen rekenwerk. Het rapport toont de analyse; opmaak bepaalt nooit of er een oordeel is
([principes](../../../CLAUDE.md#principes): geen knellende poorten, een stap meldt wat ontbreekt en gaat door).
**Doel:** Erwin krijgt voor elk aandeel met een analyse een rapport. De keten van halen tot rapport wordt in één
proef over vier soorten aandelen getoetst. Die toont per aandeel of de verplichte cijfers aanwezig en herleidbaar
zijn, en zet alle resterende weigeringen en tekorten in één lijst in plaats van één per handmatige controleronde.
**Vereiste kwaliteit:** de [principes](../../../CLAUDE.md#principes),
[codestandaard](../../../.claude/rules/coding-standards.md) en [testing.md](../../../.claude/rules/testing.md).
Hergebruik `fit_paragraph`, de bestaande vervolgpagina's van de verantwoording en de aanmaak- en importstappen van
[verify-kwartaal-uit-sec-10q-live.sh](../../../scripts/verify-kwartaal-uit-sec-10q-live.sh) en
[verify-aandelenstand-halfjaar-live.sh](../../../scripts/verify-aandelenstand-halfjaar-live.sh). Geen nieuw begrip,
geen nieuwe bron.
**Vastgelegd:** 13 december 2026, controle Lululemon ronde 4, M2 (`artifacts/controle/LULU-2026-12-12/verslag-ronde4.md`,
lokaal) en Erwins vraag om het probleem in één keer op te lossen.

## Symptoom

- `rapport.pdf` van Lululemon nr. 1 (`08e9bf6b`) geeft voor de derde keer 409 "Onvolledige of ongeldige invoer:
  Voorpagina: tekst te lang voor vast handoff-vak: staaflabels". De analyse is volledig; alleen een label past niet.
- Elke controleronde vindt één fout op één aandeel; elke fout kost een eigen lus.

## Oorzaak

- De rapportmodule weigert het hele rapport zodra één tekst niet in zijn vak past. `application/rapport.py:137` maakt
  van elke `ValueError` een `RapportGeweigerdError` (409). De opmaakweigeringen:
  - `report/cover.py`: `overflow` (regels 245, 616, 631, 870, 1078, 1093), lettergrootte onder `MIN_SIZE` (125) en
    tekst buiten de pagina (139);
  - `report/canvas.py`: 313, 349, 446, 474 en 516;
  - `report/audit.py`: 185, 627 en 635;
  - `report/price_quality.py:151` en `report/valuation.py:423`.
- Er is geen proef die de keten tot het rapport doorloopt voor andere aandelen dan Ahold.

## Gewenst gedrag

1. **Opmaak weigert nooit.** Tekst die niet in zijn vak past, krimpt tot de bestaande minimale lettergrootte; past
   hij dan nog niet, dan wordt hij ingekort en eindigt hij zichtbaar op "…". Inhoud die niet op een pagina past, loopt
   door op een vervolgpagina zoals de verantwoording al doet. De opmaakweigeringen hierboven vervallen.
2. **Getallen en prijsgrenzen blijven heel.** Een bedrag, percentage, multiple of datum en een grens- of zonelabel
   worden nooit ingekort. Past zo'n label op de minimale lettergrootte niet zonder overlap, dan vervalt eerst het
   bronnummer in het label (de bron blijft in de verantwoording); past het dan nog niet, dan wordt het volledig
   getekend met overlap.
3. **Elke aanpassing is zichtbaar in het rapport.** Elke inkorting, elk weggelaten bronnummer en elke overlap krijgt
   één regel in de verantwoording, "Opmaak: <pagina>, <vak>: <volledige tekst>", en een waarschuwing in het API-log.
   De lezer ziet zo wat de opmaak veranderde zonder het log.
4. **Eén ketenproef over vier aandelen.** Het nieuwe script `scripts/verify-keten-zonder-weigering-live.sh` maakt in
   een leeg wegwerpproject vier aandelen aan die samen de gangbare varianten dekken:

   | Aandeel | Code | Wat het toetst |
   |---|---|---|
   | Lululemon | LULU.US | VS, SEC, kwartaal, gebroken boekjaar |
   | ASML | ASML.AS | EU, ESEF, EUR |
   | Novo Nordisk | NOVO-B.CO | EU, ESEF, rapportagevaluta DKK |
   | Air Liquide | AI.PA | EU, halfjaar |

   Per aandeel importeert het, maakt een snapshot, laat de agent een eerste analyse opstellen en vraagt het rapport
   op. Het logt per aandeel één blok:
   - **Datadekking:** voor elk verplicht begrip uit `analytics/leesbehoefte.py` (`LEESBEHOEFTE`, `verplicht=True`) de
     gekozen bron, de periode en de status: aanwezig, ontbreekt, of wijkt meer dan 0,5% af van een andere bron (de
     bestaande meldingen van het snapshot);
   - opening (datum en bron), status van de analyse en volgmoment;
   - rapport ja of nee met de 409-tekst, en de opmaakregels uit de verantwoording.

   Een weigering of fout bij één aandeel stopt de andere niet. Aan het eind staat één lijst met alle weigeringen en
   alle verplichte begrippen die ontbreken of afwijken. Die lijst is de invoer voor één vervolgbugfix.
5. **Wat Erwin daarna ziet:** op aimm-dev geeft Lululemon nr. 1 → **Rapport maken** een PDF. In het proeflog staan
   vier blokken met datadekking en één lijst met alles wat het oordeel nog kan vertekenen.

## Acceptatie

`sh scripts/verify-keten-zonder-weigering-live.sh --acceptatie` doorloopt de vier aandelen en schrijft
`artifacts/acceptatie/verify-keten-zonder-weigering-live.log`; de proef slaagt als elk aandeel met een analyse en
geldige rapportinvoer een PDF heeft, elk blok de datadekking toont en de log de samenvattende lijst bevat, ook als
die lijst weigeringen om invoer of ontbrekende begrippen noemt.
- Tests in de bestaande rapporttests, per regel één normaal en één faalgeval:
  - **Regel 1:** een te lange tekst eindigt op "…"; een tekst die past, blijft ongewijzigd.
  - **Regel 2:** de Lululemon-staaflabels uit nr. 1 (getallen) geven een PDF met volledige getallen; een label dat
    past, behoudt zijn bronnummer.
  - **Regel 3:** elke opmaakaanpassing uit regel 1 en 2 staat als regel in de verantwoording; zonder aanpassing
    staat er geen.
- `sh scripts/check.sh` slaagt, net als de integratietests die `sh scripts/verify-select.sh main` noemt.
- **Eigenaar:** Erwin opent het log en de PDF van Lululemon uit de proef. Hij ziet een volledige voorpagina, de
  opmaakregels in de verantwoording en per aandeel de datadekking.

## Beschermde invarianten

- Een rapport dat nu past, verandert niet.
- Weigeringen om ontbrekende of ongeldige invoer (`report/__init__.py`, `report/validate.py`, `report/text.py`)
  blijven zoals nu; de ketenproef toont ze in haar lijst.
- Geen getal in het rapport verandert.

## Buiten deze opdracht

- **Weigeringen om invoer en eventuele weigeringen elders in de keten** die de proef vindt: één vervolgbugfix op basis
  van de lijst.
- **Halfjaarritme** in het volgmoment en de TTM: alleen als het Air Liquide-blok een fout toont.
- **Banken en verzekeraars** (zoals NN Group): die vallen buiten de modelvorm.
- **Ahold:** dat heeft een eigen ketenproef.
- **Verdere opmaakverfijning:** een "…" die geen oordeel verandert, blijft.
