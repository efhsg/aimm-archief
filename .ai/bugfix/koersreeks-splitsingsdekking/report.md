# Koersreeks verdwijnt zodra de slotkoers de splitsingsgegevens inhaalt

**Status:** open  
**Doel:** Overzicht houdt de aantoonbaar vergelijkbare koershistorie zichtbaar. De gewone import herstelt de dekking voor bestaande en nieuwe noteringen, ook als het aandeel nooit is gesplitst.  
**Vereiste kwaliteit:** volg de [principes](../../../CLAUDE.md#principes), de bestaande [splitsingsbasis](../.archive/splitsingsbasis/report.md) en het [schermontwerp](design.md). Eén regel voor EU- en VS-noteringen.  
**Vastgelegd:** 13 december 2026. Erwin meldt dit bij ieder bekeken aandeel. De oorzaak hieronder volgt uit de code. De importdatums van het gemelde dossier zijn niet uitgelezen.

## Symptoom

Onder **Overzicht → Koers** blijft de slotkoers staan, maar verdwijnt de grafiek. De melding begint met ‘Koersreeks niet getoond’ en noemt drie mogelijke oorzaken tegelijk. In Bedrijfsdata kan Splitsingen nog ‘actueel’ zijn. Opnieuw importeren kan daardoor niets ophalen.

### Reproductie

Gebruik één testnotering en een vaste klok. Alle datums zijn lokale datums in december 2026.

1. Importeer op 9 december slotkoersen van 8 en 9 december en een geldige lege splitsingslijst. De lijn is zichtbaar.
2. Importeer ruim 24 uur later de koers van 10 december. De splitsingsimport van 9 december valt nog binnen de geldigheid van 30 dagen.
3. Open Overzicht en kies daarna bij Bedrijfsdata **Splitsingen → Importeren** zonder forceren. In de huidige code ontbreekt de hele lijn en kan de import dezelfde oude stand teruggeven. Een werkelijke splitsing is hiervoor niet nodig.

## Oorzaak

- [Geldigheid](../../../backend/src/aimm/evidence/contracts.py) is één dag voor koersen en dertig dagen voor splitsingen. [Evidence](../../../backend/src/aimm/evidence/api.py) slaat in `plan_import` een actuele dataset over. De [HTTP-route](../../../backend/src/aimm/application/http.py) gebruikt `force=False`. [import_eodhd](../../../backend/src/aimm/application/use_cases.py) kan al terugkeren als de koersimport zelf overbodig is.
- `Evidence.splits` bepaalt `known_until` uit de lokale ophaaldatum van de laatste geslaagde splitsingsimport. [splitsingsfactor](../../../backend/src/aimm/analytics/overzicht.py) verlangt terecht dekking tot de einddatum van de vergelijking. ‘Actueel’ volgens de importtermijn garandeert die dekking niet.
- [Overzicht](../../../backend/src/aimm/application/overzicht.py) toetst de hele reeks ineens en leegt die bij één onbewezen interval. [PriceCard](../../../frontend/src/components/overview-insight.tsx) toont bij elke `koersen_reden` alleen de melding. Ook een bewijsbaar deel gaat zo verloren.

## Gewenst gedrag

1. **Dekking per notering.** Vergelijk de laatste lokale handelsdag met slotkoers met de lokale datum van de laatste geslaagde splitsingsimport van dezelfde notering. Een geldige lege lijst bewijst dat er geen splitsingen zijn gemeld. Een mislukking, ontbrekende levering of ongeldige verhouding bewijst dat niet. Een gelijke geldige respons vernieuwt de dekking via de nieuwe importregistratie, ook bij hergebruik van de levering.
2. **Herstel via de bestaande import.** Controleer bij Koersen de dekking na het vastleggen én als de koersen al actueel zijn. Vul ontbrekende of achterlopende splitsingsgegevens automatisch aan. Ook de losse import van Splitsingen kan een tekort herstellen binnen de dertig dagen. Laat ‘Alle bedrijfsdata importeren’ dezelfde aanvulling niet dubbel ophalen. Bij voldoende dekking geen extra verzoek voor de koersreeks. Behoud de gewone vervaltermijnen.
3. **Begrens een fout.** Een mislukte aanvulling behoudt de geslaagde koersimport en de vorige geldige splitsingslevering. Meld de fout bij Splitsingen. De volgende gewone import probeert opnieuw. Geef bij een splitsing zonder bruikbare verhouding de datum en bied gericht opnieuw importeren aan. Geen herhaallus bij onveranderde onvolledige brongegevens.
4. **Toon wat vergelijkbaar is.** Houd het actuele slot apart. Toon bij achterstand de gedekte reeks tot haar eigen laatste handelsdag. Onderbreek bij een onbekende verhouding op de ex-datum. Bereken elk getoond segment eenmaal op de aandelenbasis van zijn eigen einddag. Geen lijn, koersverandering, grenssegment of passagesignaal over een onbewezen overgang. Toets elk vergelijkingsvenster afzonderlijk. Een oude leemte blokkeert geen latere volledig gedekte vergelijking.
5. **Wat Erwin daarna ziet.** Bij normale import blijft de lijn staan. Bij beperkte dekking ziet hij de laatste bewezen koersdag, de concrete oorzaak en de herstelactie. Na herstel verschijnt de doorlopende lijn zonder nieuwe analyse.

## Acceptatie

- `sh scripts/check.sh` slaagt. Gebruik de bestaande importtests met testprovider en de [overzichtstests](../../../backend/tests/test_overzicht.py). Geen live-proef nodig. De handelsdagen, antwoorden en foutvolgorde zijn deterministisch.
- **Geen splitsing.** In de reproductie haalt de koersimport precies één aanvullende splitsingslevering op. Bij opnieuw dezelfde lege lijst is de dekking 10 december en loopt de lijn tot en met die dag. Herhalen bij gelijk slot en actuele gegevens doet geen leveranciersverzoek.
- **Bestaand dossier.** Start met een actueel slot van 10 december en splitsingen tot 9 december. Zowel Koersen als Splitsingen herstelt dit afzonderlijk zonder nieuwe koerslevering. Bij de gecombineerde import wordt de dekking eenmaal aangevuld.
- **Uitval en herstel.** Laat de aanvulling mislukken. Slot 10 december blijft zichtbaar, de lijn eindigt op 9 december en er is geen grenssignaal over 9–10 december. Na een geslaagde herhaling verschijnt de volledige lijn. Zonder enige geslaagde levering blijft het losse slot met de juiste reden zichtbaar.
- **Splitsing.** Bij een bewezen splitsing van één naar twee aandelen zijn een eerdere koers van € 100 en koopgrens van € 90 op de nieuwe basis exact € 50 en € 45. Een slot van € 50 erna geeft geen passage. Lever via de testprovider dezelfde splitsing met geldige ex-datum zonder bruikbare verhouding. Beide gedekte delen blijven zichtbaar en intern vergelijkbaar, zonder verbinding of vergelijking over de breuk.
- **Schermcontrole.** Controleer in de bestaande browserproef dat grafiek en waarschuwing naast elkaar kunnen bestaan en dat de melding na herstel verdwijnt. Openen en wisselen van periode doen geen leveranciersaanroep.

## Beschermde invarianten

- Hergebruik de importvergrendeling en modulegrenzen. Geen geneste vergrendeling of leveranciersverzoek binnen een open databasetransactie.
- Ruwe slotkoersen, eerdere leveringen, snapshots en opgeslagen analyses blijven intact. Geen dubbele splitsingscorrectie. Gebruik `adjusted_close` niet als vervanging voor de splitsingsverhouding.
- Behoud de bestaande bescherming tegen valse koop- en verkoopsignalen. De frontend tekent alleen de door de backend bewezen segmenten en waarden.

## Buiten deze opdracht

Geen nieuwe leverancier, periodieke achtergrondtaak, bulkherstel van alle dossiers of algemene verkorting van de geldigheidstermijnen.

## Reparatie

**Oorzaak.** De geldigheid van dertig dagen kon een tekort aan splitsingsgegevens verhullen. Overzicht verwierp bij één onbewezen overgang de hele reeks. De normalisatie verwierp ook de ex-datum als de verhouding ontbrak.

**Wijziging.** Koersen controleert per notering ook bij een actueel slot of de laatste geslaagde splitsingsimport de koersdag dekt. Een aanvulling gebruikt dezelfde importvergrendeling en een eigen transactie. Bedrijfsdata neemt de uitkomst over bij Splitsingen en slaat een dubbele poging over. Een losse import kan een ontbrekende verhouding opnieuw opvragen. Overzicht houdt het slot apart, rekent elk gedekt deel vanuit de ruwe koersen om naar de eigen einddag en geeft de breukdatums door. De kaart toont de oorzaak en de herstelactie naast de beschikbare historie.

**Bewijs.** `test_splitsingsdekking_na_koersimport` controleert met vaste klok en testprovider de lege herlevering, uitval, herstel via beide imports en een onbruikbare en daarna geldige verhouding. `test_overzicht.py` controleert de afzonderlijke aandelenbases, vergelijkingsvensters en grenssignalen. De browserproef in `scripts/invoerbehoud.mjs` controleert op 375 en 1.280 px de lijn met waarschuwing, de periodewissel zonder import en het verdwijnen van de melding na herstel.

### Dividendrendement en waarschuwing bij een onbekende verhouding

**R1-F1.** De omrekening sloeg een splitsing zonder verhouding stil over. Als de ex-datum na de uitkering en uiterlijk op de slotdag valt, blijft de jaarsom voor die valuta nu onbekend en vervalt het bijbehorende rendement. Ook de jaareindekoers moet naar de slotbasis om te rekenen zijn. `test_novo_dividendjaar_op_basis_van_laatste_koersdag` bewijst dat één onvergelijkbare uitkering de som blokkeert en dat een uitkering op de ex-datum wel op de nieuwe basis staat.

**R1-F2.** Alleen de aanwezigheid van de ex-datum onderdrukte de waarschuwing bij een afwijkende koerssprong. Activiteit onderdrukt die waarschuwing nu alleen bij een bekende verhouding. `test_ex_datum_zonder_verhouding_laat_koerswaarschuwing_staan` controleert dit met een ongeldige noemer en de datum van de sprong.
