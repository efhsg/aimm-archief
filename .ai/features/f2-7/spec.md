# F2.7 — Begrippencatalogus en volledigheidscontrole (eerste lusproef)

**Status (7 november 2026):** de afgebakende proef is gebouwd, technisch
geverifieerd en gemerged op `main`. De volledige F2.7-acceptatie blijft open wegens
de jaarverslagaansluiting. Zie de [actuele statuscontrole](implementation/report.md#statuscontrole-7-november-2026)
voor bewijs en beperkingen; de [todo](../../../project/aimm_todo.md) blijft de enige
afvinkbare voortgangslijst.
**Plan:** [plan van aanpak §5, F2.7](../../../project/aimm_plan_van_aanpak.md#5-fase-2--aandelendossier-en-eerste-data-import).
**Bronnen:** [canonical-validatie](../../../project/aimm_canonical_validatie.md) §2 (minimale
Ahold-gegevenslijst), §4 punten 5–7 en 10 met de besluiten, §5 (volledigheidscontrole);
[MVP → Minimale datadekking](../../../project/aimm_mvp.md#minimale-datadekking-en-handmatige-aanvullingen);
[codestandaard](../../../.claude/rules/coding-standards.md). Lees ze; deze spec neemt over
wat voor de proef nodig is.

## Resultaat

AIMM heeft in de module Evidence één begrippencatalogus in code en een
volledigheidscontrole die per snapshot laat zien welke vereiste financiële invoer
beschikbaar, ontbrekend, conflicterend of ongeldig is.

- **Catalogus.** Elk begrip uit de tabellen van canonical-validatie §2 staat er precies
  één keer in, met sleutel, definitie, eenheid en valuta, periode-eis (bijvoorbeeld vijf
  afgesloten boekjaren, acht kwartalen, jaar- en kwartaalultimo, peildatum), verwachte
  bron (E, D, H, E→D), verplichting (V, V*, O) en een catalogusversie. Een V*-begrip
  noemt de berekening die het nodig heeft. Een begrip met E→D telt pas als beschikbaar
  na bevestiging tegen het document. Dit is de enige veldcatalogus (MVP).
- **Invoer van de controle.** Gewone getypeerde waarden, geen opslag: de onderneming,
  de peildatum, de boekjaarkalender (verslagperioden met soort, label, begin- en
  einddatum, ook een boekjaar van 53 weken) en de waarnemingen per begrip met periode
  of datum, waarde, eenheid, valuta, bron (leverancier, document of handmatig), of ze
  gekozen zijn en of ze tegen het document zijn bevestigd. Een waarneming uit een
  document is vanzelf bevestigd. Een keuze bewijst geen bevestiging.
- **Controle.** Volgt §5 stap 1–3: vouw elk begrip uit tot de vereiste combinaties van
  begrip en periode of datum, geef elke combinatie één status, en vat samen per begrip
  en per verplichting. Een waarneming is geldig bij de juiste eenheid, valuta en periode
  en een bruikbare waarde. Een gekozen waarneming is bruikbaar als ze geldig is en, bij
  een E→D-begrip, is bevestigd. De eerste regel die past, bepaalt de status:

  | Situatie bij deze combinatie | Status |
  |---|---|
  | Geen waarneming | ontbrekend |
  | Precies één bruikbare gekozen waarneming | beschikbaar, ook naast andere waarnemingen |
  | Meerdere bruikbare gekozen waarnemingen, ook met gelijke waarden | conflicterend |
  | Een gekozen waarneming die niet bruikbaar is, of geen enkele geldige waarneming | ongeldig |
  | Meerdere geldige waarnemingen met verschillende waarden en geen keuze | conflicterend |
  | Geldige waarnemingen met dezelfde waarde en geen keuze | ontbrekend, met de reden dat een keuze ontbreekt |

  Alleen de status beschikbaar draagt een waarde. Elke andere status bij een V-begrip
  maakt het snapshot onvolledig. Elke andere status bij een V*-begrip blokkeert alleen de
  genoemde berekening. Een O-begrip wordt alleen getoond. Het resultaat noemt de
  catalogusversie.
- **Wat "volledig" hier betekent.** De controle toetst of de vereiste invoer als
  waarneming aanwezig is en bij het begrip past. De dekking geldt per rij van
  canonical-validatie §2:
  - Een rij met meerdere grootheden blijft één begrip. De controle bewijst de aanwezigheid
    van de bundel, niet van elk onderdeel. De splitsing volgt bij de normalisatie.
  - Een reeks (koersen, dividenden, splitsingen) telt als één combinatie. De controle
    toetst het verklaarde bereik, niet elke koers of gebeurtenis.
  - "Volledig" betekent dus niet dat de invoer financieel betrouwbaar is. Zie **Buiten
    deze proef**.
- **Testsnapshots.** Twee synthetische Ahold-snapshots als fixture: een volledig
  snapshot, en een bewust onvolledig snapshot zonder de capex van één boekjaar en met
  een conflicterende aandelenstand (leverancier tegenover handmatig).

## Meetbare acceptatie

- `sh scripts/check.sh` eindigt met exit 0 (`LAAG 1 GESLAAGD`).
- `docker compose run --build --rm test` eindigt met exit 0.
- Het volledige testsnapshot geeft voor elke V-combinatie de status beschikbaar en de
  samenvatting "volledig".
- Het onvolledige testsnapshot geeft precies twee afwijkingen: capex van het
  weggelaten boekjaar is ontbrekend en de aandelenstand op de peildatum is
  conflicterend. Alle andere V-combinaties zijn beschikbaar; de samenvatting is
  "onvolledig".
- Een combinatie zonder status beschikbaar heeft in het resultaat geen waarde: geen nul,
  geen benadering en geen waarde van een andere periode.
- Een waarneming met een andere valuta of eenheid dan het begrip vraagt (bijvoorbeeld
  USD voor een EUR-begrip) krijgt de status ongeldig en telt niet als beschikbaar.
- Een V-combinatie met een andere status dan beschikbaar maakt de samenvatting
  "onvolledig".
- Een V*-begrip zonder volledige beschikbaarheid maakt het snapshot niet onvolledig en
  noemt de geblokkeerde berekening; een O-begrip zonder beschikbaarheid verandert de
  samenvatting niet.
- Een gekozen E→D-waarneming van leverancier of handmatig is zonder bevestiging ongeldig
  en na bevestiging beschikbaar.
- Vijf afgesloten boekjaren vóór de peildatum worden vijf jaarperioden uit de
  boekjaarkalender, inclusief een boekjaar van 53 weken; acht kwartalen worden acht
  kwartaalperioden.
- Een boekjaarkalender met te weinig afgesloten perioden, of met omgekeerde, dubbele of
  overlappende perioden, geeft een fout. De controle verkleint de vereiste historie niet
  en levert dan geen samenvatting.
- Twee keer dezelfde invoer geeft hetzelfde resultaat; de controle doet geen
  leveranciers- of netwerkaanroep en geen databasequery.

## Beoordeelbare acceptatie

- De catalogus komt overeen met canonical-validatie §2: dezelfde begrippen, perioden,
  eenheden, bronnen en V/V*/O. Afwijkingen zijn met reden vastgelegd in de code of het
  verslag, niet stilzwijgend.
- De statussen en de samenvatting zijn zonder de code te lezen te begrijpen: per
  begrip en periode de status, en bij V* de geblokkeerde berekening.
- De code volgt de codestandaard: catalogus en controle zijn rekenkern zonder
  SQLAlchemy, FastAPI of andere infrastructuur; publieke typen staan in de contracten
  van Evidence; geen generiek framework, geen repository per begrip.
- De tests zijn kort en toetsen onderscheidend gedrag (de vier statussen, V tegenover
  V* en O, de periodeuitvouwing), geen implementatiedetails.

## Beschermde invarianten

- Geen databasemigratie en geen wijziging aan bestaande tabellen: een merge van deze
  proef blijft met `sh scripts/release.sh --revert <merge-sha>` terug te zetten.
- Het importpad en leespad van F2.6 (Evidence-import, ruwe leveringen, koersen en
  kapitaalhandelingen) blijven ongewijzigd in gedrag; de bestaande tests blijven groen.
- Onbekend blijft onbekend: nergens een nulwaarde, standaardvaluta of benadering voor
  ontbrekende invoer.
- Geen echte leveranciersdata in Git; de testsnapshots zijn synthetisch.
- Geen netwerkaanroep naar een leverancier vanuit de catalogus of de controle.
- De beschermde paden uit `.ai/loop.json` (controles, verify-scripts, release- en
  deployscript, CI, hooks en de test- en lintconfiguratie) blijven ongewijzigd.

## Acceptatietest eigenaar

Erwin voert na de release uit en beoordeelt:

1. Legt de catalogus naast de tabellen van canonical-validatie §2 en controleert
   begrippen, perioden, eenheden, bronnen en V/V*/O.
2. Draait in een worktree of de hoofdmap
   `cd backend && uv run --locked pytest -m "not integration" -v -k volledigheid` en
   ziet bij het onvolledige snapshot precies de ontbrekende capex en de
   conflicterende aandelenstand, zonder ingevulde waarde.
3. Controleert dat aimm-dev na de deploy draait en dat de aandelenpagina en de
   bedrijfsdata van F2.6 ongewijzigd werken.

Voorwaarde voor het afvinken van F2.7 in de todo (niet voor deze proef): de aansluiting
op het jaarverslag van D&A, schuld met of zonder leases, capex en leaseaflossingen
(canonical-validatie §4, Open voorwaarde). Tot die er is, blijven die begrippen E→D en
dus niet beschikbaar zonder documentbevestiging. De aparte opdracht staat in
[F2.7 jaarverslagaansluiting](../f2-7-jaarverslagaansluiting/spec.md).

## Buiten deze proef

- Normalisatie van `fundamentals` naar financiële waarnemingen — de mapping van
  juist de E→D-begrippen hangt af van de open aansluiting op het jaarverslag.
- Opslag van snapshots, selecties en het resultaat bij het snapshot — snapshots
  ontstaan met de expliciete bronselectie van F2.9.
- Handmatige aanvullingen en correcties invoeren — F2.9; de testsnapshots bevatten een
  handmatige waarneming als fixture.
- Een scherm of API-route voor de controle — de eerste analyse (fase 3) bepaalt waar
  het resultaat nodig is.
- Bronregels uit canonical-validatie §3 en §4 punt 6 — de optelling van kwartalen tot het
  jaar, de afkeuring van een onbevestigde leveranciersnul, en de soort, het toegestane
  teken en de tekenconventie per begrip. Deze regels vragen genormaliseerde
  leverancierswaarden en horen bij de normalisatie ([to-do](../../../project/aimm_todo.md)).
  Tot die tijd bereiken geen echte leverancierswaarden de controle.
- De inhoud van reeksen en de onderdelen van bundels — zie **Wat "volledig" hier betekent**.
