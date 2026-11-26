# Nieuwe analyse en rapport vanuit Analyse

**Doel** — Analyse toont eerst de uitkomst. Erwin maakt per aandeel een snapshotvariant met bestaande aannames en
het rapport, zonder CLI of agent.
**Vereiste kwaliteit** — Hergebruik de variantroute van `analyse_run` en het [R2-rapport](../.archive/r2-rapport/spec.md).
**Ontwerp** — Volg [ui.md](../../../.claude/rules/ui.md) en [design.md](design.md), de tekstvorm van de artboards uit
het canvas AIMM schermen.

## Resultaat

1. **Nieuwe analyse.** Een nieuwe POST maakt een variant met de bronanalyse als ouder, volgens het
   [schrijfcontract van Beslissen](../.archive/19-beslissen/spec.md#resultaat) met effect-/runcontrole. Het paneel
   toont uit de [gedeelde snapshotlijst](../.archive/f2-9-dossier-snapshot/spec.md#resultaat) alleen snapshots
   waarvan de slotkoers van dit aandeel komt; de POST weigert andere. `GET …/snapshots` blijft ongewijzigd. Evidence
   krijgt één contractfunctie die per snapshot het effect van de slotkoersbron geeft.
   Verwijs P0 (slotkoers) en `opening.aandelen` (uitstaande aandelen) naar het doelsnapshot. Behoud overige aannames
   en los verwijzingen daar op met ongewijzigde datum of periode. Weiger met begripsmelding, reden en zonder opslag bij
   ongeldige verwijzingen (ook EV-posten buiten het laatste afgesloten boekjaar), ontbrekende of niet-positieve koers
   of aandelen, of openingsaandelen die meer dan een factor 2 afwijken van die van de ouderrun (schaalreden).
   Een opgegeven `uitkeringen.beurswaarde` wordt f × P0 × openingsaandelen, met beide bronnen en de P0-handelsdatum.
   f is de macht van tien die binnen [A.13-tolerantie](../../../project/aimm_mvp.md#a13-op-te-slaan-uitvoer-en-aansluitcontroles)
   gelijk is aan beurswaarde ÷ (P0 × openingsaandelen) in de ouderrun. Bestaat zo'n f niet, dan bewaart de variant
   de beurswaarde als onbeschikbaar en meldt de oorzaak bij de getroffen uitkeringsrendementen.
   Geef `Nieuwe analyse op snapshot <peildatum>` als reden bij gewijzigde snapshotinvoer.
   Gebruik de huidige rekenversie en erf weggelaten normen uit het actuele beslisprofiel. Dezelfde ouder, snapshot,
   effectieve invoer en versies geven dezelfde run-ID.
2. **Rapport op modelzone.** Zonder aanbeveling of zonder onderbouwing bij de nieuwste geeft de PDF zoneadvies (M)
   met ‘advies volgens modelzone, geen aanbeveling’ en `[ontbreekt: …]` bij ontbrekende oordelen. Gebruik bij deze
   terugval zonder zonelabel ‘geen advies’ met opgeslagen status en reden. Volg verder R2.
3. **Analyse.** Meld een toegelaten snapshot dat later is vastgelegd dan dat van de nieuwste analyse. Maak dan
   **Nieuwe analyse** primair, anders **Rapport maken**. Onder rekenversie 5 ontbreekt **Rapport maken** en is
   **Nieuwe analyse** primair.
   - ‘Snapshot’ toont laatst vastgelegd eerst, met oorzaak bij lege lijst. ‘Aannames van’ start op de gekozen analyse.
     Open de variant met statusregel. Toon bij weigering de oorzaak in de gekozen analyse.
   - De uitlegzin noemt koersdatum en ‘Slotkoers’ of ‘Handmatige koers’. Bruto uitkeringsrendement vóór v5, netto
     vanaf v5. ‘Beslissend’ vergelijkt de bruikbare gewogen omslagmultiple met de hoogste
     eigen waarneming in dezelfde maatstaf. Bij onbruikbare omslag toont de regel de opgeslagen omslagstatus. Levert de
     runprojectie geen waarnemingsband in die maatstaf (zoals bij P/FCFE), dan toont ze de multiple met ‘geen eigen
     waarnemingen in [maatstaf]’. Het scherm rekent niets zelf. Klap scenario's en rekendetails in, inclusief de
     [bestaande variantvergelijking](../.archive/18-analysescherm/spec.md#resultaat).
   - Prijsladder met gedeelde schaal, marge en labels zonder overlap voor koopgrens, koers en houdprijs. Gelijke
     bruikbare grenzen geven één grens en twee zones. Geef alle getoonde waarden in de toegankelijke naam en de
     status bij weggelaten grenzen.
   - ‘Aanbeveling en beslissing’ noemt de analyse en toont alleen haar advies. Meld afwijking van de modelzone in
     tekst en bij terugval ‘modelzone’ of ‘geen advies’ volgens Resultaat 2. Formulier, geschiedenis en koppelingen
     volgen [Beslissen](../.archive/19-beslissen/spec.md#resultaat).
   - ‘Alle analyses’ groepeert per snapshot, nieuwste eerst, met ‘variant van nr. N’. Klap runs onder rekenversie 5 in.

## Meetbare acceptatie

- `sh scripts/verify-ahold-keten-live.sh --acceptatie` maakt na de bestaande stap ‘Leverancierstoegang sluiten en
  Evidence tellen’, dus zonder leverancier of Claude, via de API een variant op een later snapshot met gewijzigde
  koers, aandelenstand en geërfde norm. Toets ouder, aannames en redenen volgens Resultaat 1, bronvelden en herkomst
  exact, en beurswaarde en netto-inkooprendement tegen voorbereide bronbedragen binnen A.13-tolerantie. Oudere bron
  geeft v5, `herhaal` nul verschillen en dezelfde aanvraag bij gelijk profiel dezelfde run-ID. Meld de variant-URL en
  toets de modelzonetekst in de PDF-download.
- API-integratieproef, per regel één normaal en één faalgeval. Normaal: een geldige variant met overgenomen
  beurswaarde. Weigering zonder opslag: een slotkoers van een ander effect van dezelfde onderneming, en
  openingsaandelen in volledige aantallen bij een ouderrun in miljoenen (schaalreden). Opslag met onbeschikbare
  beurswaarde: een ouderrun waarvan de beurswaarde geen macht-van-tien-factor geeft.
- R2-PDF-proef. Een run zonder aanbeveling geeft de modelzonetekst, de opgeslagen zone als advies (M) en voor elk
  van de vier oordelen een `[ontbreekt: …]` op elke plek waar R2 dat oordeel toont.
  Een zone zonder label geeft ‘geen advies’ met status en reden. De bestaande R2-proeven blijven slagen.
- `sh scripts/check.sh` slaagt.

## Beoordeelbare acceptatie

Toets Resultaat 3 met design.md op 375 en 1280 px, licht en donker. Gebruik een leeg dossier, door koersherkomst lege
snapshotlijst, handmatige P0 en oudere runs voor bruto/netto. Toets rapportmelding bij beide terugvalgevallen en de
advieskoppeling op de ouderrun. Wijs één variantwijziging aan met bron, reden en effect. Vergelijk op schermprecisie
‘Beslissend’ met de runprojectie met en zonder passende historie, en op 375 px laddervolgorde, schaal, marge, labels
en toegankelijke naam met opgeslagen prijzen bij nabije waarden en ontbrekende of gelijke grenzen.

## Beschermde invarianten

- Rekenkern, rekenregels, rekenversie en opgeslagen runs, aanbevelingen en beslissingen veranderen niet.
- Geen webrequest in de nieuwe route of het rapportpad.
- De CLI `aimm analyse` werkt zoals nu.

## Acceptatietest eigenaar

`sh scripts/verify-ahold-keten-live.sh --acceptatie` bereidt de variant voor. Erwin opent de gemelde variant, ziet
de modelzone en klikt in de kop op **Rapport maken**. Hij ziet de status en gedownloade PDF.

## Buiten deze opdracht

Eerste analyse opstellen, aannames bewerken en aanbevelen vanuit de nieuwe actie. Open punten zijn advies uit andere
analyses, automatisch doorschuiven van EV-verwijzingen naar een nieuw boekjaar en omrekening van openingsaandelen.
