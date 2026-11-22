# Opdracht — Ahold-analyse met de besluiten van 22 november

**Doel:** Erwin ziet bij €34,58 welk rendement over drie jaar zijn
[besluiten](../evaluaties/beoordeling-methode-ahold.md#bevindingen) opleveren, tegen welke
koers 10% per jaar wordt gehaald en welke verkoopmultiple daarvoor nodig is.
**Vereiste kwaliteit:** elke gewijzigde invoer draagt een reden die besluit en bron noemt;
elke uitkomst komt uit een run in AIMM.
**Vereist:** de release van [opdracht 9](../../.ai/features/09-verkoop-omslag/spec.md).
**Cyclus:** gebruik van de app, geen bouw. Runs via `aimm analyse` op het Ahold-snapshot van
20 november 2026; het aannamebestand leeft in de run (opdracht 7), in Git staat alleen
Markdown op `main`.

## Invoer

Het aannamebestand van run 180, met alleen deze wijzigingen, elk met reden:

- bèta 1,0367: ongeleverde sectorbèta 0,70 (Damodaran Europa, *Retail (Grocery and Food)*,
  januari 2026), herleverd met D/E 64,82% inclusief leases en het Nederlandse wettelijke
  vennootschapsbelastingtarief van 25,8%, met vindplaats; kₑ 8,30%, ook in de eindfase
  (BMA-01, A.8 na opdracht 9);
- verkoop op H tegen 6,36× in basis, bescheiden tegenvaller en positief, en in negatief tegen
  5,54× (BMA-03, BMA-04);
- EBIT-marge 3,7% in jaar 3 en 4 van de basis (BMA-06).

Varianten met reden: economische verkoop in alle scenario's; 6,82× buiten negatief; bij beide
verkoopmethoden apart kₑ 8,02% en 8,64% (BMA-02: 0,70 bij netto D/E 53,25% en 0,75 bij bruto
D/E, beide met 25,8%) en R_E = kₑ bij 8,30% (BMA-07). Het kₑ-zoekinterval voor de omslag-kₑ is
4–12%, met reden.

## Vastlegging

In de [evaluatie](../evaluaties/beoordeling-methode-ahold.md), onder een nieuwe kop:

- kernaannames verkoopmultiple, EBIT-marge en kₑ volgens A.3 (BMA-05): de multiple met 6,36×
  als anker (koers 20 november 2026, boekjaar 2025), de band 5,54–6,82× (2021–2025) als
  bereik en de gewogen omslagmultiple als omslag; kₑ met band en omslag-kₑ;
- per run en variant het run-ID, gewogen K(q), IRR en stressverlies;
- bij BMA-01 tot en met BMA-07 de afhandeling "verwerkt", met run-ID als vindplaats.

## Controle

Een narekening buiten AIMM verwacht, binnen €0,05, 0,1 procentpunt en 0,01×:

| Invoer en verkoop op H | Gewogen K(q) | IRR | Stressverlies |
|---|---:|---:|---:|
| Alle besluiten, multipleverkoop | €31,74 | 6,66% | 39,7% |
| Alle besluiten, economische verkoop | €30,24 | 4,79% | 41,2% |

Gewogen omslagmultiple 6,84×, in basis 6,56×; met 6,82× K(q) €34,44. Omslag-kₑ bij
economische verkoop 7,32%; R_E = kₑ verlaagt die K(q) naar €29,10. De economische waarden
gelden bij kₑ 8,36% (23% belasting); bij 8,30% liggen ze iets hoger. De multipleroute hangt
niet van kₑ af. Wijkt een run af, dan verklaart de vastlegging het verschil; de run geldt,
niet de narekening.

## Acceptatie eigenaar

Erwin leest de nieuwe kop in de evaluatie en kan per verkoopmethode zeggen of 10% per jaar
bij €34,58 haalbaar is.
