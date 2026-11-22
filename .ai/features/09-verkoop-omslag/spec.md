# Opdracht 9 — Verkoop tegen een multiple en omslagpunten

**Doel:** voor elk aandeel toont een run tegen welke verkoopmultiple op H en welke kₑ de eis q
bij P0 wordt gehaald. Erwins [besluiten van 22 november](../../../project/evaluaties/beoordeling-methode-ahold.md#bevindingen)
bij Ahold worden methoderegels voor alle aandelen.
**Vereiste kwaliteit:** geen aandeelspecifieke waarde in code of regel. De multipleverkoop
gebruikt exact de EV-brug van de historische multiples. Ontbreekt een gegeven, dan volgt een
status met reden, nooit nul. Run 180 blijft ongewijzigd.
**Vereist:** opdracht 8. **Cyclus:** [lus van PromptManager](../../../.claude/rules/workflow.md#lus-van-promptmanager).

## Resultaat

1. **Methoderegels in [bijlage A](../../../project/aimm_mvp.md#statustabel)**, in de statustabel:
   - A.7: centrale verkoop op H tegen EV/EBITDA op het niveau van P0 (laatste afgesloten
     boekjaar), het stresspad tegen de laagste waarneming van de eigen historische band; de
     economische P[H] is kruistoets. "Aholds eigen historische band" wordt "de eigen
     historische band".
   - A.8: centrale bèta is de ongeleverde sectorbèta, herleverd met D/E op marktwaarde
     inclusief leases en het marginale belastingtarief; een eigen regressie is kruistoets; de
     kₑ-band volgt uit de grenzen van D/E en sectorbèta.
   - A.3: bij multipleverkoop zijn verkoopmultiple en kₑ kernaannames.
   - A.9 en A.11: omslagmultiple en omslag-kₑ horen bij elke run; de gevoeligheid R_E = kₑ hoort
     bij elke analyse, als variant tot de gevoeligheden van A.11 gebouwd zijn.
2. **Verkoop tegen een multiple** als derde verkoopaanname in de rekenkern van
   `aimm.analytics`: P[H] = (multiple × (EBIT + afschrijvingen van jaar H) − bruto schuld +
   cash op H + kortlopende beleggingen − minderheidsbelangen) ÷ aandelen op H. Dit is de
   omkering van de brug in `horizonmultiples` (`analytics/api.py`), inclusief de leasekeuze
   van A.7; geen tweede brug. Waar die brug "beperkt vergelijkbaar" geeft, of bij EBITDA ≤ 0
   in jaar H, komt er geen P[H] maar een status met reden.
   - Kortlopende beleggingen en minderheidsbelangen zijn velden van de verkoopaanname die in
     het aannamebestand naar het snapshot verwijzen, zoals `opening.*`. De runopslag lost ze op
     uit `SnapshotInvoer` (`los_op`); Application leest niets extra.
   - De run toont per scenario ook de economische P[H]. `CALCULATION_VERSION` en
     `CONTRACTVERSIE` stijgen.
3. **Omslagpunten** in elke run:
   - per scenario de **omslagmultiple**: de benodigde verkoop bij q door dezelfde brug terug;
   - de **gewogen omslagmultiple**: één multiple voor alle scenario's met multipleverkoop
     behalve het stresspad, waarbij de gewogen K(q) gelijk is aan P0; het stresspad houdt zijn
     eigen verkoop;
   - de **omslag-kₑ**: de kₑ waarbij de gewogen K(q) met economische verkoop gelijk is aan P0,
     ook in de eindfase, met de rastermethode van de omgekeerde toets. Geen oplossing in het
     zoekinterval heet zo.
4. **Live-proef** `scripts/verify-ahold-keten-live.sh` maakt na de bestaande stappen twee
   varianten op het aannamebestand van run 180: alle scenario's op 6,36×, en daarnaast
   negatief op 5,54×, plus een kₑ-variant op de tweede.
5. **Verslag** in `implementation/report.md`: `toon` van de varianten, de gewijzigde regels
   van bijlage A en de uitkomsten van Meetbare acceptatie.

## Buiten deze opdracht

De [Ahold-analyse met de besluiten](../../../project/opdrachten/ahold-analyse-besluiten.md),
het automatisch importeren van sectorbèta en D/E (opdracht 10), gevoeligheden van A.11 als
productfunctie, schermen.

## Meetbare acceptatie

1. De live-proef eindigt met exit 0, met dichte leverancierstoegang en een gelijk aantal
   imports en leveringen.
2. De impliciete EV/EBITDA van een P[H] uit multipleverkoop is de gekozen multiple, tot op 0,01×.
3. Met de Ahold-invoer van run 180 geeft verkoop tegen 6,36× in alle scenario's K(q) €33,05 en
   IRR 8,22% ([§4](../../../project/evaluaties/beoordeling-methode-ahold.md#4-verkoop-op-h)),
   en daarnaast negatief tegen 5,54× een stressverlies van 39,7%
   ([§6](../../../project/evaluaties/beoordeling-methode-ahold.md#6-scenarios)). Tolerantie
   €0,05 en 0,1 procentpunt. Bij een afwijking sluit het verslag per scenario EBITDA, schuld,
   cash, beleggingen, minderheidsbelangen en aandelen aan; buiten tolerantie faalt de proef.
4. Teruggevuld geeft de ongeronde gewogen omslagmultiple K(q) = P0 op de cent; bij
   economische verkoop geldt dat ook voor de omslag-kₑ.
5. Bij multipleverkoop verandert de kₑ-variant K(q), IRR en stressverlies niet.
6. Handberekend: EBITDA 100, multiple 6, schuld 300, cash 50, beleggingen 10,
   minderheidsbelang 20, tien aandelen geeft P[H] 34; benodigde verkoop 40 geeft
   omslagmultiple 6,6. Een fictief aandeel met EBITDA ≤ 0 in jaar H geeft geen P[H] en geen
   omslagmultiple, maar een status met reden. Verwijst het aannamebestand naar een
   minderheidsbelang dat niet in het snapshot staat, dan komt er geen run en noemt de fout de
   verwijzing (opdracht 7).
7. De regels van A.3, A.7, A.8, A.9 en A.11 noemen geen aandeel.
8. Run 180 en zijn opgeslagen uitkomst zijn ongewijzigd.

## Beoordeelbare acceptatie

- Een analist past de regels toe op een ander aandeel zonder iets van Ahold te weten.
- De kₑ-regel volgt de bottom-up bèta van Damodaran; de verkoopregel noemt dat een multiple
  marktafhankelijk is en de economische P[H] een kruistoets.

## Beschermde invarianten

- Snapshots en bewaarde runs veranderen niet; geen leesrun doet een webrequest.
- Test nooit tegen `aimm-dev`.

## Acceptatietest eigenaar

1. De agent draait `scripts/verify-ahold-keten-live.sh` op de branchcode. Verwacht: exit 0 en
   het verslag van Resultaat 5.
2. Erwin leest de gewijzigde regels van bijlage A en `toon` van een variant. Verwacht: hij ziet
   omslagmultiple en omslag-kₑ en vindt in de regels geen Ahold-keuze.
