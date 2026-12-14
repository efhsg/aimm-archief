# Koers · periodekeuze van lang naar kort, met Alles

**Status:** accepted
**Doel:** de belegger ziet op Overzicht eerst het afgelopen jaar en kan met één klik de hele opgeslagen
koershistorie van de notering bekijken.
**Vereiste kwaliteit:** de [principes](../../../../CLAUDE.md#principes), de [schermregels](../../../../.claude/rules/ui.md)
en [testing.md](../../../../.claude/rules/testing.md). Bouw voort op de periodekeuze uit
[koersas-en-periodekeuze](../../../bugfix/.archive/koersas-en-periodekeuze/report.md): `koersverandering` in
[analytics/overzicht.py](../../../../backend/src/aimm/analytics/overzicht.py) bepaalt welke vensters bestaan, `PriceCard` in
[overview-insight.tsx](../../../../frontend/src/components/overview-insight.tsx) toont alleen die.
**Methode met bron:** geen nieuw rekenwerk. De koersverandering blijft laatste / eerste − 1 op één bewezen
aandelenbasis, exclusief dividend ([schermontwerp](../05-overzicht-kwaliteit-prijs/design.md)).

## Resultaat

- **Volgorde en beginstand:** de periodekeuze toont `Alles · 10 · 5 · 3 · 1`, van lang naar kort. Beginstand is 1 jaar.
  Valt de gekozen periode weg bij een ander aandeel of na bijwerken, dan springt de keuze naar 1.
- **Alles:** het venster begint bij de oudste getekende slotkoers van de notering. Overzicht leest daarvoor de hele
  opgeslagen koersreeks in plaats van hooguit tien jaar. De import blijft vijf jaar ophalen.
- **Alleen als het iets toevoegt:** `koersverandering` levert de sleutel `alles` alleen als de reeks eerder begint dan
  de `van` van het langste andere venster dat het levert. Anders ontbreekt de knop, zoals nu bij 10.
- **Zelfde regels:** bij Alles volgen knop, lijn, aflezing en koersverandering hetzelfde venster. De verandering
  staat er met ‘sinds <begindatum>’. Over een onbewezen splitsingsbreuk komt geen verandering, net als bij de andere
  vensters.

## Meetbare acceptatie

- `sh scripts/verify-select.sh` slaagt op de branch.
- In `test_overzicht_benut_oudere_slotkoersen_uit_eerdere_imports` bevat de reeks ook de oudste slotkoers.
  De controles op de vijf- en tienjaarsgrens blijven staan.
- Breid `test_koersverandering_per_periode_met_feitelijk_bereik` uit met één normaal en één faalgeval. Normaal: een
  koers van ruim elf jaar vóór het slot geeft `alles` met die datum als `van`, terwijl `10` gelijk blijft. Faal: de
  bestaande reeks van ruim vijf jaar geeft geen `alles`.

## Beoordeelbare acceptatie

- Een schermlezer leest de knop als ‘Alles’, niet als ‘Alles jaar’; de jaarknoppen houden ‘jaar’.
- Geen tweede route: dezelfde `Choice`, hetzelfde `koersverandering`-document en dezelfde `price_history`-leesweg.
- `design.md` in deze map beschrijft de nieuwe periodekeuze en verwijst naar het schermontwerp van Overzicht.

## Beschermde invarianten

- De vensters 1, 3, 5 en 10 krijgen dezelfde `van`, `waarde` en `volledig` als nu.
- De import en andere afnemers van `price_summary` blijven op vijf jaar. Openen of wisselen van periode roept
  geen leverancier aan.
- Aandelenbasis, splitsingsbreuken, analysepunten en grenssignalen blijven zoals ze zijn.

## Acceptatietest eigenaar

Erwin opent Overzicht van een aandeel met de knop Alles en een bewezen aandelenbasis. De kaart opent op 1 jaar
en de knoppen lopen aflopend. Hij kiest Alles en de grafiek toont de oudste opgeslagen koers met ‘sinds <datum>’.
