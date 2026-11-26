# Nieuwe analyse en rapport vanuit Analyse

**Doel** — Erwin maakt in Analyse voor elk aandeel een snapshotvariant met bestaande aannames en daarna het rapport,
zonder CLI of agent. Analyse toont eerst de uitkomst en blijft rustig.
**Vereiste kwaliteit** — Hergebruik de variantroute van `analyse_run` en het [R2-rapport](../.archive/r2-rapport/spec.md).
**Ontwerp** — [design.md](design.md), de tekstvorm van de artboards uit het canvas AIMM schermen.
Volg [ui.md](../../../.claude/rules/ui.md).

## Resultaat

1. **Nieuwe analyse.** De API maakt een variant met de bronanalyse als ouder. Paneel en API laten uit de
   [gedeelde snapshotlijst](../.archive/f2-9-dossier-snapshot/spec.md#resultaat) van de onderneming alleen snapshots
   met een vastgelegde slotkoersbron van het gekozen aandeel toe.
   Volg het [schrijfcontract van Beslissen](../.archive/19-beslissen/spec.md#meetbare-acceptatie), inclusief effect-/runcontrole.
   Verwijs P0 en `opening.aandelen` naar het doelsnapshot. Vervang een opgegeven `uitkeringen.beurswaarde` door
   slotkoers × uitstaande aandelen uit dat snapshot, met beide bronnen en de handelsdatum van P0. Reden per wijziging
   is `Nieuwe analyse op snapshot <peildatum>`. Overige aannames blijven gelijk en verwijzingen gebruiken het doelsnapshot.
   Onoplosbare verwijzingen en ontbrekende of niet-positieve koers of aandelen geven een weigering met het begrip,
   zonder opslag. Dezelfde aanvraag geeft dezelfde run. Gebruik de huidige rekenversie en het beslisprofiel voor weggelaten normen.
2. **Rapport op modelzone.** Vervang de R2-weigeringen bij geen aanbeveling of een nieuwste aanbeveling zonder
   onderbouwing door advies uit de modelzone (M), met ‘advies volgens modelzone, geen aanbeveling’. Toon ontbrekende
   oordelen als `[ontbreekt: …]`. Een zone zonder handelingslabel geeft ‘geen advies’ met de opgeslagen status en
   reden. Bij een onderbouwde nieuwste aanbeveling en voor overige weigeringen geldt R2.
3. **Analyse volgens het ontwerp.** Drie kaarten onder elkaar. In de kop staan **Nieuwe analyse** en **Rapport maken**,
   met de volgende stap als primaire knop.
   - Meld een snapshot nieuwer dan de nieuwste analyse. Het paneel **Nieuwe analyse** bevat ‘Snapshot’ (nieuwste
     eerst) en ‘Aannames van’ (standaard de gekozen analyse). Toon na opslag de statusregel en open de variant.
     De bestaande variantvalidatie geldt. Bij weigering blijft de gekozen analyse open met de oorzaak.
   - De gekozen analyse toont modelzone, één uitlegzin met slotkoers en koersdatum en drie kerncijfers. ‘Beslissend’
     vergelijkt de gewogen omslagmultiple met de hoogste eigen waarneming in dezelfde maatstaf als beide beschikbaar
     zijn. Toon anders de opgeslagen omslagstatus en benoem ontbrekende vergelijkingshistorie. Klap scenario's en rekendetails in.
   - Schaal de prijsladder met marge naar koopgrens, koers en houdprijs. Labels blijven vrij van overlap, ook bij nabije
     waarden op 375 px. De toegankelijke naam noemt alle getoonde waarden. Laat ontbrekende grenzen weg en noem de status op de kaart.
   - ‘Aanbeveling en beslissing’ toont advies van de gekozen analyse, noemt die analyse en meldt een afwijking
     van de modelzone in tekst. Zonder eigen aanbeveling meldt de kaart dat het rapport de modelzone volgt.
     Formulier, geschiedenis en koppelingen volgen [Beslissen](../.archive/19-beslissen/spec.md#resultaat).
   - ‘Alle analyses’ groepeert per snapshot, nieuwste eerst, met ‘variant van nr. N’. Klap runs onder rekenversie 5 in.
   - Lege toestand ‘Nog geen analyse’ vermeldt dat de agent de eerste analyse opstelt.

## Meetbare acceptatie

- `sh scripts/verify-ahold-keten-live.sh --acceptatie` maakt via de API een variant met een later snapshot en gewijzigde
  koers, aandelenstand en geërfde norm. Toets ouder, aannames en wijzigingsredenen volgens Resultaat 1. Vergelijk P0,
  handelsdatum, aandelen en herkomst exact met het snapshot en de norm exact met het actuele profiel. Toets de opgegeven
  beurswaarde binnen [A.13-tolerantie](../../../project/aimm_mvp.md#a13-op-te-slaan-uitvoer-en-aansluitcontroles)
  en haar herkomst exact volgens Resultaat 1.
  Een oudere bron levert rekenversie 5. `herhaal` geeft nul verschillen, herhaling dezelfde run-ID. Meld de variant-URL
  en controleer de PDF-download op modelzonetekst.
- Eén API-integratieproef toetst weigering zonder opslag bij schending van het schrijfcontract, een slotkoersbron van
  een ander effect van dezelfde onderneming, een snapshot van een andere onderneming of ontbrekende of niet-positieve
  koers of aandelen. Een geldige aanvraag onder netwerkblokkade behoudt bronrun, aanbevelingen en beslissingen.
  Toets een handelsdatum vóór de peildatum en behoud van een ontbrekende beurswaarde.
- De R2-PDF-proef toetst modelzonetekst, opgeslagen zone als advies (M) en één lacune, ook met alleen een ouder
  onderbouwd advies. Toets ‘geen advies’ met status en reden bij een zone zonder label. Behoud de R2-proeven voor
  onderbouwd advies, rekenversie en tekstoverloop.
- `sh scripts/check.sh` slaagt.

## Beoordeelbare acceptatie

De bouwer toetst Resultaat 3 met proefruns en design.md op 375 en 1280 px, licht en donker. Doorloop melding, paneelkeuzes
met koersbrongrens, opslag, weigering en de wisseling van primaire knop. Toets de kaarten aan de gekozen run, ‘Beslissend’
met en zonder vergelijkingshistorie, de rapportmelding bij een variant zonder aanbeveling en de advieskoppeling op de ouderrun.
Gebruik een leeg dossier, oudere runs en op 375 px nabije ladderwaarden en een ontbrekende grens. Toets ladderlabels
en toegankelijke naam op schermprecisie.

## Beschermde invarianten

- Rekenkern, rekenregels, rekenversie en opgeslagen runs, aanbevelingen en beslissingen veranderen niet.
- Geen webrequest in de nieuwe route of het rapportpad.
- De CLI `aimm analyse` werkt zoals nu.

## Acceptatietest eigenaar

`sh scripts/verify-ahold-keten-live.sh --acceptatie` bereidt de variant voor. Erwin opent de gemelde Ahold-run,
ziet de modelzone en opent het downloadbare rapport.

## Buiten deze opdracht

De eerste analyse opstellen, aannames bewerken en aanbevelingen maken vanuit de nieuwe actie. Advies uit andere analyses blijft een open punt.
