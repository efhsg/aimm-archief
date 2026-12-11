# Design aannames in beeld

Bij een verschil wint de [spec](spec.md); [ui.md](../../../.claude/rules/ui.md) wint voor tokens, componenten en tekst.
Canvas: [AIMM-canvas](https://claude.ai/artifact/AsvuQuQctxWdqC2rELB8B7), pagina Aannames, borden ‘Aannames ·
analysepagina · ASML 11 dec’ (1280 px) en ‘Aannames · telefoon’ (375 px). De getallen daar zijn ASML van 11 december.

## Plek

Een eigen sectie ‘Aannames’ op de analysepagina, direct onder ‘Scenario’s’ en de rendementsbalk. De tabel Normen
verdwijnt uit het rijtje onder ‘Scenario’s’; ‘Afwijkingen van de basislijn’ verdwijnt uit het ingeklapte deel.
‘Scenario’s’, de tegels, ‘These en tegenbewijs’ en ‘Meer gegevens’ blijven.

## Sectie, van boven naar beneden

1. **Kerncijfer.** Gewogen rendement groot (`--fs-6`, mono), daarnaast ‘gewogen rendement tegen jouw eis van 9,0%:
   1,4 procentpunt tekort’. Boven de eis: ‘… procentpunt boven je eis’.
2. **Jouw beslissing.** De bestaande `Table` Normen, ongewijzigd; daaronder `.muted` ‘Horizon 5 jaar, standaard.’
3. **Omzetgroei per scenario tegen het huidige tempo.** Lijngrafiek jaar 1–5, één lijn per scenario met de naam aan
   het eind van de lijn (kleur draagt geen betekenis zonder tekst), Basis dikker. Twee stippellijnen met label:
   ‘12 mnd 22,5’ en ‘2025 15,6’. Nullijn zichtbaar. Toegankelijke naam met alle waarden. Ontbreekt een anker, dan
   geen lijn en één `.muted` regel met de reden.
4. **Aannames per scenario.** `Table` in `table-box`. Kolomgroepen ‘Bedrijf’ (omzetgroei, EBIT-marge, investeringen)
   en ‘Prijs’ (verkoop op, kₑ eindwaarde); eenheid één keer in de kop. Rijen:
   - ‘Anker nu’ en ‘Anker boekjaren’: lichte achtergrond, alleen getallen; een lege cel zegt ‘geen bron’,
     ‘ontbreekt’ of ‘niet van toepassing’ in cursief.
   - ‘Let op’: korte tekst onder de kolom waar het om gaat, kleur van `badge-warn` zonder badge.
   - De vier scenario’s, Basis vet; jaarreeksen als ‘5 · 12 · 10 · 8 · 6’, marge als ‘37 → 38’.
   - ‘Gewogen’ vet. ‘KOPEN als’ volgt de stijl van de bestaande omslagregel.

   In de kolomkop Kans: link ‘wijzigen’ naar ‘Nieuwe analyse’. Onder de tabel: de inkoopmelding met `badge-warn`
   ‘vraagt aandacht’, en `.muted` de uitleg van ‘12 mnd’, ‘kₑ’ en de vaste regels van AIMM.
5. **Wat het tekort zou opheffen.** Bij tekort een `Table` met Aanname · Waarop gebaseerd · Waarom deze keuze · Wat het
   oordeel wijzigt. Een ontbrekend tegenargument staat er in cursief.

## Telefoon (375 px)

Kerncijfer als eerste kaart; dan Jouw beslissing als lijst; per scenario één kaart met de aannames onder elkaar en het
anker eronder, Basis open en de andere drie ingeklapt met hun kans en rendement in de kop; ‘Let op’ staat bij de
regel waar het om gaat; bij tekort volgt de tekortsectie. De grafiek staat onder het kerncijfer, op volle breedte.
