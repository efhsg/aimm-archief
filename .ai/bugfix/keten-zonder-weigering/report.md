# Keten zonder weigering: rapport meldt in plaats van weigeren, één proef over vier aandelen

**Status:** open
**Methode met bron:** Geen rekenwerk. Het rapport toont de analyse; opmaak bepaalt nooit of er een oordeel is
([principes](../../../CLAUDE.md#principes): geen knellende poorten, een stap meldt wat ontbreekt en gaat door).
**Doel:** Erwin krijgt voor elk aandeel met een analyse een rapport. De keten van halen tot rapport wordt in één
proef over vier soorten aandelen getoetst, zodat alle resterende weigeringen in één lijst staan in plaats van één per
handmatige controleronde.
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
   door op een vervolgpagina zoals de verantwoording al doet, of wordt ingekort met "…". Labels die elkaar overlappen,
   worden ingekort. Elke inkorting komt als waarschuwing in het API-log met pagina en vak. De opmaakweigeringen
   hierboven vervallen.
2. **Getallen blijven heel.** Een bedrag, percentage, multiple of datum wordt nooit ingekort; alleen het label of de
   tekst ernaast. Past een getal op de minimale lettergrootte niet in zijn vak, dan krijgt het de ruimte van zijn label.
3. **Eén ketenproef over vier aandelen.** Het nieuwe script `scripts/verify-keten-zonder-weigering-live.sh` maakt in
   een leeg wegwerpproject Lululemon (LULU.US, SEC), ASML (ASML.AS, ESEF), Ahold (AD.AS, ESEF, kwartaal) en Air
   Liquide (AI.PA, halfjaar) aan, importeert, maakt per aandeel een snapshot, laat de agent een eerste analyse
   opstellen en vraagt het rapport op. Het logt per aandeel één blok: opening (datum en bron), aantal meldingen van
   het snapshot, status van de analyse, volgmoment, rapport ja of nee met de 409-tekst, en de ingekorte vakken. Een
   weigering of fout bij één aandeel stopt de andere niet; aan het eind staat één samenvattende lijst van alle
   weigeringen. Die lijst is de invoer voor één vervolgbugfix.
4. **Wat Erwin daarna ziet:** op aimm-dev geeft Lululemon nr. 1 → **Rapport maken** een PDF. In het proeflog staan
   vier blokken en één lijst met alle resterende weigeringen.

## Acceptatie

`sh scripts/verify-keten-zonder-weigering-live.sh --acceptatie` doorloopt de vier aandelen en schrijft
`artifacts/acceptatie/verify-keten-zonder-weigering-live.log`; de proef slaagt als elk aandeel met een analyse een PDF
heeft en de log de samenvattende lijst bevat, ook als die lijst andere weigeringen dan opmaak noemt.
- Tests in de bestaande rapporttests, per regel één normaal en één faalgeval:
  - **Regel 1:** de Lululemon-staaflabels uit nr. 1 geven een PDF met een label op "…" en een waarschuwing; een label
    dat past, blijft ongewijzigd.
  - **Regel 2:** een te lang getal wordt niet ingekort; zijn label wel.
- `sh scripts/check.sh` slaagt, net als de integratietests die `sh scripts/verify-select.sh main` noemt.
- **Eigenaar:** Erwin opent het log en de PDF van Lululemon uit de proef en ziet een volledige voorpagina met de
  ingekorte staaflabels en de volledige scenarionamen in de scenariotabel.

## Beschermde invarianten

- Een rapport dat nu past, verandert niet.
- Weigeringen om ontbrekende of ongeldige invoer (`report/__init__.py`, `report/validate.py`, `report/text.py`)
  blijven zoals nu; de ketenproef toont ze in haar lijst.
- Geen getal in het rapport verandert.

## Buiten deze opdracht

- **Weigeringen om invoer en eventuele weigeringen elders in de keten** die de proef vindt: één vervolgbugfix op basis
  van de lijst.
- **Halfjaarritme** in het volgmoment en de TTM: alleen als de Air Liquide-regel in de proef een fout toont. NN Group
  is geen goed proefgeval: als verzekeraar valt het buiten de modelvorm.
