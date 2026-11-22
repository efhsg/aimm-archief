# Opdracht 9 — Besluiten BMA-01 tot en met BMA-07 in een nieuwe Ahold-run

**Doel:** Erwin ziet bij €34,58 welk rendement zijn [besluiten van 22 november](../../../project/evaluaties/beoordeling-methode-ahold.md#bevindingen)
opleveren over drie jaar, tegen welke koers zijn eis van 10% per jaar wordt gehaald en welke verkoopmultiple daarvoor nodig is.
**Vereiste kwaliteit:** elke gewijzigde invoer draagt een reden die besluit en bron noemt; de
multipleverkoop gebruikt exact de EV-brug van de historische multiples. Run 180 blijft ongewijzigd.
**Vereist:** opdracht 8. **Cyclus:** [lus van PromptManager](../../../.claude/rules/workflow.md#lus-van-promptmanager).

## Resultaat

1. **Verkoop tegen een multiple** als derde verkoopaanname in `aimm.analytics`: P[H] =
   (multiple × (EBIT + afschrijvingen van jaar H) − bruto schuld + cash op H + kortlopende
   beleggingen − minderheidsbelangen) ÷ aandelen op H. De laatste twee zijn invoer met reden
   (snapshotwaarde laatste boekjaar), zoals in de [vergelijking op H](../../../.ai/features/.archive/08-ahold-keten/spec.md#resultaat).
   Per scenario toont de run ook de economische P[H] als kruistoets en de benodigde verkoop
   bij q als **omslagmultiple**. `CALCULATION_VERSION` stijgt.
2. **Gewogen omslag bij €34,58.** Bij multipleverkoop zoekt de run de gemeenschappelijke
   multiple voor basis, bescheiden tegenvaller en positief waarbij gewogen K(10%) = P0.
   Negatief blijft op 5,54×. Gewichten en kasstromen staan vast. Bij economische verkoop
   zoekt de run de kₑ die dezelfde gelijkheid geeft, met die voet ook in de eindfase.
   De rastermethode voor kₑ meldt het als het zoekinterval geen oplossing bevat.
3. **Nieuw aannamebestand** `ahold-aannames.json` in deze featuremap, uit dat van run 180 met
   alleen deze wijzigingen, elk met reden:
   - bèta 1,0494: ongeleverde sectorbèta 0,70 (Damodaran Europa, *Retail (Grocery and Food)*,
     januari 2026) herleverd met D/E 64,82% inclusief leases en 23% belasting; kₑ 8,36%, ook
     als eigenvermogenskosten in de eindfase (BMA-01);
   - verkoop op H tegen 6,36× in basis, bescheiden tegenvaller en positief (BMA-03), en in
     negatief tegen 5,54×, de bodem van 2021–2025 (BMA-04);
   - EBIT-marge 3,7% in jaar 3 en 4 van de basis (BMA-06).
4. **`aannames.md`** (één pagina): kernaannames verkoopmultiple, EBIT-marge en kₑ volgens A.3
   (BMA-05, herzien op 22 november). De verkoopmultiple heeft als anker 6,36× (koers op
   20 november 2026, cijfers boekjaar 2025), als bereik de vijf jaarultimo's 2021–2025
   (5,54–6,82×) en als omslag de gewogen omslagmultiple. kₑ krijgt de band 8,06–8,70% en
   de omslag-kₑ (BMA-02). Stabiele groei en R_E blijven opgeslagen invoer.
5. **Runs en varianten** met reden. Op het aannamebestand van run 180: alle scenario's op
   6,36×, en daarnaast negatief op 5,54× (rij 2 en 3 van Meetbare acceptatie 3). Op de nieuwe
   run: economische verkoop in alle scenario's (BMA-03); 6,82× in de drie scenario's buiten
   negatief; bij beide verkoopmethoden apart kₑ 8,06% en 8,70% (ook in de eindfase, BMA-02)
   en R_E = kₑ bij 8,36% (alle scenario's, BMA-07).
6. **Live-proef** `scripts/verify-ahold-keten-live.sh` gebruikt het nieuwe aannamebestand en
   maakt daarna de runs en varianten van Resultaat 5, met dichte leverancierstoegang zoals nu.
7. **Verslag** in `implementation/report.md`: `toon` van alle runs en varianten, de tabel van
   Meetbare acceptatie 3 met de berekende waarden, beide omslagpunten en de vindplaats per besluit.

## Buiten deze opdracht

BMA-08 tot en met BMA-12 en de Ahold-broninvoer (opdracht 10), Tesco, schermen, de
menselijke beoordeling, en gevoeligheden van A.11 als vaste productfunctie: R_E = kₑ staat
hier als variant.

## Meetbare acceptatie

1. De live-proef eindigt met exit 0: alle runs en varianten van Resultaat 5 op het snapshot
   van 20 november 2026, met dichte toegang en een gelijk aantal imports en leveringen.
2. In `toon` is de impliciete EV/EBITDA van de gekozen P[H] 6,36× in drie scenario's en 5,54×
   in negatief, tot op 0,01×.
3. De live-proef rekent de stappen hieronder op hetzelfde snapshot. K(q) is de contante waarde
   bij 10% van de gewogen ontvangsten, IRR het jaarrendement op diezelfde ontvangsten,
   stressverlies het ongedisconteerde verlies bij P0 over drie jaar, inclusief uitkeringen.
   Tolerantie: €0,05 per aandeel, 0,1 procentpunt per rendement of verlies, 0,01× per multiple.

   | Invoer en verkoop op H | Gewogen K(q) | IRR | Stressverlies |
   |---|---:|---:|---:|
   | [Run 180](../../../.ai/features/.archive/08-ahold-keten/implementation/report.md), economische verkoop | €45,27 | 21,00% | 19,6% |
   | Zelfde invoer, alle scenario's op 6,36× | €33,05 | 8,22% | 24,0% |
   | Daarvan alleen negatief naar 5,54× | €32,64 | 7,74% | 39,7% |
   | Alle besluiten, multipleverkoop | €31,74 | 6,66% | 39,7% |
   | Alle besluiten, economische verkoop | €30,24 | 4,79% | 41,2% |

   Hard zijn de waarden met een vindplaats: rij 1 (run 180), K(q) en IRR van rij 2
   ([§4](../../../project/evaluaties/beoordeling-methode-ahold.md#4-verkoop-op-h)) en het
   stressverlies van rij 3 ([§6](../../../project/evaluaties/beoordeling-methode-ahold.md#6-scenarios));
   daarbuiten faalt de proef. De overige waarden hier en in 4 en 5 komen uit een narekening
   buiten AIMM (gewichten 10/25/50/15%, 881 mln aandelen, €384 mln beleggingen minus
   minderheidsbelangen). Wijkt de run daarvan af, dan sluit het verslag per scenario EBITDA,
   schuld, cash, beleggingen, minderheidsbelangen en aandelen aan; een onverklaard verschil
   is een specvraag aan Erwin.
4. De gewogen omslagmultiple is 6,84× en die van basis 6,56× (narekening). Teruggevuld geeft de
   ongeronde gewogen omslagmultiple K(q) = €34,58 op de cent. De variant met 6,82× geeft
   K(q) €34,44 (narekening).
5. De kₑ- en R_E-varianten geven bij multipleverkoop dezelfde K(q), IRR en stressverlies. Bij
   economische verkoop is de omslag-kₑ 7,32%, en verlaagt R_E = kₑ bij 8,36% de K(q) van
   €30,24 naar €29,10 (narekening).
6. Handberekend: EBITDA 100, multiple 6, schuld 300, cash 50, beleggingen 10,
   minderheidsbelang 20, tien aandelen geeft P[H] 34; benodigde verkoop 40 geeft
   omslagmultiple 6,6. Ontbreekt EBITDA of zijn er nul aandelen, dan geen P[H], met reden.
7. Run 180 en zijn opgeslagen uitkomst zijn ongewijzigd.

## Beoordeelbare acceptatie

- Erwin ziet per besluit welke invoer veranderde en wat dat met K(q) en het stressverlies deed.
- `aannames.md` legt uit waarom de multiple de verkoopprijs op H bepaalt en dat kₑ, stabiele
  groei en R_E alleen V0 en de economische verkoopprijs raken.

## Beschermde invarianten

- Snapshots en bewaarde runs veranderen niet; geen leesrun doet een webrequest.
- Test nooit tegen `aimm-dev`.

## Acceptatietest eigenaar

1. De agent draait `scripts/verify-ahold-keten-live.sh` op de branchcode. Verwacht: exit 0 en
   het verslag van Resultaat 7.
2. Erwin leest `aannames.md` en `toon`. Verwacht: hij ziet de koopgrens, de omslagmultiple
   naast de historische band en de omslag-kₑ, en kan per verkoopmethode zeggen of 10% haalbaar is.
