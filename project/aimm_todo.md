# AIMM — Todo

**Datum:** 12 december 2026

**Doel:** AIMM geeft voor elk EU- en VS-aandeel automatisch een kwaliteits- en prijsoordeel dat
de controle (`/controleer-analyse`) overeind laat.

**Werkwijze:** analyse, controle, de zwaarste bevinding oplossen, opnieuw. Op deze lijst komt
alleen wat een oordeel kan veranderen: een bevinding Hoog of Midden uit een controle, of een stap
die Erwin kiest. Hooguit zeven open regels, de bovenste eerst; een punt met een trigger hoort hier
niet, want de volgende controle vindt het terug. Afvinken pas als resultaat en controle bewijs
hebben; afgevinkte regels gaan bij de volgende opruiming naar het [archief](aimm_todo_archief.md),
waar ook de lijst tot 12 december staat. Specs op schijf (05, 06, 13 en verder) komen hier pas
als Erwin ze kiest.

**Stand op `main` (12 december):** aimm-dev draait op `d249e44b`
(`artifacts/release-20261211T225614Z.log`). Migratie 0050, catalogusversie 26,
normalisatieversie 7, rekenversie 23, contractversie 3.0.

## Open

- [ ] **Controle ASML (M1): EV/EBITDA nu op de grondslag van het boekjaar.** De multiple op de peildatum rekent met US-GAAP-kwartaalcijfers van EODHD, de historische band en de verkoopmultiple met IFRS; ASML staat nu op 27,3× in plaats van circa 25,0×, en de gewogen IRR daalt op gelijke basis van 13,5% naar circa 11,5%. Oplossing: de laatste twaalf maanden als boekjaar plus dit jaar tot nu min dezelfde periode vorig jaar, uit de bron van het boekjaar; een verschil in grondslag wordt een melding. [Verslag ASML](../artifacts/controle/ASML-2026-12-11/verslag.md) (lokaal)
- [ ] **Controle GOOGL (M1): langlopende verhandelbare beleggingen in de EV-brug.** Beoordeel en voeg langlopende financiële beleggingen als EV-post toe naast kortlopende beleggingen in historie en verkoop tegelijk (GOOGL $135,2 mrd; AAPL $80,2 mrd). [Verslag GOOGL](../artifacts/controle/GOOGL-2026-12-09/verslag.md) (lokaal)
- [ ] **Controle Ahold (M2): bèta uit dezelfde bron als rf en ERP.** Kies voor EUR-aandelen bèta, rf en ERP uit één samenhangende studie (ValueTrust) of toon het verschil met Damodaran op V0. [Verslag Ahold](../artifacts/controle/AD-2026-12-08/verslag.md) (lokaal)
- [ ] **Controle ASML (M3): kasconversie en rendement op kapitaal als rekenuitkomst.** De kwaliteitskant heeft geen vrije kasstroom tegenover nettowinst en geen rendement op geïnvesteerd kapitaal, terwijl het snapshot de posten heeft (ASML 2025: vrije kasstroom €11,1 mrd, 109% van de nettowinst). Herhaling van M4 uit de controle van 8 december; ROIC staat ook open in de [beoordeling door een beleggingsexpert](evaluaties/beleggingsexpert.md). [Verslag ASML](../artifacts/controle/ASML-2026-12-11/verslag.md) (lokaal)
- [ ] **Stap 4b — analyse alleen uit het snapshot.** `aanbevelingspassages`, de 300.000-grens en de extra zoekbeurt vervallen; adviesbronnen verwijzen naar snapshotwaarden met citaat. Na 4a. Daarmee vervalt ook het zoekpad van de aanbevelingsopdracht. [B4](evaluaties/documentketen.md#besluiten)
- [ ] **Kwartaalopening zonder werkkapitaalposten.** Na ‘Openingswerkkapitaal volgt de ratio’: laat de eis van vijf posten, de terugval op de jaarbalans en de lezersvraag voor werkkapitaalposten vervallen; kas en schuld volstaan voor een kwartaalopening. Wijzigt welke snapshots op een kwartaal openen. [Rapport run 471](../.ai/bugfix/.archive/opening-werkkapitaal-volgt-ratio/report.md)
- [ ] **Kansstrook zonder KOPEN-omslag.** Wijst het omslaggewicht alleen naar VERKOPEN, dan zegt de kansstrook nu ‘omslag nog niet gerekend’; toon ‘geen omslag naar KOPEN · VERKOPEN bij +x pp <scenario>’ (proef run 456: +19,2 pp Negatief). [Spec aannames in beeld](../.ai/features/.archive/aannames-in-beeld/spec.md)
