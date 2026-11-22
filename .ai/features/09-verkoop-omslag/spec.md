# Opdracht 9 — Verkoop tegen een multiple en omslagpunten

**Doel:** voor elk aandeel toont een run tegen welke verkoopmultiple op H en welke kₑ de eis q
bij P0 wordt gehaald. Erwins [besluiten van 22 november](../../../project/evaluaties/beoordeling-methode-ahold.md#bevindingen)
bij Ahold worden methoderegels voor alle aandelen.
**Vereiste kwaliteit:** geen aandeelspecifieke waarde in code of regel. Een ontbrekende
snapshotverwijzing geeft geen run (opdracht 7); een onbruikbare modelwaarde geeft een status
met reden, nooit nul. De economische route rekent ongewijzigd.
**Vereist:** opdracht 8. **Cyclus:** [lus van PromptManager](../../../.claude/rules/workflow.md#lus-van-promptmanager).
**Geraakt:** Analytics (rekenkern en runopslag), Application (`toon`, `_vergelijking_h`),
bijlage A en de live-proef. Evidence en Securities niet; importgrenzen ongewijzigd.

## Resultaat

1. **Methoderegels in [bijlage A](../../../project/aimm_mvp.md#statustabel)**, in de statustabel:
   - A.7: centrale verkoop op H tegen EV/EBITDA op het niveau van P0 (laatste afgesloten
     boekjaar); het stresspad tegen de laagste waarneming van de eigen historische band; de
     economische P[H] is kruistoets. Historische EV/EBITDA geeft bij EBITDA ≤ 0 geen multiple
     en een status met reden. Alleen bruikbare waarnemingen tellen mee voor de band. Is EV/EBITDA
     niet bruikbaar (EBITDA ≤ 0, "beperkt vergelijkbaar", geen band), dan verkopen alle scenario's,
     ook het stresspad, tegen P/FCFE op H uit A.9. "Aholds eigen historische
     band" wordt "de eigen historische band"; "Vervallen voor Ahold · FCFF" en "FCFF voor Ahold
     vervallen" worden "vervallen bij een stabiele schuldpositie".
   - A.8: centrale bèta is de ongeleverde sectorbèta zonder kascorrectie, herleverd met bruto
     D/E op marktwaarde inclusief leases en het wettelijke tarief van het land van vestiging;
     een eigen regressie is kruistoets. De kₑ-band loopt van de laagste tot de hoogste combinatie van sectorbèta
     (met en zonder kascorrectie) en D/E (netto en bruto).
   - A.3: bij multipleverkoop zijn verkoopmultiple en kₑ kernaannames (bij P/FCFE-verkoop de
     core-FCFE-referentie in plaats van de verkoopmultiple); kₑ draagt dan V0, de
     economische kruistoets en de omslag-kₑ, niet K(q).
   - A.9 en A.11: omslagmultiple en omslag-kₑ horen bij elke nieuwe run; R_E = kₑ hoort bij
     elke analyse, als variant tot de gevoeligheden van A.11 gebouwd zijn.
2. **Verkoop tegen een multiple** als twee nieuwe verkoopaannames per scenario in de
   rekenkern, met de jaar-H-waarden uit de jaarbrug van dat scenario:
   - **EV/EBITDA:** verkoop op H = (multiple × (EBIT + afschrijvingen) − bruto schuld + cash +
     kortlopende beleggingen − minderheidsbelangen) ÷ aandelen;
   - **P/FCFE op H** zonder herwaardering (A.9): verkoop op H = (M_huidig × FCFE van jaar H +
     overtollige cash op H) ÷ aandelen op H. M_huidig wordt één keer berekend uit de invoer en
     de openingsbuffer van de basis; `fcfe_toets` gebruikt diezelfde waarde en dezelfde statussen. Bij een
     core-FCFE-referentie ≤ 0, een FCFE van jaar H ≤ 0 of een negatieve uitkomst volgt een
     status met reden, ook voor de omslagmultiple. Beleggingen, minderheidsbelangen en EBITDA
     zijn hier niet nodig.
   - De rekenkern wijst de jaar-H-waarden één keer toe en keert de brug van
     `horizonmultiples` om, inclusief de leasekeuze van A.7; `_vergelijking_h` gebruikt die
     toewijzing en blijft daarnaast de economische P[H] toetsen. Geen tweede brug.
   - Kortlopende beleggingen en minderheidsbelangen zijn één optioneel paar op bestandsniveau,
     verplicht zodra een scenario EV/EBITDA-verkoop heeft: snapshotverwijzingen naar het laatste
     afgesloten boekjaar, opgelost door de runopslag uit `SnapshotInvoer`.
   - EV/EBITDA-verkoop geeft geen verkoop maar een status met reden bij EBITDA ≤ 0, bij
     "beperkt vergelijkbaar" en bij een negatieve uitkomst ("nettoschuld boven
     ondernemingswaarde"). Bij elke status van de verkoop is K(q) van dat scenario geblokkeerd.
   - In een nieuwe run heet de gekozen prijs "verkoop op H" (`gekozen_verkoop`). `toon` toont
     de economische P[H] ernaast. `CALCULATION_VERSION` en `CONTRACTVERSIE` stijgen.
3. **Omslagpunten** in elke nieuwe run, met de status van K(q) en reden:
   - per scenario met multipleverkoop de **omslagmultiple**: de benodigde verkoop bij q door
     dezelfde brug terug, in de maat van die verkoop (EV/EBITDA of P/FCFE);
   - de **gewogen omslagmultiple**: één multiple voor alle scenario's met multipleverkoop
     behalve het stresspad, waarbij de gewogen K(q) gelijk is aan P0; bij gemengde maten
     "niet van toepassing";
   - de **omslag-kₑ**: de kₑ waarbij de gewogen K(q) met economische verkoop gelijk is aan P0,
     ook in de eindfase, met de rastermethode van de omgekeerde toets over een optioneel
     kₑ-zoekinterval met reden; zonder interval "niet van toepassing". Een rasterpunt met
     kₑ ≤ g heeft geen geldige eindfase.
   - Geen passend scenario geeft "niet van toepassing"; geen oplossing in het interval heet zo.
4. **Live-proef** `scripts/verify-ahold-keten-live.sh`, na de bestaande stappen: het
   ongewijzigde aannamebestand van opdracht 8 als regressie; daarna varianten met alle
   scenario's op 6,36×, met negatief op 5,54×, een kₑ-variant daarop, en een variant met alle
   scenario's op P/FCFE op H. De runtelling past mee.
5. **Kerntests** voor Meetbare acceptatie 6, één normaal en één faalgeval per regel.
6. **Verslag** in `implementation/report.md`: `toon` van regressie en varianten, de
   gewijzigde regels van bijlage A en de uitkomsten van Meetbare acceptatie.

## Buiten deze opdracht

De [Ahold-analyse met de besluiten](../../../project/opdrachten/ahold-analyse-besluiten.md),
het automatisch importeren van sectorbèta, D/E en belastingtarief (opdracht 10),
gevoeligheden van A.11 als productfunctie, schermen.

## Meetbare acceptatie

1. Live-proef: exit 0, met dichte leverancierstoegang en een gelijk aantal imports en leveringen.
2. Live-proef: het ongewijzigde aannamebestand van opdracht 8 geeft per scenario V0, P[H] en
   K_s, en de gewogen K(q) en IRR, uit de [`toon`-uitvoer van opdracht 8](../../../.ai/features/.archive/08-ahold-keten/implementation/report.md),
   binnen de tolerantie van A.13 bij gelijke opgeloste invoer. Het verslag noemt elke
   snapshotwaarde die na de nieuwe import afwijkt.
3. Live-proef: in elk scenario met EV/EBITDA-verkoop is de EV/EBITDA van de verkoop op H de
   gekozen multiple, tot op 0,01×; in de P/FCFE-variant is de verkoop op H in de basis gelijk
   aan de verkoopprijs van de bestaande P/FCFE-toets, op de cent.
4. Live-proef: teruggevuld geeft de ongeronde gewogen omslagmultiple K(q) = P0 op de cent; bij
   economische verkoop geldt dat ook voor de omslag-kₑ.
5. Live-proef: bij multipleverkoop verandert de kₑ-variant K(q), IRR en stressverlies niet.
6. Kerntests:
   - EBITDA 100, multiple 6, schuld 300, cash 50, beleggingen 10, minderheidsbelang 20, tien
     aandelen: verkoop op H 34; benodigde verkoop 40: omslagmultiple 6,6;
   - P0 20, tien aandelen, overtollige cash 20, referentie 30, FCFE op H 40, overtollige cash
     op H 10: M_huidig 6 en verkoop op H 25; FCFE op H 0 of −10 geeft geen verkoop en geen
     omslagmultiple, met de status "FCFE van jaar H niet positief";
   - een run met P/FCFE-verkoop, EBITDA ≤ 0 en zonder beleggingen en minderheidsbelangen
     geeft wel een verkoop op H;
   - bij EV/EBITDA-verkoop geven EBITDA ≤ 0, operationele leases ("beperkt vergelijkbaar") en
     schuld 700 bij de eerste invoer geen verkoop op H en geen omslagmultiple, met de status en reden.
     In de historie geven EV 100 en EBITDA −10 geen multiple, met een status en reden. Een tweede
     jaar met EV 100 en EBITDA 20 geeft een band van 5× tot 5×, met 5× als laagste waarneming.
     Met alleen het eerste jaar is de band leeg, met reden. De keuze van de verkoop blijft
     invoer van de analist;
   - een opgeslagen run met de vorige reken- en contractversie: `toon` geeft haar opgeslagen
     uitvoer ongewijzigd, zonder omslagpunten (de historische multiples volgen de huidige
     regel); `herhaal` weigert met beide versies; de opgeslagen rij blijft bij beide gelijk;
   - zonder scenario met multipleverkoop, of bij gemengde maten, is de gewogen
     omslagmultiple "niet van toepassing";
   - een kₑ-interval dat onder g zakt, slaat die rasterpunten over; zonder interval is de
     omslag-kₑ "niet van toepassing";
   - een verwijzing naar een minderheidsbelang dat niet in het snapshot staat geeft geen run
     en noemt de verwijzing.
7. De regels van A.3, A.7, A.8, A.9 en A.11 noemen geen aandeel.

**Verwachting, geen faalcriterium:** met de Ahold-invoer van opdracht 8 geeft verkoop tegen
6,36× in alle scenario's K(q) circa €33,05 en IRR 8,22%, en daarnaast negatief tegen 5,54× een
stressverlies van 39,7% (narekening van de LLM-beoordeling,
[§4](../../../project/evaluaties/beoordeling-methode-ahold.md#4-verkoop-op-h) en
[§6](../../../project/evaluaties/beoordeling-methode-ahold.md#6-scenarios)). Het verslag
verklaart een afwijking per scenario uit EBITDA, schuld, cash, beleggingen,
minderheidsbelangen en aandelen.

## Beoordeelbare acceptatie

- Een analist past de regels toe op een ander aandeel zonder iets van Ahold te weten.
- De kₑ-regel volgt de bottom-up bèta van Damodaran; de verkoopregel noemt dat een multiple
  marktafhankelijk is en de economische P[H] een kruistoets.

## Beschermde invarianten

- Snapshots en bewaarde runs veranderen niet; geen leesrun doet een webrequest.
- Test nooit tegen `aimm-dev`.

## Acceptatietest eigenaar

1. De agent draait `scripts/verify-ahold-keten-live.sh` op de branchcode. Verwacht: exit 0 en
   het verslag van Resultaat 6.
2. Erwin leest de gewijzigde regels van bijlage A en `toon` van een variant. Verwacht: hij ziet
   verkoop op H, omslagmultiple en omslag-kₑ en vindt in de regels geen Ahold-keuze.
