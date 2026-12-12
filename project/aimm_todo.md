# AIMM — Todo

**Datum:** 12 december 2026

**Doel:** AIMM geeft voor elk EU- en VS-aandeel automatisch een kwaliteits- en prijsoordeel dat
de controle (`/controleer-analyse`) overeind laat.

**Werkwijze:** analyse, controle, de zwaarste bevinding oplossen, opnieuw. Op deze lijst komt
alleen wat een oordeel kan veranderen (een bevinding Hoog of Midden uit een controle, of een stap
die Erwin kiest) en wat geheimen of data beschermt, want dat vindt geen controle. Hooguit zeven open regels, de bovenste eerst; een punt met een trigger hoort hier
niet, want de volgende controle vindt het terug. Afvinken pas als resultaat en controle bewijs
hebben; afgevinkte regels gaan bij de volgende opruiming naar het [archief](aimm_todo_archief.md),
waar ook de lijst tot 12 december staat. Specs op schijf (05, 06, 13 en verder) komen hier pas
als Erwin ze kiest.

**Stand op `main` (12 december):** aimm-dev draait op `8d27d64f`
(`artifacts/release-20261212T100050Z.log`). Migratie 0050, catalogusversie 26,
normalisatieversie 7, rekenversie 24, contractversie 3.0.

## Open

- [x] **Controle ASML (M1): EV/EBITDA op één grondslag.** Elke TTM-stroom staat op de grondslag van het boekjaar dat telt; wijkt EODHD meer dan 0,5% af, dan herschaalt het snapshot met melding. ASML in de proef: EBIT ×1,0666, afschrijvingen ×1,3966, EV/EBITDA bij P0 25,8× in plaats van 27,3×. Run 477, proef AKKOORD, live op 12 december (`c4b6489c`). [Rapport](../.ai/bugfix/.archive/ttm-op-grondslag-boekjaar/report.md)
- [x] **Controle ASML (M3): kasbasis uit de verslaggevingsstandaard.** De kasbasis volgt uit IFRS 16.50(a) of ASC 842-20-45-5; daarmee rekenen vrije kasstroom, kasconversie en kasbrugtoets. ASML 2025 in de proef: vrije kasstroom €10.912,9 mln, kasconversie 1,069, kasbrugtoets afwijkend (jaar 1 Basis wijkt meer dan 10% af van 2025). Run 480, proef AKKOORD, live op 12 december (`1bf69445`). [Rapport](../.ai/bugfix/.archive/kasbasis-uit-de-standaard/report.md)
- [x] **Stap 4b — analyse alleen uit het snapshot.** Eerste analyse en aanbeveling krijgen alleen de passages die het snapshot citeert; `aanbevelingspassages`, de 300.000-grens en de extra zoekbeurt zijn weg, en de brontoets weigert een bron buiten het snapshot. ASML in de proef: 15 passages voor 15 vindplaatsen, geen zoekrun, vier bronnen met snapshotcitaat. Run 481, proef AKKOORD, live op 12 december (`601a768b`). [Verslag](../.ai/features/.archive/documentketen-4b-analyse-uit-snapshot/implementation/report.md) · [Spec](../.ai/features/.archive/documentketen-4b-analyse-uit-snapshot/spec.md) · [B4](evaluaties/documentketen.md#besluiten)
- [ ] **Controle ASML 12 dec (M1): de aanbeveling kent P0 niet.** Het advies schrijft "P0 ontbreekt"; `M` in `application/aanbeveling_prompt.py` geeft K(q), houdprijs en IRR, maar niet P0. Oplossing: P0 met koersdatum en valuta in `M`. Verandert het oordeel naar verwachting niet. [Verslag ASML](../artifacts/controle/ASML-2026-12-12/verslag.md) (lokaal)
- [x] **Controle LULU 12 dec (H2) en ASML 12 dec (M2): variant zonder verouderde verklaringen.** Een variant houdt de kasbrugverklaring van haar ouder alleen bij dezelfde kasbrugberekening en neemt op een ander snapshot geen lacunes van de agent over; Lululemon nr. 3 adviseerde HOUDEN op een verklaring uit nr. 1 en 2. Run 483, live op 12 december (`0e62c6a4`). [Rapport](../.ai/bugfix/.archive/variant-zonder-oude-verklaringen/report.md) · [Verslag LULU](../artifacts/controle/LULU-2026-12-12/verslag.md) (lokaal)
- [x] **Controle LULU 12 dec (H1): snapshot op actuele bedrijfsdata.** Fundamentals en SEC-feiten zijn één dag actueel, en "Snapshot maken" importeert eerst wat verouderd is; het Lululemon-snapshot miste het Q3-bericht van 9 december. Run 485, live op 12 december (`df94296b`); de acceptatieproef gaf geen stappen terug, acceptatie op servercontroles en review. [Rapport](../.ai/bugfix/.archive/snapshot-op-actuele-bedrijfsdata/report.md) · [Verslag LULU](../artifacts/controle/LULU-2026-12-12/verslag.md) (lokaal)
- [x] **Controle ASML 12 dec, ronde 2 (M2): eindfase op de kₑ van de run.** V0 rekent de eindwaarde met een terminale kₑ die het model per scenario kiest (ASML 10–13%, zonder bron), terwijl de omslag-kₑ die al door één kₑ vervangt en het rapport "bij kₑ 9,5%" toont. Oplossing: de eindfase rekent met de kₑ van de run en `terminaal.eigenvermogenskosten` verdwijnt als aanname. ASML: V0 €512 wordt circa €572; het oordeel verandert hier niet, bij V0 dicht bij P0 wel. Run 487, live op 12 december (`02496a9d`). [Rapport](../.ai/bugfix/.archive/eindwaarde-op-de-ke-van-de-run/report.md) · [Verslag ASML](../artifacts/controle/ASML-2026-12-12/verslag-ronde2.md) (lokaal)
- [x] **Snapshot opent op de nieuwste bruikbare kwartaalbalans.** Is de nieuwste kwartaalrij onbruikbaar (Lululemon 31 oktober: geen valuta bij EODHD), dan opent het snapshot op het vorige kwartaal met TTM en een melding, niet op het boekjaareinde. Lululemon nr. 4: opening 31 juli 2026, advies KOPEN. Run 490, live op 12 december (`e3c8b166`). [Rapport](../.ai/bugfix/.archive/opening-op-nieuwste-bruikbare-kwartaalbalans/report.md)
- [ ] **Controle LULU 12 dec (M1): EV/EBITDA bij P0 valt terug op het boekjaar.** Ontbreken kortlopende beleggingen in de kwartaalbalans, dan rekent `_ev_bij_p0` in `analytics/_run_input.py` de multiple bij P0 op het boekjaar in plaats van TTM; Lululemon nr. 4: 3,9× in plaats van circa 4,6×. Oplossing: ontbrekende kortlopende beleggingen tellen bij P0 als nul, met melding. Verandert het oordeel bij Lululemon niet; bij een multiple dicht bij de exitaanname wel. [Verslag LULU](../artifacts/controle/LULU-2026-12-12/verslag.md) (lokaal)
- [ ] **Trage leesrequests: opslaan bij normaliseren.** Leesroutes openen bij elk request ruwe leveringen en normaliseren ze opnieuw; in één proces wachten requests daardoor 6 tot 14 s tijdens imports. Oplossing: alleen de normalisatiestap leest een ruwe levering; wat het leespad nodig heeft, staat in tabellen. Verandert geen oordeel; keuze Erwin, 12 december. [Rapport](../.ai/bugfix/trage-leesrequests/report.md)
