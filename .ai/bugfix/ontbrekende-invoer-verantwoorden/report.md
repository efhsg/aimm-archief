# Ontbrekende invoer verantwoorden

**Status:** open · 14 december 2026

**Doel** — Erwin kan per gevraagd tekort nagaan waarom de agent wel of geen waarde
kon leveren, wat AIMM ermee deed en welk deel van het oordeel daarvan afhangt.
Volg het [MVP-besluit](../../../project/aimm_mvp.md#minimale-datadekking-en-handmatige-aanvullingen).
Geen nieuwe rekenmethode of externe bron.

## Symptoom

In [run 550](../.archive/ontbrekende-invoer-als-aanname/report.md) waren de aanvullingen
bij alle zeven opgeslagen analyses leeg. De [acceptatieproef](http://localhost:8503/ai-chat/index?p=36&run=26779)
laat per aandeel niet zien wat gevraagd is en waarom een waarde ontbreekt.
Of de agent destijds iets had kunnen aanvullen, is onbekend.

## Oorzaak

De prompt vraagt de agent onbewezen posten weg te laten. Het schema in
`application/eerste_analyse_prompt.py` vereist voor elk antwoord een waarde, reden
en bron. In `analytics/_run_input.py` slaat `_aanvullen` posten zonder reden of bron
stil over. Aan de verwerkte aanvullingen alleen is daardoor niet te zien of iets
gevraagd, gemotiveerd opengelaten of genegeerd is.

## Gewenst gedrag

De agent beantwoordt elk begrip uit `gevraagde_invoer` in het bestaande veld
`ontbrekende_invoer`. Prompt en schema bieden dezelfde twee mogelijkheden.

- **Schatting.** Geef `waarde`, `reden` en `bron`. Leg uit hoe de waarde volgt uit
  de aangewezen gegevens in het snapshot, voor de gevraagde periode, eenheid en valuta.
- **Waarde open.** Geef alleen `reden`. Benoem welk bewijs ontbreekt of waarom de
  beschikbare gegevens onbruikbaar zijn.

Vergelijk de antwoorden één keer met de werkelijk gevraagde begrippen.
Bewaar de uitleg bij de analyse of toon haar bij de definitieve weigering.
AIMM meldt zelf welk antwoord ontbreekt of waarom het onbruikbaar is.
Een opgegeven waarde zonder bruikbare bron is een onvolledig antwoord,
ook als er een reden bij staat.
Schrijf de agent geen verklaring toe die hij niet gaf.

Alleen een bruikbare schatting telt als aanvulling in de rekenkopie en de herkomst.
De rekenkern bepaalt welke berekeningen mogelijk zijn en wat dit voor het oordeel
betekent. De dossierweergave, het rapport en de ketenproef lezen dezelfde opgeslagen
uitkomst via hun bestaande interfaces. Ze tonen per gevraagd begrip de uitleg of
melding en het werkelijke gevolg, ook als het oordeel mogelijk blijft.

## Beschermde invarianten

- Werk uitsluitend op het snapshot. Geen extra agentbeurt of wachttijd op bronnen.
- Een open post blijft onbekend. Behoud feiten, geldige nulwaarden, de P0-controle
  en de bestaande rekenregels. Een ontbrekende toelichting blokkeert op zichzelf niets.
- Zonder gevraagde tekorten blijven invoer, berekeningen en oordeel gelijk.
  Oude analyses blijven leesbaar zonder achteraf toegevoegde verklaringen.

## Acceptatie

Gebruik de bestaande analyseproef met vaste invoer. Controleer na opnieuw openen
de opgeslagen uitkomst en de weergave in analyse en rapport.

- Vraag in één analyse twee posten. Een onderbouwde schatting van minderheidsbelangen
  telt mee met bron. De sectorbèta blijft met uitleg open. De vermogenskosten blijven
  onbekend en de onafhankelijke kasstroomprojectie blijft beschikbaar.
- Laat een gevraagd antwoord weg of lever een waarde met alleen `...` als bron.
  AIMM meldt wat misging. De post telt niet mee en de geldige aanvulling blijft staan.
- Vergelijk een volledig snapshot vóór en na de wijziging. Dezelfde invoer levert
  dezelfde bedragen en hetzelfde oordeel zonder nieuwe meldingen.

`sh scripts/verify-proefset-live.sh --acceptatie --alleen NN.AS,DGE.LSE`

Vergelijk de werkelijk gevraagde begrippen met het proefverslag en de opgeslagen
analyse. Zijn er geen tekorten, vermeld dat in de proef. Dan leveren de vaste
gevallen het bewijs voor de verwerking van ontbrekende invoer.

## Onderzoek na Loop 552

Beide terugkerende bronfouten zijn op het laatste checkpoint gereproduceerd.
Oorzaak, beperkingen van het bewijs en de uitvoerbare proef staan in
[het onderzoek naar de broncontrole](broncontrole-onderzoek.md).

## Reparatie na onderzoek van Loop 552

Herstel de laatst gebouwde versie van Loop 552 in een aparte branch. Behoud de
reeds gebouwde verantwoording van elk gevraagd tekort. Een bestaande vindplaats
is op zichzelf geen bewijs voor een nieuwe waarde. Verwijzingen gebruiken
bestaande gestructureerde snapshotgegevens; de leesbare bron blijft voor de eigenaar.

Onderbouw een aanvulling met controleerbare snapshotwaarden of documentcellen
uit de al meegegeven snapshotcitaten. Hergebruik de bestaande documentcijfercontrole
voor getoonde waarde, schaal, valuta en vindplaats. Leg de gebruikte onderbouwing
bij de aanname vast; zonder geldig bewijs blijft de waarde open met uitleg.
Een label van de bron of een ontkenningsfilter bewijst de inhoud niet. Voeg geen
extra AI-beurt, webverzoek of eigen rekenmethode toe. Laat de inhoudelijke keuze van
een schatting herkenbaar en beoordeelbaar; claim geen volledige semantische zekerheid.

Corrigeer de positieve bètaproef die nu een citaat over minderheidsbelangen gebruikt.
Bewijs beide bronregels via de bestaande analyseproef, na teruglezen en in de
rapportgegevens. Gebruik de twee gevallen en controlegevallen uit het onderzoek.
Bestaande analyses blijven leesbaar. Test niet tegen `aimm-dev` en merge of release
niet zonder een latere opdracht.
