# Design aannames in beeld

Bij een verschil wint de [spec](spec.md); [ui.md](../../../../.claude/rules/ui.md) wint voor tokens, componenten en tekst.
Canvas: [AIMM-canvas](https://claude.ai/artifact/AsvuQuQctxWdqC2rELB8B7), pagina Aannames, borden ‘Aannames in beeld ·
widgets · ASML 11 dec’ (1280 px) en ‘Aannames in beeld · telefoon’ (375 px). De getallen daar zijn ASML van 11 december.

## Plek

Een eigen sectie ‘Aannames’ op de analysepagina, direct onder ‘Scenario’s’. De uitkomstschaal vervangt de
rendementsbalk; de tabel Normen verhuist naar ‘Jouw beslissing’; ‘Afwijkingen van de basislijn’ verdwijnt.
‘Scenario’s’, de tegels, ‘These en tegenbewijs’ en ‘Meer gegevens’ blijven.

## Overzicht eerst

Open staan alleen de uitkomstschaal en de stroken. Onderbouwing komt met één klik op een stip; de rest is ingeklapt
volgens ui.md (kop, één titelregel met de kern, pijltje). Tekst staat alleen naast een strook, hooguit één zin.

## Widgets

1. **Uitkomstschaal.** Kop: gewogen rendement en ‘x pp onder/boven jouw eis’. Horizontale as in procent, vlakken
   VERKOPEN · HOUDEN · KOPEN met lijnen op houdgrens en eis; zonenamen onder de as. Vier stippen met de letter van het
   scenario (N, T, B, P) op hun rendement, oppervlak naar kans, waarde erboven. Pijl en waarde op het gewogen
   rendement. Toegankelijke naam met alle waarden.
2. **Aanname-strook.** Eén rij per aanname: links naam, eenheid en de afstand tot KOPEN (‘KOPEN bij ≈ +7%’; zonder
   omslag `.muted`), de eerste met `badge-neutral` ‘dichtst bij omslag’; midden de strook, rechts hooguit één zin.
   Eén legenda boven de stroken: scenario, nu, eigen historie, KOPEN. In de strook: as met getallen, scenario-stippen met
   letter (Basis iets groter, met zijn waarde eronder; de andere waarden bij focus of hover), stippellijn ‘nu …’ voor het anker, licht vlak met label voor de eigen historie, ruit
   ‘KOPEN …’ bij tekort, open stip voor de gewogen waarde waar de API die levert. Gelijke waarden staan als cluster
   met één label (‘alle vier 8,3’); één klik opent het paneel met alle vier. ⚠ en de tekst ervan in `--warn`, zonder
   badge. Scenario’s in één kleurtoon (licht naar donker, Basis donkerst, lichte stippen met rand), altijd met letter;
   `--err`, `--warn` en `--ok` alleen voor de zones. Klikvlak minstens 32 px rond elke stip. Tekst in de grafieken
   minstens `--fs-1`; kleuren uit de tokens, ook in donkere modus. De kansstrook is een gestapelde balk 100% met de omslag als gestippeld vak en
   een link ‘wijzigen’.
3. **Onderbouwing.** Een klik op een stip opent onder die strook één paneel met anker, reden, wat het oordeel
   wijzigt en tegenargument, en ‘sluiten’. Eén paneel tegelijk; de gekozen stip krijgt de focusring.
4. **Ingeklapt.** ‘Groei per jaar’ (lijngrafiek, één lijn per scenario met naam aan het eind, stippellijnen voor
   de laatste twaalf maanden en het laatste boekjaar), ‘Overige aannames’, ‘Jouw beslissing’ (bestaande `Table`
   Normen en ‘Horizon 5 jaar, standaard.’).

## Telefoon (375 px)

Dezelfde widgets op volle breedte, onder elkaar: uitkomstschaal (zonder de naam HOUDEN in het smalle vlak), dan de
stroken met naam en effect erboven en de zin eronder, dan de ingeklapte delen. Een tik op een stip opent het paneel.
