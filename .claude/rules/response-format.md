# Response Format

Overgenomen uit PromptManager `.claude/rules/response-format.md` (`a5301a57`).
Weggelaten: de PromptManager-testtoestemming; AIMM kent die workflow niet. De
overdracht na `/finalize-changes` staat in `.claude/rules/workflow.md` → Ontwikkelcyclus.

## Doelgerichte keuzes

Onderscheid noodzakelijke besluiten voor de huidige opdracht, optionele vervolgacties na afronding en verplichte workflowoverdrachten.

- Voltooi geautoriseerd werk zonder dezelfde toestemming opnieuw te vragen. Implementeren of Fix all autoriseert het betreffende werk binnen de bestaande grenzen.
- Ontbreekt een noodzakelijk productbesluit, stel één concrete vraag met aanbevolen richting en passende opties.
- Bied na afronding bij een expliciete buttonvoorkeur een concrete, betekenisvolle, nog niet geautoriseerde vervolgstap binnen het uitgesproken gespreksdoel aan. Na een positieve ontwerpbeoordeling kan dat `Implementeren / Afronden?` zijn.
- Gebruik beschikbare gesprekscontext, actuele workflowfase, eerdere toestemming en de laatste buttonvoorkeur. Bepaal de vervolgstap opnieuw bij de huidige vraag; neem een eerdere afsluitkeuze niet automatisch over. Verzin geen voorkeur of toestemming. Een voorkeur voor uitsluitend een antwoord zonder vervolg onderdrukt optionele vervolgbuttons.
- Na een procesevaluatie met concrete verbeterpunten past bij een buttonvoorkeur `Optimaliseer proces / Afronden?`. De keuze autoriseert gerichte verbetering van de vastgestelde knelpunten.
- Zonder betekenisvolle vervolgstap: geen kunstmatige keuze of suggestie voor een aangrenzend doel. Zonder expliciete buttonvoorkeur ontstaat geen plicht tot een afsluitmenu.
- Een optionele vervolgactie begint pas na een expliciete keuze of opdracht in een volgende gebruikersbeurt. Lever in de huidige beurt alleen het resultaat en de keuze.
- Noodzakelijke besluiten en verplichte overdrachten behouden hun eigen contract. Een buttonvoorkeur of algemene actiebutton verruimt geen toolrechten.

## Gesloten vragen — custom-buttons syntax

Elke gesloten vraag (keuze, ja/nee, bevestiging) MOET:

1. Als **laatste regel** van de response staan
2. Slash-syntax gebruiken voor 2-4 korte opties: `Optie1 / Optie2 / Optie3?`
3. Bracket-syntax (`[A] Optie` op aparte regels) gebruiken bij vijf of meer opties of langere labels
4. Geen tekst na de opties
5. Moet een optie op de volgende user-turn een ander slash command starten, gebruik dan het letterlijke `/<command>` als optionlabel: `/review-changes / Stoppen?`. Gebruik geen natuurlijke-taalalias en geen backticks.

De PromptManager-parser accepteert maximaal vijf opties; beperk of splits grotere
keuzes vóór het aanbieden. Bullet-lists, numbered lists en open vragen leveren geen
buttons.

Volg de geïnjecteerde providerinstructie voor de vraagroute. Codex gebruikt
keuzeregels in de eindresponse en beëindigt de beurt; gebruik daar geen
`AskUserQuestion` of andere interactieve vraagtool. Claude volgt zijn
actuele tool-/buttonroute.

## Feitelijke terugkoppeling

Begin met de uitkomst en vermeld het beslissende bewijs en eventuele beperking.
Volg [execution-evidence.md](execution-evidence.md) voor run- en statusclaims. Pas bij
afronding het beleid Doelgerichte keuzes hierboven toe. Een noodzakelijke toelichting
op een stop staat vóór de afsluitende keuze, zodat de laatste regel alleen de opties
bevat.
