# Opdracht 9 — Besluiten BMA-01 tot en met BMA-07 in een nieuwe Ahold-run

**Doel:** Erwin ziet de koopgrens en het rendement van Ahold bij €34,58 met zijn besluiten van
22 november: kₑ 8,36%, verkoop op H tegen 6,36× EV/EBITDA, stressverkoop tegen 5,54× en
basismarge 3,7% IFRS ([besluiten](../../../project/evaluaties/beoordeling-methode-ahold.md#bevindingen)).
**Vereiste kwaliteit:** elke gewijzigde invoer draagt een reden die het besluit en de bron noemt.
De verkoop tegen een multiple gebruikt exact de EV-brug van de historische multiples, zodat de
impliciete EV/EBITDA van P[H] de gekozen multiple teruggeeft. Run 180 blijft ongewijzigd.
**Vereist:** opdracht 8. **Cyclus:** [lus van PromptManager](../../../.claude/rules/workflow.md#lus-van-promptmanager).

## Resultaat

1. **Verkoop tegen een multiple** in de rekenkern (`aimm.analytics`), als derde
   verkoopaanname naast een vast bedrag en de economische verkoop:
   P[H] = (multiple × (EBIT + afschrijvingen van jaar H) − bruto schuld op H + cash op H +
   kortlopende beleggingen − minderheidsbelangen) ÷ aandelen op H. Kortlopende beleggingen en
   minderheidsbelangen zijn invoer met reden (snapshotwaarde van het laatste boekjaar), zoals
   in de [vergelijking op H](../../../.ai/features/.archive/08-ahold-keten/spec.md#resultaat) van opdracht 8.
   Per scenario toont de run daarnaast de economische P[H] als kruistoets, en de benodigde
   verkoop bij q als **omslagmultiple** (dezelfde brug omgekeerd). `CALCULATION_VERSION` stijgt.
2. **Omslag-kₑ:** de kₑ waarbij de gewogen koopgrens bij economische verkoop op H gelijk is aan
   P0, met de rastermethode van de omgekeerde toets. Geen oplossing in het zoekinterval heet
   zo, nooit een grenswaarde.
3. **Nieuw aannamebestand** `ahold-aannames.json` in deze featuremap, uit dat van run 180 met
   alleen deze wijzigingen, elk met reden:
   - bèta 1,0494: ongeleverde sectorbèta 0,70 (Damodaran Europa, *Retail (Grocery and Food)*,
     januari 2026) herleverd met D/E 64,82% inclusief leases en 23% belasting; kₑ 8,36%, ook
     als eigenvermogenskosten in de eindfase (BMA-01);
   - verkoop op H tegen 6,36× in basis, bescheiden tegenvaller en positief (BMA-03), en in
     negatief tegen 5,54×, de bodem van 2021–2025 (BMA-04);
   - EBIT-marge 3,7% in jaar 3 en 4 van de basis (BMA-06).
4. **`aannames.md`** (één pagina): kernaannames kₑ, EBIT-marge en stabiele groei volgens A.3
   (BMA-05), met kₑ-band 8,06–8,70% en omslag-kₑ (BMA-02). De verkoopmultiple krijgt anker,
   bereik en omslagmultiple.
5. **Varianten** op de nieuwe run, elk met reden: kₑ 8,06% en 8,70% (BMA-02); R_E gelijk aan
   kₑ in alle scenario's (BMA-07); economische verkoop in alle scenario's (kruistoets BMA-03).
6. **Live-proef** `scripts/verify-ahold-keten-live.sh` gebruikt het nieuwe aannamebestand en
   maakt daarna de varianten van Resultaat 5, met dichte leverancierstoegang zoals nu.
7. **Verslag** in `implementation/report.md`: `toon` van run en varianten; gewogen K(q), IRR
   en stressverlies naast de drie gevallen van de
   [herbeoordeling](../../../project/evaluaties/beoordeling-methode-ahold.md#herbeoordeling-op-20-november-2026);
   omslagmultiple en omslag-kₑ; welke BMA-besluiten zijn verwerkt, met vindplaats.

## Buiten deze opdracht

BMA-08 tot en met BMA-12 en de Ahold-broninvoer (opdracht 10), Tesco, schermen, de
menselijke beoordeling, en gevoeligheden van A.11 als vaste productfunctie: R_E = kₑ staat
hier als variant.

## Meetbare acceptatie

1. De live-proef eindigt met exit 0: run en alle varianten op het snapshot van 20 november
   2026, met dichte toegang en een gelijk aantal imports en leveringen.
2. In `toon` is de impliciete EV/EBITDA van de gekozen P[H] 6,36× in drie scenario's en 5,54×
   in negatief, tot op 0,01×.
3. Het aannamebestand van run 180 met alleen verkoop tegen 6,36× in alle scenario's geeft
   K(q) €33,05 binnen €0,05 ([§4](../../../project/evaluaties/beoordeling-methode-ahold.md#4-verkoop-op-h));
   anders noemt het verslag de oorzaak in de EV-brug.
4. Handberekend: EBITDA 100, multiple 6, schuld 300, cash 50, beleggingen 10,
   minderheidsbelang 20, tien aandelen geeft P[H] 34; benodigde verkoop 40 geeft
   omslagmultiple 6,6. Ontbreekt EBITDA of zijn er nul aandelen, dan geen P[H], met reden.
5. Run 180 en zijn opgeslagen uitkomst zijn ongewijzigd.

## Beoordeelbare acceptatie

- Erwin ziet per besluit welke invoer veranderde en wat dat met K(q) en het stressverlies deed.
- `aannames.md` zegt of de verkoopmultiple nu zwaarder weegt dan stabiele groei, en waarom.

## Beschermde invarianten

- Snapshots en bewaarde runs veranderen niet; geen leesrun doet een webrequest.
- Test nooit tegen `aimm-dev`.

## Acceptatietest eigenaar

1. De agent draait `scripts/verify-ahold-keten-live.sh` op de branchcode. Verwacht: exit 0 en
   het verslag van Resultaat 7.
2. Erwin leest `aannames.md` en de `toon`-uitvoer. Verwacht: hij ziet bij €34,58 de koopgrens
   met zijn besluiten, de omslagmultiple en de omslag-kₑ, en kan zeggen of het oordeel staat.
