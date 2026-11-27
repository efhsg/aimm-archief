# Ontwerp — Analyse, nieuwe analyse en rapport

Dit bestand legt de opbouw vast van drie artboards in het canvas
[AIMM schermen](https://claude.ai/artifact/5gZoemjcD8w54wAckSPjqr): ‘Dossier: Analyse – nieuw’ (1280 px),
‘Telefoon: Dossier: Analyse – nieuw’ (375 px) en ‘Dossier: Analyse, nieuwe analyse en rapport (toestanden) – nieuw’.
Het canvas is privé; een agent volgt dit bestand. Bij verschil gaan [spec.md](spec.md) en de
[UI-regels](../../../.claude/rules/ui.md) voor. Kleuren, letters, knoppen, kaarten en tabellen komen uit de
bestaande huisstijl; dit bestand noemt alleen wat Analyse nieuw of anders doet.

De getallen komen van Ahold-analyse nr. 10 (run `519e64a2`) op aimm-dev en zijn een voorbeeld. Het scherm toont
voor elk aandeel de opgeslagen waarden van de gekozen run. `[blokhaken]` markeren een waarde die per toestand
verschilt.

## Pagina

Dossierkop en tabbladen blijven zoals op de andere dossierschermen; tab **Analyse** is actief. Daaronder één kolom
van maximaal 960 px met drie kaarten onder elkaar, 24 px ertussen (telefoon 16 px):

1. de gekozen analyse;
2. **Aanbeveling en beslissing**;
3. **Alle analyses**.

Er is geen zijkolom en geen stappenbalk.

## Kaart 1 — de gekozen analyse

**Kop.** Links de titel ‘Analyse nr. 10’ (h2) met daaronder, klein en gedempt,
‘26 nov 2026, 16:59 · snapshot 26 nov 2026, de nieuwste’. ‘, de nieuwste’ staat er alleen als het snapshot het
laatst vastgelegde toegelaten snapshot is. Rechts twee knoppen: **Nieuwe analyse** en **Rapport maken** (met
downloadicoon). De primaire stijl staat op de knop van de volgende stap:

- er is een toegelaten snapshot dat later is vastgelegd dan dat van de nieuwste analyse (niet: de gekozen
  analyse): Nieuwe analyse primair, Rapport maken secundair;
- de gekozen analyse valt onder rekenversie 5: alleen Nieuwe analyse, primair;
- anders: Rapport maken primair, Nieuwe analyse secundair.

Op de telefoon staan de knoppen op een eigen regel en delen ze de breedte.

**Uitkomst.** Eén regel: gedempt ‘Modelzone’, de zone groot en vet (‘HOUDEN’), en een badge ‘q gehaald’ (ok) of
‘q niet gehaald’ (waarschuwing). Daaronder één zin in 16 px (telefoon 14 px):

> Bij de slotkoers van 35,73 EUR (25 nov 2026) levert het aandeel gewogen 5,29% per jaar over 3 jaar op: onder je
> koopnorm van 10%, net boven je houdgrens van 5%.

Is P0 een handmatige koers, dan begint de zin met ‘Bij de handmatige koers van …’. Koers en koersdatum komen van P0; horizon, koopnorm en houdgrens uit de run. Getallen in monospace.

**Prijsladder.** Een horizontale balk in drie zones: KOPEN (ok-kleur) tot en met de koopgrens, HOUDEN (info) tot de
houdprijs, VERKOPEN (waarschuwing) daarboven. Zonenamen staan in de balk. Verticale strepen markeren koopgrens en
houdprijs, met labels eronder: ‘Koopgrens K(q) 31,63’ en ‘Houdprijs 36,00’ (telefoon: ‘Koopgrens 31,63’). Een
dikkere streep met label erboven markeert de koers: ‘Koers 35,73’. Onder de balk een as met ronde waarden en ‘EUR’
bij de laatste.

- De schaal volgt uit de drie waarden plus marge; het canvas toont 28–40 EUR.
- Labels overlappen nooit. Liggen twee waarden dicht bij elkaar (zoals koers 35,73 en houdprijs 36,00), dan schuift
  of verspringt een label; het canvas zet het houdprijslabel rechts van zijn streep.
- De toegankelijke naam noemt alle waarden: ‘Prijsladder: koopgrens 31,63 EUR, koers 35,73 EUR, houdprijs 36,00 EUR.
  Tot en met de koopgrens KOPEN, tot de houdprijs HOUDEN, daarboven VERKOPEN.’
- Ontbreekt een grens, dan tekent de ladder die streep en zone niet en noemt de kaart de opgeslagen status.

**Kerncijfers.** Drie vakken naast elkaar (telefoon onder elkaar, label en waarde op één regel):

| Label | Waarde | Onderschrift |
|---|---:|---|
| Gewogen IRR | 5,29% | koopnorm 10% · houdgrens 5% |
| Netto uitkeringsrendement | 6,30% | 2025, gerealiseerd |
| Stressverlies bij koers | 41,6% | negatief pad |

Op de telefoon: ‘Netto uitkering’ en ‘Stressverlies’, onderschrift van IRR alleen ‘koopnorm 10%’.

Het uitkeringsrendement hangt af van de rekenversie van de run: vanaf v5 ‘Netto uitkeringsrendement’, in v4
‘Bruto uitkeringsrendement’ en onder v4 het label ‘Uitkeringsrendement’ met de waarde ‘niet in deze versie’.

**Beslissend.** Een licht omkaderde regel:

> **Beslissend:** voor 10% is verkoop tegen gewogen 7,06× EV/EBITDA nodig; de hoogste eigen waarneming (2021–2025)
> is 6,82×.

De multiple en de waarneming staan in dezelfde maatstaf als de verkoopmethode van de run en komen uit de
runprojectie; het scherm rekent niets. Varianten van de regel:

- omslag onbruikbaar: ‘**Beslissend:** [opgeslagen omslagstatus]’;
- omslag bruikbaar, maar geen passende eigen historie in de maatstaf (zoals P/FCFE): ‘**Beslissend:** voor 10% is verkoop tegen gewogen [m]×
  P/FCFE nodig; geen eigen waarnemingen in P/FCFE.’

**Ingeklapt: ‘Waarom deze uitkomst’.** Een `details` onderaan de kaart, standaard dicht, met:

- de scenariotabel: Scenario, Gewicht, IRR, K(q) · EUR, Verkoop op H, plus voetregel ‘Gewogen’. Op de telefoon
  alleen Scenario, Gewicht en IRR;
- kop ‘Wat moet waar zijn?’ met drie regels (label, waarde rechts, uitleg eronder):
  - Gewogen verkoopmultiple voor 10% — 7,06× — ‘Aanname 6,36×; hoogste eigen waarneming 2021–2025 is 6,82×.’
  - Omzetgroei waarbij de waarde in Basis gelijk is aan de koers — 4,27% — ‘Per jaar, bij vaste marges,
    investeringen en financiering.’
  - Kapitaalkosten waarbij de zone omslaat — 7,07% — ‘Tegen kₑ 8,30% in deze analyse.’

Overige rekendetails van de huidige pagina horen ook in dit ingeklapte deel, niet in de zichtbare kaart.

## Kaart 2 — Aanbeveling en beslissing

Twee helften naast elkaar (telefoon onder elkaar).

- **Links, aanbeveling.** Klein en gedempt: ‘Aanbeveling bij deze analyse · 26 nov 2026 · gelijk aan de
  modelzone’. Daaronder de uitkomst groot en vet, de these in één zin, en de link ‘These en tegenbewijs’.
  - Wijkt de uitkomst af van de modelzone: ‘wijkt af van de modelzone ([zone])’ in plaats van ‘gelijk aan de
    modelzone’.
  - Zonder eigen aanbeveling: ‘Nog geen aanbeveling bij deze analyse. Het rapport volgt de modelzone.’ Een
    aanbeveling van een andere analyse noemt de kaart niet.
  - Nieuwste aanbeveling zonder onderbouwing: de uitkomst staat er, met ‘Zonder onderbouwing; het rapport volgt de
    modelzone.’ in plaats van ‘gelijk aan de modelzone’.
  - Zone zonder handelingslabel en geen onderbouwde aanbeveling: ‘Het rapport geeft geen advies: [status].’
  - ‘These en tegenbewijs’ klapt onder de twee helften een `details` open met alle velden van de aanbeveling en de
    geschiedenis van aanbevelingen en beslissingen, nieuwste eerst, met hun koppelingen, zoals in Beslissen.
- **Rechts, beslissing.** Gedempt ‘Jouw beslissing’, de keuze groot en vet of ‘—’, ‘Nog niet vastgelegd.’ en de
  knop **Beslissing vastleggen** (secundair; telefoon volle breedte). Het formulier zelf blijft zoals nu.

## Kaart 3 — Alle analyses

Kop ‘Alle analyses’ met rechts ‘10 · per snapshot’.

**Desktop:** tabel met kolommen Nr., Tijdstip, Herkomst, IRR, Modelzone, Aanbeveling. Groepsrijen
‘Snapshot 26 nov 2026’ (nieuwste snapshot eerst, binnen een groep nieuwste run eerst). Het nummer is de link naar
de analyse; de gekozen rij is gemarkeerd. Herkomst is ‘nieuw’ of ‘variant van nr. N’.
Aanbeveling ‘—’ als er geen is.

**Telefoon:** een lijst in plaats van de tabel. Per run één regel ‘nr · zone · IRR’ met daaronder klein
‘tijdstip · herkomst · aanbeveling [uitkomst]’; de gekozen run gemarkeerd met `aria-current`.

**Oudere runs.** Runs onder rekenversie 5 staan in een ingeklapte `details` onder de lijst:
‘8 oudere analyses op snapshot 20 nov 2026 (rekenversie 3, geen rapport)’ (telefoon ‘8 oudere analyses
(rekenversie 3)’).

## Toestanden

Artboard ‘toestanden’, alleen de eerste kaart.

**A — nieuwer snapshot.** Er is een toegelaten snapshot dat later is vastgelegd dan dat van de nieuwste analyse.
Kop met Nieuwe analyse primair. Onder de kop een melding (waarschuwingsstijl): ‘Snapshot [peildatum] is later
vastgelegd dan dat van de nieuwste analyse. Maak een nieuwe analyse om de actuele koers en cijfers te gebruiken.’

**B — paneel Nieuwe analyse.** De knoppen in de kop verdwijnen; onder de kop een formulier:

- twee keuzelijsten naast elkaar (telefoon onder elkaar): **Snapshot** (alleen toegelaten snapshots, laatst vastgelegd eerst, met ‘(nieuwste)’; bij een lege lijst de
  oorzaak) en
  **Aannames van** (standaard de gekozen analyse, als ‘nr. 10 · HOUDEN’);
- uitleg: ‘Neemt de aannames van nr. 10 over; koers, aandelen en jaarcijfers komen uit het snapshot. Er komt een
  nieuwe analyse bij, nr. 10 blijft staan. Andere aannames, zoals nieuwe scenario's of gewichten, stelt de agent
  op.’;
- knoppen **Annuleren** (ghost) en **Analyse maken** (primair).

Een weigering van de API staat als fout (`role="alert"`) in het paneel, met begrip en reden. De gekozen analyse
blijft open; er wordt niets opgeslagen.

**C — nieuwe analyse gemaakt.** De nieuwe analyse is geopend (‘Analyse nr. 11’, snapshot de nieuwste). Rapport maken
is primair. Statusregel (`role="status"`, ok-kleur): ‘Analyse nr. 11 gemaakt · [tijdstip]’. Daarna de gewone kaart;
in het canvas samengevat als modelzone plus de regel: ‘**Aanbeveling:** nog geen bij nr. 11. Het rapport volgt de
modelzone.’

**D — rapport gemaakt.** Statusregel ‘Rapport van nr. 11 gemaakt · [tijdstip]’; de PDF wordt gedownload. Een
weigering van het rapport staat als fout met de reden.

**E — nog geen analyse.** Kaart ‘Analyse’ zonder knoppen, gecentreerd: kop ‘Nog geen analyse’ en ‘De eerste analyse
van een aandeel stelt de agent op uit het nieuwste snapshot ([peildatum]), met scenario's, gewichten en een reden
per aanname. Daarna maak je hier nieuwe analyses met die aannames.’ Kaarten 2 en 3 vervallen.

## Toegankelijkheid

- Knoppen en lijstregels zijn minimaal 44 px hoog.
- Elke kaart heeft een `aria-labelledby` naar haar h2.
- Zone, badge en ladder hebben ook tekst; kleur draagt nooit alleen de betekenis.
- Status- en foutregels zijn live (`role="status"` of `role="alert"`).
