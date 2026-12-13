# Koers · eerste jaartal valt weg en 10 jaar toont geen extra historie

**Status:** open  
**Doel:** elk getoond jaartal is volledig leesbaar. De belegger kan 10 jaar kiezen zodra die keuze oudere opgeslagen koersen laat zien dan 5 jaar.  
**Vereiste kwaliteit:** volg de [principes](../../../CLAUDE.md#principes) en het [schermontwerp](design.md). Behoud de [splitsingsdekking](../.archive/koersreeks-splitsingsdekking/report.md).  
**Vastgelegd:** 14 december 2026 op basis van Erwins schermafbeelding van Overzicht → Koers.

## Symptoom

Bij een slot van € 36,16 op 11 december 2026 en de keuze 5 jaar staat links ‘022’ in plaats van ‘2022’. De knop 10 is zichtbaar terwijl de grafiek maximaal vijf jaar aan gegevens ontvangt.

## Oorzaak

1. [PriceChart](../../../frontend/src/components/overview-insight.tsx) centreert elk SVG-label op 1 januari. Bij een reeks die halverwege december begint, ligt de eerste jaarwisseling minder dan een halve tekstbreedte van de rand. De stapgrootte tussen labels beschermt de buitenranden niet.
2. In hetzelfde bestand geeft `PriceCard` altijd `PERIODS` (1, 3, 5, 10) door. [Evidence](../../../backend/src/aimm/evidence/api.py) gebruikt `_PRICE_YEARS = 5` zowel voor het leveranciersverzoek als voor de uitsnede in `price_summary`. [Overzicht](../../../backend/src/aimm/application/overzicht.py) ontvangt daardoor hooguit vijf jaar. [koersverandering](../../../backend/src/aimm/analytics/overzicht.py) levert ook bij korte historie een sleutel voor 10 jaar. De aanwezigheid van die sleutel bewijst geen extra historie.

## Gewenst gedrag

1. Houd alle jaartallen binnen de tekenruimte en vrij van elkaar, ook na een breedte- of periodewissel. Behoud het eerste jaarlabel. Verplaats alleen de tekst, nooit de bijbehorende koerspunten.
2. Toon **10** uitsluitend als de voor de grafiek beschikbare lokale historie meer dan vijf kalenderjaren bestrijkt én het tienjaarsvenster minstens één oudere bruikbare slotkoers toevoegt. Precies vijf jaar is onvoldoende. Gebruik de werkelijke handelsdatums en dezelfde venstergrenzen als de koerskaart. Een telling van kalenderlabels of koersregels volstaat niet.
3. Laat Overzicht voor die keuze maximaal tien jaar uit de al opgeslagen reeks benutten. Houd de gewone importtermijn en andere afnemers van `price_summary` intact. Vermijd een tweede berekening van financiële perioden in de browser. Zonder extra historie blijven de bestaande keuzes 1, 3 en 5 over.
4. Houd 5 jaar als beginstand. Vervalt 10 bij een ander aandeel of na het bijwerken, val dan meteen terug op 5. Knop, lijn, aflezing en koersverandering volgen hetzelfde venster. Toon bij minder dan tien jaar de feitelijke begindatum.
5. **Wat Erwin ziet:** in het gemelde voorbeeld begint de as met ‘2022’. Bij maximaal vijf jaar historie staan alleen 1, 3 en 5 boven de grafiek.

## Acceptatie

- `sh scripts/check.sh` slaagt. Controleer met vaste lokale proefgegevens zonder live-import.
- Open de koerskaart met slotkoersen van 13 december 2021 t/m 11 december 2026 op 1.280 en 375 px. ‘2022’ is volledig zichtbaar. Alle zichtbare jaarlabels vallen met hun hele tekstvak binnen de x-as en overlappen elkaar niet. Controleer ook een laatste koers begin januari en wissel van breedte.
- Bij een laatste koers op 10 december 2026 en een eerste op 10 december 2021 of later ontbreekt 10. Voeg een bruikbare koers van 9 december 2021 toe. Nu is 10 beschikbaar en verschijnt die extra koers alleen in het langere venster. Bij keuze 10 staat ‘sinds 9 dec 2021’ bij de verandering.
- Wissel vanuit 10 naar het kortere dossier. De selectie en grafiek staan op 5. Bij een oudere onbewezen splitsingsbreuk verschijnt geen rendement over de breuk. De eerdere vijfjaarsweergave blijft bruikbaar.

## Beschermde invarianten

Ruwe koersen, aandelenbasis, koersdatum, historische analysepunten, grenssignalen en de regels voor ontbrekende dekking blijven behouden. Een langere reeks verandert de kortere vensters niet. Geen leveranciersaanroep bij openen of wisselen van periode.

## Buiten deze opdracht

Geen uitbreiding van de standaardimport naar tien jaar, geen historische aanvulactie en geen herontwerp van de overige kaarten.

## Reparatie

De jaarlabels stonden gecentreerd op de jaarwisseling zonder ruimte voor de buitenste cijfers. De kaart begrenst nu de tekstpositie binnen de x-as en laat tussenlabels weg als ze elkaar raken. De koerspunten en aanwijzer behouden hun tijdschaal.

De lokale uitsnede volgde de importtermijn van vijf jaar en de kaart bood altijd 10 aan. Alleen Overzicht leest nu maximaal tien jaar uit de opgeslagen reeks. De backend levert 10 alleen als de getekende historie meer dan vijf kalenderjaren beslaat en het venster een oudere slotkoers toevoegt. De kaart gebruikt de begin- en periodegegevens van de backend, valt bij wegvallen van 10 terug op 5 en toont splitsingsbreuken binnen het gekozen venster.

De regressietest `test_koersverandering_per_periode_met_feitelijk_bereik` faalde eerst op de aanwezige sleutel 10 bij precies vijf jaar. Hij controleert ook de extra koers van 9 december 2021, het ongewijzigde vijfjaarsresultaat en het ontbreken van rendement over een onbewezen splitsing.

Met vaste lokale gegevens heb ik in Chromium de SVG-tekstvakken gemeten op 375 en 1.280 px, licht en donker, ook na breedtewissels en met een laatste koers begin januari. Alle labels bleven binnen de as en vrij van elkaar. Het decembervoorbeeld begon met ‘2022’. Ik controleerde ook ‘sinds 9 dec 2021’, de aflezing van die koers, de terugval naar 5 bij een dossierwissel en ‘10 jaar’ bij een volledig venster.

### R1-F1 · Historie uit opeenvolgende imports

De ruimere uitsnede keek alleen in de laatste geslaagde levering. Daardoor verdween een handelsdag uit Overzicht zodra het vijfjaarsvenster van de leverancier opschoof.

Evidence vult voor Overzicht de actuele vijfjaarsreeks aan met lokaal opgeslagen slotkoersen vanaf de tienjaarsgrens tot vóór de vijfjaarsgrens. Per handelsdag telt de recentste beschikbare slotkoers uit geslaagde imports van dezelfde notering en valuta. Het actuele slot en de kortere vensters blijven afkomstig uit de laatste geslaagde levering. De bestaande splitsingsberekening verwerkt de samengevoegde reeks.

De PostgreSQL-test `test_overzicht_benut_oudere_slotkoersen_uit_eerdere_imports` gebruikt drie overlappende proefleveringen. Eerst kwamen alleen de twee koersen van de laatste levering terug. Na de wijziging komen ook de twee oudere koersen mee. De test controleert de nieuwste waarde per handelsdag, beide venstergrenzen en het behoud van de kortere reeks.
