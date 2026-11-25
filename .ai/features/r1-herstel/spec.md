# R1-herstel — Leesbare beslisuitkomsten

**Doel** — Rekenversie 5 maakt drie opgeslagen uitkomsten van R1 economisch juist leesbaar, en Analyse toont of
een gevoeligheid de modelzone omslaat. Dit geldt voor elk aandeel.
**Vereiste kwaliteit** — Wijzig alleen de genoemde regels. Alle andere v4-uitkomsten blijven gelijk bij gelijke invoer
binnen [A.13](../../../project/aimm_mvp.md#a13-op-te-slaan-uitvoer-en-aansluitcontroles), statussen exact.
**Vereist** — [R1](../.archive/r1-rekenregels-skill/spec.md) (rekenversie 4).

## Resultaat

1. **Netto uitkeringsrendement.** Totaal = dividend per aandeel / P0 + (bruto inkoop − uitgifte) / beurswaarde.
   Gebruik voor inkoop het bruto transactiebedrag. Het Evidence-begrip `inkoop_eigen_aandelen` is al netto.
   Voeg aan `uitkeringen` de component `uitgifte` toe met dezelfde velden als `inkoop`. Tel elke transactie eenmaal.
   Een emissie tegen geld telt voor het aantal geplaatste aandelen × uitgifteprijs. Een aandelenbeloning telt voor het aantal
   aan personeel geleverde aandelen (ook uit eigen voorraad) × beurskoers op de leveringsdatum. Een kasbeloning telt voor nul.
   Onderbouw ook een nul. Bij aangekondigde bedragen geldt de gedocumenteerde omvang van het programma voor de gekozen
   jaarperiode, inclusief de onderbouwde referentieprijs bij een voorgenomen aandelenlevering.
   Dividend, inkoop en uitgifte dekken dezelfde jaarperiode en hebben dezelfde grondslag (gerealiseerd of aangekondigd).
   Hun bron moet uiterlijk op de koersdatum van P0 beschikbaar zijn. Beurswaarde heeft een bron en geldt op die koersdatum.
   Bewaar componenten, netto inkoop (ook negatief), netto-inkooprendement en totaal. Bij ontbrekende of onvergelijkbare
   invoer krijgt elke getroffen uitkomst een status en reden. Bewaar de bruikbare deeluitkomsten.
2. **Percentielband.** `historical_distribution` bewaart `niet_overlappende_vensters` = ⌊aantal jaren / H⌋.
   Vanaf 30 niet-overlappende vensters worden p10 en p90 berekend over **alle rollende H-jaarsvensters** met de
   bestaande interpolatie. Daaronder blijven beide leeg en noemt `limitation` het aantal niet-overlappende vensters.
   Min, max, gemiddelde en verliesfrequentie volgen dezelfde rollende reeks als in v4.
3. **Namen die zeggen wat ze meten.** `modelverlieskans` heet `gewicht_verliesscenarios`; `modelverdeling.mean`
   heet `modelverdeling.gewogen_irr`. De waarden blijven gelijk.
4. **Analyse.** Toon het opgeslagen totaal in v5 als ‘Netto uitkeringsrendement’ met jaarperiode en grondslag, in v4
   als ‘Bruto uitkeringsrendement’. Toon het percentage of de opgeslagen status met reden. Onder Modelzone staat
   voor v4 en v5 per opgeslagen gevoeligheid de naam, gewogen IRR en modelzone, elk resultaat met eigen waarde of
   status en reden. Markeer ‘andere zone’ uitsluitend bij twee ingevulde, verschillende zonelabels. V3 houdt de
   bestaande versiemelding. Volg de [UI-regels](../../../.claude/rules/ui.md).
5. **Versie.** Nieuwe runs krijgen rekenversie 5. V4-runs blijven leesbaar en ongewijzigd; `herhaal` weigert ze
   met de bestaande versiemelding.
6. **Bijlage A.** Leg in A.13 regels 1–3 vast met ‘Geldig · afwijking van skill’, reden, toepassingsgrens en
   tolerantie.

## Meetbare acceptatie

1. Gebruik voor Resultaat 1 P0 €100, jaardividend €3, bruto inkoop €500 en beurswaarde €10.000.
   Twee gratis aan personeel geleverde aandelen met beurskoers €50 op de leveringsdatum geven uitgifte €100,
   netto inkoop €400 en totaal exact 0,07. Een emissie van 12 aandelen à €50 geeft −€100 en exact 0,02.
   Bevestigde nuluitgifte geeft exact 0,08. Ontbrekende uitgifte, een afwijkende dividend- of uitgifteperiode,
   gemengde grondslagen en beurswaarde zonder bron of één dag te laat geven een leeg totaal met status en reden.
   Bij P0 op 2 november en snapshot op 4 november maakt een pas op 3 november gepubliceerde inkoop het totaal
   onbruikbaar. Controleer in elk faalgeval de nog bruikbare componenten.
2. Bij H = 3 geven 40 jaren 38 rollende en 13 niet-overlappende vensters, lege percentielen en een reden met 13.
   Met 90 jaren (de eerste negen elk +33,1%, de overige 0%) opent de drempel bij 30. Over de 88 rollende vensters
   zijn p10 = 0% en p90 = 3% binnen A.13. Bij H = 1 openen 30 jaren de band en blijven bij 29 beide percentielen leeg.
3. Vergelijk de gedeelde paden van een v5-run op v4-proefinvoer binnen A.13. Vergelijk hernoemde waarden onder
   hun nieuwe naam en zonder de oude sleutel. Alleen de gewijzigde uitkomsten in Resultaat 1–2 mogen afwijken.
   Een bestaande v4-run leest ongewijzigd en `herhaal` geeft de versieweigering. Bij v5 geeft `herhaal` nul verschillen.
4. Vergelijk bij centrale zone KOPEN twee gevoeligheden. HOUDEN krijgt ‘andere zone’. De geblokkeerde gevoeligheid
   toont ‘geblokkeerd’ en de opgeslagen reden, zonder die markering. Controleer ook het bruto label bij v4 en het netto label bij v5.
5. `sh scripts/check.sh` slaagt.

## Beoordeelbare acceptatie

Erwin herkent de zoneomslag en de financieringsblokkade afzonderlijk en ziet voor welke periode en grondslag het netto rendement geldt.

## Beschermde invarianten

Modelzone, q-toets, koopadviestoelating en alle andere rekenregels blijven gelijk; Resultaat 4 is weergave, geen
poort. Bestaande runs en aanbevelingen blijven ongewijzigd. De rekenkern blijft vrij van webrequests, database en
imports uit andere modules.

## Acceptatietest eigenaar

`sh scripts/verify-ahold-keten-live.sh --acceptatie` bereidt een Ahold-run met uitgifte, centrale zone KOPEN en
twee gevoeligheden voor (HOUDEN en een financieringsblokkade). Het script toetst via HTTP versie 5, het netto totaal
tegen de proefinvoer binnen A.13 en beide gevoeligheden met hun status en reden. Het meldt run-URL en netto percentage
op schermprecisie. Erwin opent Analyse en vergelijkt het getoonde percentage, de zoneomslag en de blokkadereden.

## Buiten deze opdracht

Normen gekoppeld aan de risicovrije rente, de eigen projectieketen uit brondata en het rapport (R2). Periode en
grondslag per uitkeringscomponent toont R2.
