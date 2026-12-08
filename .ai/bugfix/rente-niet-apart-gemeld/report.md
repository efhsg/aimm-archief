# Rente niet apart gemeld

**Status:** open
**Doel:** elk aandeel komt zonder handwerk tot de analysestap, ook als de onderneming rente niet apart meldt. Nu
vraagt Apple bij Inrichten "4 waarden vragen een keuze of een waarneming", alle vier over rente die geen bron levert.
Erwin vult nooit zelf aan.
**Vereiste kwaliteit:** de [principes](../../../CLAUDE.md#principes); KISS en YAGNI; beste data die de bronnen
toelaten, goed genoeg voor het kwaliteit- en prijsoordeel. Kleine wijzigingen in de basislijn
(`backend/src/aimm/analytics/basislijn.py`), de leesbehoefte (`analytics/leesbehoefte.py`) en de aandachtsregel
(`_attention` in `backend/src/aimm/evidence/completeness.py`). Geen nieuwe bron, geen nieuw begrip, geen nieuw
scherm. Geldt voor elk aandeel.
**Vastgelegd:** 8 december 2026, na de Apple-proef op aimm-dev (besluit Erwin: "Ja, schrijven").

## Symptoom

Apple (boekjaar tot september) staat bij Inrichten op stap 3 met vier open punten:
- `rentelasten_totaal` en `rentebaten` 2026, verplicht: "geen bruikbare waarde";
- dezelfde begrippen over 2024, aanvullend: "ongeldige waarde: leveranciersnul zonder bevestiging" (EODHD geeft 0).

## Oorzaak

Apple meldt sinds boekjaar 2024 alleen "overige baten/lasten" en geen rentelasten of rentebaten; US GAAP staat dat
toe. EODHD geeft voor 2024 een 0 en daarna niets; de SEC-feiten hebben geen rente. Toch:
1. vraagt de leesbehoefte rentelasten en rentebaten van het laatste boekjaar als verplicht, omdat de basislijn
   `ebt = bedrijfsresultaat_ifrs - rentelasten_totaal + rentebaten` afleidt voor `overige_nietkas`. Zonder rente
   blijft `overige_nietkas` leeg, terwijl `resultaat_voor_belasting` (verplicht, bij Apple uit de SEC:
   159.237 mln) er wel is;
2. geeft `_attention` ook bij een aanvullende combinatie aandacht voor een ongeldige waarde. Zo'n combinatie wacht
   op niets in de analyse, maar wordt een open punt voor Erwin.

## Gewenst gedrag

1. **Resultaat vóór belasting als terugval.** In `overige_nietkas` blijft
   `ebt = bedrijfsresultaat_ifrs - rentelasten_totaal + rentebaten`, zoals de jaarbrug (MVP A.4) rekent. Ontbreekt
   rentelasten of rentebaten, dan geldt `ebt = resultaat_voor_belasting`. De formuletekst in de basislijn noemt welke
   route gold. Voor een onderneming die rente meldt, verandert niets.
2. **Rente niet meer verplicht.** `rentelasten_totaal` en `rentebaten` van het laatste boekjaar gaan in
   `LEESBEHOEFTE` naar de niet-verplichte regel. Ontbreekt een teller, dan levert de analyse-agent die rentevoet zelf
   met reden en bron; dat staat al in `eerste_analyse_prompt.py` ("de teller ontbreekt of onbruikbaar is").
3. **Aandacht alleen voor verplichte combinaties.** `_attention` geeft bij een niet-verplichte combinatie geen
   aandacht meer voor een ongeldige waarde, conflict of blokkade. Die blijft in Bevestiging zichtbaar via status en
   `usable` (en komt dus niet in een snapshot), maar wordt geen open punt in Te doen of Inrichten. Een vervallen
   keuze en de bestaande valutamelding bij een keuze buiten de rekenvaluta houden hun aandacht.
4. **Rekenversie:** `CALCULATION_VERSION` gaat van 14 naar 15, omdat dezelfde invoer een andere `overige_nietkas`
   kan geven. Tests die de versie letterlijk noemen, gaan mee.
5. **Wat Erwin daarna ziet:** na de release staat Apple bij Inrichten op "Waarden bevestigen: klaar" en is
   "Snapshot maken" de volgende stap, zonder open punten.

## Acceptatie

- `backend/tests/test_basislijn.py`, één test:
  - normaal geval: met `resultaat_voor_belasting` en zonder rentelasten en rentebaten heeft `overige_nietkas` een
    waarde, berekend met dat resultaat;
  - faalgeval: zonder `resultaat_voor_belasting` en zonder rente blijft `overige_nietkas` leeg.
  - De bestaande tests met rente (zoals `test_volledig_boekjaar_en_opgeloste_opening`) blijven ongewijzigd groen.
- `backend/tests/test_evidence_volledigheid.py` of `test_bevestiging.py`, één test bij de bestaande
  aandachtstests:
  - normaal geval: een niet-verplichte combinatie met een leveranciersnul zonder bevestiging heeft geen
    `attention`, wel `usable` onwaar;
  - faalgeval: dezelfde combinatie als verplicht houdt haar `attention`.
- `backend/tests/test_leesbehoefte.py`: de bestaande verwachting volgt de nieuwe indeling; geen nieuwe test.
- `sh scripts/check.sh` slaagt, net als de integratietests die `sh scripts/verify-select.sh main` noemt.
- `sh scripts/verify-rente-niet-apart-gemeld-live.sh --acceptatie`, naar het patroon van
  `verify-aandelenstand-gebroken-boekjaar-live.sh`: importeert Apple (AAPL.US, EODHD en SEC), eist dat geen
  combinatie in de bevestiging `attention` heeft en dat de basislijn van een snapshot `overige_nietkas` met een
  waarde en de route via `resultaat_voor_belasting` geeft. Het script noemt de dossierpagina die Erwin opent; daar
  staat Inrichten op "Waarden bevestigen" klaar.

## Beschermde invarianten

- Een verplichte combinatie zonder bruikbare waarde vraagt aandacht zoals nu.
- Opgeslagen snapshots en analyses behouden hun uitkomst en rekenversie.
- Bij een onderneming die rente wel meldt, blijven schuld- en cashrentevoet uit de basislijn komen.

## Buiten deze opdracht

- SEC-stromen van oudere boekjaren uit een te nieuwe 10-K (Apple: resultaat vóór belasting 2022 en 2023
  ontbreekt). Niet verplicht en zonder invloed op het oordeel; todo-item, geen bugfix.
- Rente afleiden uit het verschil tussen resultaat vóór belasting en bedrijfsresultaat: dat verschil bevat ook
  andere posten en geeft geen aparte rentelasten.

## Reparatie

- De basislijn liet `overige_nietkas` leeg zodra een rentepost ontbrak. Bij ontbrekende rentelasten of rentebaten
  rekent ze nu met het gemelde `resultaat_voor_belasting`. De formuletekst vermeldt de gebruikte route. Met beide
  renteposten geldt de bestaande jaarbrugformule. De rekenversie is 15.
- Rentelasten en rentebaten zijn aanvullend voor het laatste boekjaar. Alleen verplichte combinaties vragen
  aandacht bij ontbrekende of ongeldige waarden, conflicten en controleblokkades. Een vervallen keuze en de
  bestaande valutamelding bij een keuze buiten de rekenvaluta behouden hun aandacht.
- `test_basislijn.py` controleert de waarde en formule bij ontbrekende rente en de lege uitkomst als ook het
  resultaat vóór belasting ontbreekt. `test_bevestiging.py` controleert dat een onbevestigde leveranciersnul
  onbruikbaar blijft en alleen bij een verplichte combinatie aandacht vraagt. De bestaande leesbehoeftetest
  controleert dat beide renteposten leesbaar en aanvullend zijn.
- De Apple-proef importeert EODHD en SEC, controleert dat geen combinatie aandacht vraagt en controleert de
  waarde en terugvalroute in de basislijn. Ze verwijdert haar eigen proefsnapshot en toont de dossierlink.

- De volledigheidscontrole wees onbevestigde EODHD-nullen af, maar de opslag nam ze alsnog op. Nieuwe
  snapshots laten deze waarden weg met dezelfde bronregel die de volledigheidscontrole gebruikt. De afkeurreden
  blijft zichtbaar in de volledigheidsuitkomst. De bestaande SEC-integratietest controleert beide historische
  rentenullen en controleert dat gerapporteerde SEC-nullen wel in het snapshot staan.
- De aandachtsregel onderdrukte ook de valutawaarschuwing wanneer de keuze en de overblijvende bron buiten
  de rekenvaluta vielen. Die combinatie behoudt nu haar waarschuwing. De bestaande valutatest dekt de vreemde
  bron met en zonder eerdere keuze, het wegvallen van de bron en een bruikbare bron in de rekenvaluta.
