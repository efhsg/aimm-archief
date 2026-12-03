# Advies als onafhankelijke beoordeling

**Doel** — Elk advies, voor elk aandeel, toetst de analyse in plaats van haar modelzone over te nemen: het weegt
de kasstroom, de uitkeringen, de scenariogewichten en de actualiteit naar hun omvang, en wijkt met bron af als de
analyse niet draagt.

**Vereiste kwaliteit** — De [principes](../../../../CLAUDE.md#principes): verbreed alleen doel en invoer van de bestaande
adviesbeurt. Geen nieuw schema, geen nieuwe validatie of weigering, geen extra beurt. UI en eerste-analysebeurt
blijven gelijk. In het rapport is alleen de voorpagina-opmaakcorrectie onder Beschermde invarianten toegestaan.

**Aanleiding.** De adviesbeurt ([aanbeveling_prompt.py](../../../../backend/src/aimm/application/aanbeveling_prompt.py))
krijgt alleen zone, IRR, grenzen en scenario-IRR's, met de opdracht ‘beoordeel het bedrijf op de actuele
berichten’. Run `947516b5` werd VERKOPEN op een kasstroom 29% onder de realisatie; het advies zag dat niet. Ook
het advies bij run `4ce334c5` (HOUDEN) draait om cyberverstoring en ‘Tesco-overname’ en noemt kasrendement,
uitkeringen en gewichten niet. De gewichten (50% neerwaarts, 15% opwaarts) heten ‘subjectief analistengewicht’.

## Resultaat

1. **Rol en doel.** De adviesbeurt is een onafhankelijke, kritische beoordelaar van de analyse. Zij scheidt
   analysekwaliteit van beleggingskwaliteit, zoekt de aanname die de uitkomst draagt, weegt gebeurtenissen naar
   hun omvang tegenover de jaarlijkse kasstroom en onderscheidt de persoonlijke eis q van economische
   overwaardering.
2. **Invoer.** Naast de huidige modelwaarden (M) krijgt de beurt uit de opgeslagen run, met eenheid:
   - M: `kasrendement_j1` en `uitkeringsrendement` (fracties), de kasbrugtoets (status, duiding, redenen,
     gerealiseerd en basis-J1 in valuta), `omslaggewicht` (procentpunten), `omslag_k_e` naast
     `eigenvermogenskosten`, de beslissende lacunes en per scenario gewicht (fractie) met reden;
   - F, als apart feitenblok met boekjaar en valuta uit de snapshothistorie van de run, laatste boekjaar:
     `vrije_kasstroom_onderneming` (anders `vrije_kasstroom_ahold`), `betaald_dividend` en
     `inkoop_eigen_aandelen` (netto).
   Ontbreekt een onderdeel, dan staat het er als ontbrekend in; de beurt gaat door.
3. **Afwijken.** De beurt toetst de gewichten aan hun redenen en aan `omslaggewicht`, en de kasstroom aan het
   feitenblok. Draagt de analyse de modelzone niet, dan wijkt het advies af: de afwijkingstekst noemt het
   rungegeven en citeert, zoals nu verplicht, een meegeleverde passage die het economische punt draagt. Is er geen
   passende passage, dan volgt het advies de modelzone en noemt het tegenbewijs de zwakte.
4. **Wat Erwin ziet.** Na **Eerste analyse opstellen** toont het tabblad Analyse in de adviesweergave en de
   uitklap *These en tegenbewijs* een these en tegenbewijs die kasstroom, uitkeringen of gewichten noemen waar die
   het advies dragen; een afwijking staat daar met haar tekst. Na **Rapport maken** wegen kwaliteitsoordeel, kans
   en risico elk gebeurtenissen af tegen de jaarlijkse kasstroom. Op p. 1 ziet Erwin de kwaliteitsduiding en de koppen
   van kans en risico, op p. 3 de onderbouwing van kans en risico en op p. 5 de onderbouwing van alle drie.

## Meetbare acceptatie

- **Eenheidstest.** De adviesvraag uit een opgeslagen run bevat de onderdelen uit resultaat 2 met hun runwaarden
  en eenheden. Uit een run zonder bruikbare kasbrug, zonder snapshothistorie en zonder gewichtsredenen wordt de
  vraag ook gesteld, met die onderdelen als ontbrekend.
- `sh scripts/check.sh` slaagt.
- Registreer `29-advies-als-beoordeling` bij de ketenstap `eersteanalyse`.

## Beoordeelbare acceptatie

Het Ahold-advies noemt het kasrendement J1 of het uitkeringsrendement uit de run en beoordeelt de gewichten
tegenover het omslaggewicht. Een eenmalige gebeurtenis uit de meegeleverde passages staat in verhouding tot de
jaarlijkse kasstroom uit het feitenblok.

## Beschermde invarianten

- Adviesschema, validatie (afwijking met passagebron, KOPEN alleen bij q gehaald), rapport en UI blijven gelijk.
  Alleen in [`cover.py`](../../../../backend/src/aimm/report/cover.py) mag de voorpagina-opmaak worden aangepast voor
  zover nodig om de kans- en risicokoppen op p. 1 zichtbaar te houden als de prijskaart uitgroeit door de reden
  voor een ontbrekend totaaluitkeringsrendement.
- De adviesvraag en -beurt voegen geen webrequest toe; het bestaande actualiseringspad vóór de beurt blijft.
- Rekenregels, opgeslagen runs en de eerste-analysebeurt blijven gelijk.

## Buiten deze opdracht

Gewichtsmotivering in de eerste analyse, herberekening met andere gewichten, de basislijn (spec 28), weergave van
bronnen bij these en afwijking, en de volgorde waarin rapport en advies klaar zijn.

## Acceptatietest eigenaar

`sh scripts/verify-ahold-keten-live.sh --acceptatie` zet Ahold klaar via de stap `eersteanalyse`.
Erwin klikt **Eerste analyse opstellen**, wacht op het advies, opent Analyse, klikt **Rapport maken** en ziet resultaat 4.
Stopt de eerste-analysebeurt vóór het advies op een onbereikbaar veldpad, leg de fouttekst afzonderlijk vast en
vervolg dezelfde proef via **Opnieuw opstellen**. Beoordeel resultaat 4 op het advies en rapport uit de geslaagde
poging. Levert ook de nieuwe poging geen analyse met advies op, dan is er geen acceptatiebewijs voor resultaat 4.
