# Keten zonder weigering: het rapport meldt opmaak in plaats van te weigeren

**Status:** open
**Methode met bron:** Geen rekenwerk. Het rapport toont de analyse; opmaak bepaalt nooit of er een oordeel is
([principes](../../../CLAUDE.md#principes): geen knellende poorten, een stap meldt wat ontbreekt en gaat door).
**Doel:** Erwin krijgt voor elk aandeel met een analyse een rapport; opmaak weigert nooit. De ketenproef over de
proefset is een eigen opdracht ([ketenproef-proefset](../../features/ketenproef-proefset/spec.md)).
**Vereiste kwaliteit:** de [principes](../../../CLAUDE.md#principes),
[codestandaard](../../../.claude/rules/coding-standards.md) en [testing.md](../../../.claude/rules/testing.md).
Hergebruik `fit_paragraph` en de bestaande vervolgpagina's van de verantwoording. Geen nieuw begrip, geen nieuwe
bron.
**Vastgelegd:** 13 december 2026, controle Lululemon ronde 4, M2 (`artifacts/controle/LULU-2026-12-12/verslag-ronde4.md`,
lokaal) en Erwins vraag om het probleem in één keer op te lossen.

## Symptoom

- `rapport.pdf` van Lululemon nr. 1 (`08e9bf6b`) geeft voor de derde keer 409 "Onvolledige of ongeldige invoer:
  Voorpagina: tekst te lang voor vast handoff-vak: staaflabels". De analyse is volledig; alleen een label past niet.

## Oorzaak

- Als tekst, labels of andere inhoud niet passen, kan `report/` het hele rapport weigeren.
  `application/rapport.py:149–150` vertaalt een `ReportError` uit `render` naar een `RapportGeweigerdError` (409).

## Gewenst gedrag

1. **Opmaak weigert nooit.** Tekst die niet in zijn vak past, krimpt tot de bestaande minimale lettergrootte; past
   hij dan nog niet, dan wordt hij ingekort en eindigt hij zichtbaar op "…". Inhoud die niet op een pagina past, loopt
   door op een vervolgpagina zoals de verantwoording al doet. Dit geldt voor heel `report/`.
2. **Getallen en prijsgrenzen blijven heel.** Een bedrag, percentage, multiple of datum en een grens- of zonelabel
   worden nooit ingekort. Past zo'n label op de minimale lettergrootte niet zonder overlap, dan vervalt eerst het
   bronnummer in het label (de bron blijft in de verantwoording); past het dan nog niet, dan wordt het volledig
   getekend met overlap.
3. **Elke aanpassing is zichtbaar in het rapport.** Elke inkorting, elk weggelaten bronnummer en elke overlap in de
   uiteindelijke PDF krijgt één regel in de verantwoording, "Opmaak: <pagina>, <vak>: <volledige tekst>", en een
   waarschuwing in het API-log.
4. **Wat Erwin daarna ziet:** op aimm-dev geeft Lululemon nr. 1 → **Rapport maken** een PDF met volledige getallen en
   de opmaakregels in de verantwoording.

## Acceptatie

- Tests in de bestaande rapporttests, per regel één normaal en één faalgeval:
  - **Regel 1:** een te lange tekst eindigt op "…"; een tekst die past, blijft ongewijzigd.
  - **Regel 2:** botsende staaflabels zoals bij Lululemon nr. 1 geven een PDF met volledige getallen.
    Een passend label behoudt zijn bronnummer.
  - **Regel 3:** per aanpassing uit regel 3 precies één opmaakregel in de verantwoording, anders geen.
- `sh scripts/check.sh` slaagt, net als de integratietests die `sh scripts/verify-select.sh main` noemt.
- **Eigenaar, na de deploy op aimm-dev:** Lululemon nr. 1 → **Rapport maken** geeft een PDF met een volledige
  voorpagina en de opmaakregels in de verantwoording. Geen live-proef: de opmaak is deterministisch en de tests
  gebruiken de staaflabels van Lululemon nr. 1.

## Beschermde invarianten

- Een rapport dat nu past, verandert alleen waar regel 3 dat vereist.
- Weigeringen om ontbrekende of ongeldige invoer (`report/__init__.py`, `report/validate.py`, `report/text.py`)
  blijven zoals nu.
- Geen getal in het rapport verandert.

## Buiten deze opdracht

- **Weigeringen om invoer:** de ketenproef over de proefset toont ze; daarna één vervolgbugfix.
- **Verdere opmaakverfijning:** een "…" die geen oordeel verandert, blijft.
