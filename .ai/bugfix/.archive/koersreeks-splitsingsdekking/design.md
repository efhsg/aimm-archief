# Overzicht · Koers bij beperkte splitsingsdekking

Volg het [bugfixrapport](report.md), de [bestaande koerskaart](../../../features/.archive/05-overzicht-kwaliteit-prijs/design.md) en de [huisstijl](../../../../.claude/rules/ui.md). Behoud de kaart en periodekeuze.

| Stand | Grafiek | Melding onder de grafiek |
|---|---|---|
| Volledig gedekt | Bestaande lijn en beschikbare grenzen | Geen |
| Dekking tot 9 dec, slot 10 dec | Lijn tot en met 9 dec. Losse slotkoers van 10 dec boven de grafiek | ‘Koersen tot en met 9 dec 2026. Splitsingsgegevens voor 10 dec 2026 ontbreken.’ |
| Geen geslaagde levering | Alleen laatste slot en datum | ‘Voor deze notering zijn nog geen splitsingsgegevens opgehaald.’ |
| Verhouding onbekend | Onderbreek de lijn op de ex-datum. Markeer de breuk met datum. Geef elk deel zijn eigen koersbasis | ‘Splitsing op 9 dec 2026. De verhouding ontbreekt.’ |
| Aanvulling mislukt | Behoud alle vergelijkbare delen en het laatste slot | ‘Splitsingen bijwerken mislukt.’ Toon de laatste gedekte dag indien bekend. |

- Toon één toepasselijke melding in de kaart met **Naar Bedrijfsdata**. Daar werkt **Splitsingen → Importeren** ook als de gewone vervaltermijn nog loopt. Laat de bestaande importstatus het resultaat tonen.
- Bij een gedeeltelijke reeks vermeldt de koersaflezing altijd de werkelijke datum. Geen procentuele verandering voor een periode die over een breuk of ongedekt einde loopt. Trek de aanwijzer en grenslijnen niet door een gat. Eén bewezen punt blijft een punt.
- Blijft in de gekozen periode geen lijn over, toon dan het losse slot met de reden. Na geslaagd herstel vervalt de waarschuwing zodra Overzicht de bijgewerkte gegevens leest.
- Op 375 en 1.280 px zijn de oorzaak en herstelactie zichtbaar zonder horizontaal scrollen. Geef onderbrekingen ook in tekst aan.
