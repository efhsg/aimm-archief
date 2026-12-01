# Beoordeling door een beleggingsexpert — op te pakken na de MVP

**Beoordelaar:** Claude Code (Anthropic, Claude Opus 5.5), in de rol van onafhankelijke,
kritische beleggingsexpert, 20 november 2026.
**Getoetste versie:** `main` op `9a22bea`: productdefinitie, MVP met bijlage A, herontwerp
kwaliteit en prijs, catalogus 13 en de todo. Geen tests gedraaid; `aimm-dev` niet bekeken.
**Oordeel:** de methode is sterk (scheiding van V0, P[H] en koopgrens; kwaliteit, prijs en
beslissing apart; blokkades op financiering; omgekeerde toets). Als beleggingsinstrument
leverde AIMM op de peildatum nog niets op: geen rekenkern, geen waardering, geen vastgelegde
these.
**Gebruik:** de punten met status **open** pakken we na de MVP op. Erwin heeft die
volgorde gekozen (21 november 2026). De status geeft de stand van 21 november; werk hem bij
wanneer een punt wordt opgepakt.

## Wat is niet goed

**De moeite zit op de verkeerde plek.** Rekenvoorbeeld voor een bedrijf met een underlying
marge rond 4% (de Ahold-guidance in
[canonical_validatie §2](../aimm_canonical_validatie.md#2-minimale-ahold-gegevenslijst)):

| Fout of keuze | Effect op EBIT |
|---|---|
| Omzet 0,5% fout in de historie | 0,5% |
| Marge-aanname 3,5% in plaats van 4,0% | 12,5% |
| Eindgroei 1% of 2% bij k_e 8% | eindwaarde ongeveer 17% anders |

Toch ging het meeste werk naar het eerste: zes bronregels "esef-leidend", documentbevestiging
van elk leveranciersbedrag, 0,5% tolerantie tussen bronnen en een conflict van 18.404 tegenover
18.403 mln. Sinds 14 november gingen 149 van de 446 commits over bron- en documentcijfers. Voor
de aannames die het oordeel dragen bestond nog geen enkele regel code.

**Het contract wist niet welke versie geldt.** Bijlage A heette "historisch", het herontwerp
regelde de beslisregels, en opdracht 5 zou het opnieuw harmoniseren: drie lagen methode zonder
één uitgevoerde waardering. De gecontroleerde `$waarde` v3-functies werden nog niet gebruikt.

**De catalogus is op Ahold gebouwd.** Elk bedrag is hard EUR (`_eur`), en
`vrije_kasstroom_ahold` en `underlying_bedrijfsresultaat` gebruiken de Ahold-definitie. Micron
(USD, cyclisch) past er niet in zonder verbouwing. Het "industry-aware" uit de definitie bestaat
nog niet.

**De methode is per aandeel zwaar.** Vier scenario's, per kernaanname zes verplichte
onderdelen, een tegenlezing vóór en na de berekening, en een kwartaaltoets op liquiditeit.
Voor een supermarkt met een sterke balans is dat te veel; de methode schaalt niet terug naar
wat het geval vraagt.

## Wat ontbreekt

| Ontbreekt | Waarom het het oordeel verandert |
|---|---|
| Anker voor de disconteringsvoet (risicovrije rente en aandelenpremie) | k_e en g bepalen samen het grootste deel van V0. Zonder marktanker is de rendementseis vrij te kiezen en niet controleerbaar. |
| Het alternatief vooraf (verwacht rendement van index of obligatie op dezelfde datum) | De methode toetst tegen q = 10%, niet tegen wat de index nu levert. Een counterfactual staat alleen achteraf in de definitie (§12). |
| Betaalde belasting en rente in cash; uitgaven voor overnames | De vrije kasstroom per aandeel klopt niet zonder deze posten. Overnames horen bij de herinvestering. |
| Geïnvesteerd kapitaal en ROIC-historie | Herontwerp §3 vraagt wat het bedrijf verdient op het benodigde kapitaal; de catalogus heeft alleen bouwstenen, zonder afleiding en definitie (met of zonder goodwill en leases). |
| Ingekochte aandelen in aantallen | Zonder aantallen is verwatering of krimp per aandeel niet te controleren. |
| Een beslislog | De moat (definitie §26) groeit alleen met de tijd; elke dag zonder vastgelegde these, koers en verwachting is verloren geschiedenis. |
| Positionering en marktgedrag | Bewust buiten de MVP en voor een langetermijnbelegger in een groot fonds verdedigbaar; benoem het als bekende blinde vlek in het rapport. |

## Wat moet echt anders

1. **Draai de volgorde om:** eerst één eenvoudige, volledige Ahold-waardering, dan verfijnen.
   Neem de v3-functies en de voorbeelden van A.12 als tests. Opdracht 5 wordt één pagina.
2. **Laat de data-eisen volgen uit hun gevoeligheid, niet uit de bron.** Documentbevestiging
   (besluit 8) alleen voor de invoer die het oordeel draagt: de basis van marge, capex, leases
   en aantal aandelen. De rest draait op EODHD met een label. Elke nieuwe bronregel vraagt
   eerst: verandert dit V0 of de koopgrens met meer dan een paar procent?
3. **Begin met de beslislog, los van de rekenkern.** Per aandeel per datum: koers, these in drie
   zinnen, de drie dragende aannames met getallen, wat de these ontkracht, en de beslissing.
4. **Voeg het alternatief en het rente-anker toe vóór de eerste koopgrens.**

## Status per punt

| Punt | Status | Waar |
|---|---|---|
| Volgorde omdraaien (anders 1) | verwerkt | opdracht 5 ingekort (`7f1c9d0`); specs 6–8 (`af74e24`) |
| Contractversie | verwerkt in spec | [opdracht 5](../../.ai/features/.archive/05-financieel-contract/spec.md): statustabel, contractversie 2.0 |
| Rente-anker en alternatief (anders 4) | verwerkt in spec | opdracht 5 (k_e-regel) en [opdracht 8](../../.ai/features/.archive/08-ahold-keten/spec.md) (k_e-bronnen, indexrendement) |
| Waarderingsmethoden en wisselbaarheid | verwerkt in spec | opdracht 5 (methoderegel), 6 en 7 (`9d7fefa`, `2973d7c`) |
| Data-eisen naar gevoeligheid (anders 2) | **open** | [Spec omslagafstand per bronwaarde](../../.ai/features/.archive/data-eisen-naar-gevoeligheid/spec.md): elke analyse toont de eerste broncontrole. |
| Catalogus los van Ahold (valuta, definities) | **open** | uiterlijk bij Micron (opdracht 13) |
| Methode terugschalen per geval | **open** | na de MVP, met de ervaring van Ahold en Micron |
| Betaalde belasting en rente, overnames | **open** | kandidaat voor de gegevenslijst van opdracht 10 |
| Ingekochte aandelen in aantallen | **open** | kandidaat voor opdracht 10 |
| Geïnvesteerd kapitaal en ROIC | **open** | na de MVP |
| Beslislog (anders 3) | gepland | in opdracht 19, als aanbeveling per run (besluit 24 november) |
| Positionering en marktgedrag | **open** | na de MVP; tot dan als blinde vlek in het rapport |
