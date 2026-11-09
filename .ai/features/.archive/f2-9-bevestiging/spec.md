# F2.9 bevestiging — Boekjaarkalender en bevestiging met twee bronnen

**Status:** ontwerp door Erwin akkoord bevonden (9 november 2026), inclusief de eigenaartest
op aimm-dev na de release; specreview 1 verwerkt (FB-001 t/m FB-006). Eerste van drie specs voor F2.9 (zie [Route F2.9](#route-f29)).
**Plan:** [plan van aanpak §5, F2.9](../../../../project/aimm_plan_van_aanpak.md#5-fase-2--aandelendossier-en-eerste-data-import).
**Aanleiding:** [besluit 8](../../../../project/aimm_canonical_validatie.md#4-voorgestelde-eigen-getypeerde-structuur)
(een leveranciersbedrag telt pas na bevestiging per begrip en periode) en besluit 9 (bevestigd
is een waarde als twee onafhankelijke bronnen gelijk zijn; alleen een verschil vraagt de
eigenaar). Sinds de [ESEF-import](../esef-import/spec.md) zijn er twee bronnen voor
jaarcijfers: ESEF en EODHD. Een opgeslagen boekjaarkalender ontbreekt nog; zonder kalender
is geen waarneming aan een verslagperiode te koppelen.
**Bronnen:** [canonical-validatie](../../../../project/aimm_canonical_validatie.md) §3
(boekjaren en verslagperioden) en §4 (punt 5, besluiten 8 en 9);
[MVP → Minimale datadekking](../../../../project/aimm_mvp.md#minimale-datadekking-en-handmatige-aanvullingen);
[F2.7-normalisatie](../f2-7-normalisatie/spec.md) §4 (koppeling aan
verslagperioden); [codestandaard](../../../../.claude/rules/coding-standards.md);
[testing](../../../../.claude/rules/testing.md).
**Cyclus:** [lus van PromptManager](../../../../.claude/rules/workflow.md#lus-van-promptmanager);
de voortgang staat alleen in de todo.

## Route F2.9

F2.9 komt in drie specs, elk met een eigen run. Elke stap is op zichzelf bruikbaar.

1. **Bevestiging (deze spec).** Boekjaarkalender opslaan; per begrip en periode tonen of ESEF
   en EODHD dezelfde waarde geven. Alleen lezen en de kalender schrijven; geen keuze.
2. **Handmatige waarneming.** Aanvullen en corrigeren met waarde, eenheid, valuta, periode,
   bron en reden; een correctie verwijst naar de betwiste waarneming. Een vindplaats in een
   document (document, pagina of passage) maakt het document een derde bron voor de
   bevestiging. Dit is de eerste verwijzing naar een document, dus die spec bouwt ook de
   blokkade: een document met een verwijzing wordt ingetrokken, niet gewist (MVP →
   Documentinhoud).
3. **Keuze en snapshot.** Een bevestigde waarde is de voorgestelde keuze; bij een conflict
   kiest de eigenaar met reden. Een onveranderlijk snapshot bewaart de keuzes, de uitkomst van
   de volledigheidscontrole en de catalogusversie (rondt F2.7 af). Een herimport overschrijft
   geen keuze; nieuw tegenbewijs wordt een zichtbaar conflict. De catalogus volgt besluit 8
   (bron E voor bedragen wordt E→D). Daarna is de F2.9-acceptatie uit het plan van aanpak
   volledig te toetsen.

## Resultaat

Evidence bewaart per onderneming een boekjaarkalender met de echte begin- en einddatum van
elk boekjaar en kwartaal, met bron. Een pure functie koppelt de actuele ESEF- en
EODHD-waarnemingen aan die kalender en geeft per begrip en periode één bevestigingsstatus,
met de waarde en vindplaats per bron. De CLI toont de kalender en de bevestiging, zonder
netwerk.

### 1. Boekjaarkalender

- **Periode.** Onderneming, soort (`boekjaar` of `kwartaal`), label, begin en einde
  (inclusief), bron en optioneel de EODHD-sleutel. Labels: `2025` voor een boekjaar,
  `2025-Q1` voor een kwartaal, zoals de bestaande `ReportingPeriod`.
- **Bron** is verplicht en vrije tekst met de vindplaats, bijvoorbeeld
  `ESEF filing 23719` of `jaarverslag 2025, p. 12`. Een kalender wordt nooit uit datums
  afgeleid (canonical-validatie §3).
- **EODHD-sleutel.** De leverancierssleutel (kalenderlabel, zoals `2025-12-31`) die bij deze
  periode hoort. Dit is de expliciete periodekoppeling uit F2.7-normalisatie §4; jaar en Q4
  mogen dezelfde sleutel hebben, met elk hun eigen soort.
- **Validatie vóór opslag.** Begin niet na einde. Een boekjaar duurt 364 tot en met 371 dagen
  (52 of 53 weken, of een kalenderjaar); een kwartaal 77 tot en met 119 dagen (Ahold Q1 is
  16 weken). Het label past bij de soort. Actuele perioden van dezelfde soort overlappen
  niet. Een kwartaal ligt binnen het boekjaar met hetzelfde jaartal, als dat boekjaar is
  vastgelegd. Een EODHD-sleutel komt per soort hooguit één keer voor. Deze regels gelden
  voor de actuele kalender ná het vastleggen, dus ook als een nieuw of gecorrigeerd boekjaar
  een bestaand kwartaal buiten zich zou laten vallen. Ongeldige invoer wordt geweigerd met
  de reden en verandert niets.
- **Corrigeren.** Opnieuw vastleggen van hetzelfde label vervangt de actuele periode; de
  vorige blijft bewaard (schema `evidence` blijft alleen toevoegen). De validatie toetst
  tegen de actuele perioden zonder de vervangen periode.
- **Per onderneming.** Elke onderneming heeft een eigen kalender; alle regels hierboven
  gelden per onderneming. Twee ondernemingen mogen hetzelfde label en dezelfde
  EODHD-sleutel hebben. Effecten van dezelfde onderneming delen haar kalender.
- **Opslag.** Een migratie voegt de tabel `evidence.fiscal_periods` toe, met onderneming
  (`uuid`, zonder verwijzing naar een tabel van Securities), soort, label, begin, einde, bron,
  EODHD-sleutel en vastlegmoment. Actueel is per onderneming, soort en label de laatst
  vastgelegde. `aimm_app` mag alleen lezen en toevoegen. Vastleggen gebeurt in één
  transactie, onder een lock per onderneming, zodat twee gelijktijdige schrijvers de
  overlapcontrole niet omzeilen.

### 2. Bevestiging

Een pure functie in de rekenkern van Evidence, onder het bestaande infrastructuurverbod
voor die rekenkern; `backend/pyproject.toml` (beschermd pad) verandert niet. Invoer: de actuele kalender, de actuele
`fundamentals`-waarnemingen van EODHD en de actuele ESEF-selectie.

- **Koppelen.** EODHD via de EODHD-sleutel van de kalender (`PeriodLink`, bestaande regels
  van `couple_financials`). ESEF op de echte datums: een stroom koppelt aan de periode met
  precies dezelfde begin- en einddatum en soort `boekjaar`; een stand aan het einde van een
  vastgelegde periode. Een waarneming zonder passende periode telt niet mee en wordt
  getoond als niet gekoppeld, met begrip, periode en bron.
- **Bronsoort.** `esef` en `eodhd` zijn onafhankelijke bronnen (besluit 9). Twee
  ESEF-waarnemingen uit verschillende filings zijn één bronsoort.
- **Status per begrip en periode of datum**, alleen voor combinaties met minstens één
  gekoppelde waarneming. Precies één status, in deze volgorde:
  1. **conflict**: twee gekoppelde waarden verschillen, ook als er maar één bronsoort is.
     De reden noemt de waarden met hun vindplaats: tussen bronnen (`esef 89356000000,
     eodhd 89357000000`), binnen ESEF (`herpresentatie: filing A …, filing B …`) of binnen
     EODHD (een jaar- en een kwartaalstand op dezelfde datum met een andere waarde);
  2. **bevestigd**: beide bronsoorten hebben een waarde en alle waarden zijn gelijk;
  3. **één bron**: alleen één bronsoort heeft een waarde en die waarden zijn gelijk
     (bijvoorbeeld een kwartaal, dat alleen EODHD levert, of `resultaat_voor_belasting`,
     dat alleen ESEF levert).
- **Gelijk** is numeriek gelijk (`92352000000.00` en `92352000000`), met dezelfde eenheid en
  valuta. Geen afrondingsmarge. Een verschil in eenheid of valuta is een conflict met die
  reden. Een nul telt als waarde: een leveranciersnul die ESEF bevestigt, is bevestigd.
- **Per bronwaarde** de vindplaats: bronsoort, filing-ID of levering, en bronpad.
- **Niets wordt gekozen of opgeslagen.** De uitkomst wordt bij elke leesactie opnieuw
  berekend. `Observation.chosen` en de volledigheidscontrole veranderen niet; dat hoort bij
  spec 3.

### 3. Bediening (CLI)

- `aimm kalender toon <effect-id>`: de actuele kalender van de onderneming van het effect,
  daarna de jaarperioden (begin en einde) uit de actuele ESEF-selectie die nog niet in de
  kalender staan, met het filing-ID, als voorstel om vast te leggen. Ook de vergelijkende
  cijfers van een filing leveren een voorstel.
- `aimm kalender vastleggen <effect-id> --soort boekjaar|kwartaal --label <label> --begin
  <datum> --einde <datum> --bron <tekst> [--eodhd <datum>]`.
- `aimm bevestiging <effect-id>`: per begrip (in catalogusvolgorde) en periode
  (chronologisch) de status, de waarde per bron met vindplaats, en de reden bij een
  conflict; daarna de niet-gekoppelde waarnemingen; tot slot het aantal per status.
- Het effect bepaalt de onderneming (Securities). De notering per bron volgt dezelfde keuze
  als de import (`import_target`: precies één geldige identifier). Heeft het effect nul
  geldige identifiers voor een bron, dan meldt de uitvoer dat die bron ontbreekt; dat is
  geen fout. Meer dan één geldige identifier is wel een fout: een niet-nulle exitstatus met
  de reden, zonder willekeurige keuze.
- Onbekend effect of ongeldige invoer: een niet-nulle exitstatus met de reden. Lezen roept
  geen leverancier en geen register aan (MVP, lokaal gegevenscontract).
- HTTP, OpenAPI en frontend blijven ongewijzigd; de weergave in het dossier komt met spec 3.

### 4. Documentatie

- De README beschrijft de drie commando's.
- De canonical-validatie §4, punt 5, noemt dat de kalender nu wordt opgeslagen, met bron per
  periode.

## Meetbare acceptatie

1. `sh scripts/check.sh` eindigt met exit 0 (`LAAG 1 GESLAAGD`);
   `docker compose run --build --rm test` eindigt met exit 0; de controles uit
   `sh scripts/verify-select.sh` eindigen met exit 0.
2. **Kalender** (integratie):
   - een boekjaar van 52 en van 53 weken en een kwartaal van 16 weken worden opgeslagen en
     teruggelezen;
   - geweigerd, met reden en zonder opslag: begin na einde, een boekjaar van 357 dagen, een
     kwartaallabel bij soort `boekjaar`, een overlappend boekjaar, een kwartaal buiten zijn
     vastgelegde boekjaar, een EODHD-sleutel die al bij een ander boekjaar hoort, een lege
     bron;
   - opnieuw vastleggen van `2025` met een ander einde maakt de nieuwe periode actueel; de
     vorige rij bestaat nog;
   - met `2025-Q1` van 30 december 2024 tot en met 20 april 2025 vastgelegd, wordt boekjaar
     `2025` van 6 januari 2025 tot en met 4 januari 2026 geweigerd, zowel als nieuw jaar als
     als correctie van een bestaand jaar `2025` (30 december 2024 tot en met 28 december
     2025); de actuele kalender en de historie blijven gelijk;
   - ondernemingen A en B leggen elk `2025` vast met sleutel `2025-12-31` en andere datums:
     beide slagen, en elk effect toont alleen de kalender van zijn eigen onderneming;
   - een onbekend effect bij `kalender toon`, `kalender vastleggen` en `bevestiging` geeft
     een niet-nulle exitstatus met reden en schrijft niets;
   - twee gelijktijdige schrijvers met overlappende boekjaren: precies één slaagt.
3. **Bevestiging** (puur, synthetische waarden, geen echte leveringsdata):
   - ESEF en EODHD gelijk (ook `100.00` tegenover `100`) geeft bevestigd met beide
     vindplaatsen;
   - ESEF 100 en EODHD 101 geeft conflict met beide waarden in de reden;
   - twee ESEF-filings met 100 en 99 voor dezelfde periode geeft conflict (herpresentatie),
     met en zonder EODHD 100; twee ESEF-filings met 100 zonder EODHD geeft één bron;
   - een EODHD-jaarstand 100 en -kwartaalstand 99 op dezelfde datum geeft conflict;
   - alleen EODHD (een kwartaal) geeft één bron; EODHD 0 en ESEF 0 geeft bevestigd;
   - dezelfde waarde in een andere valuta geeft conflict;
   - een EODHD-jaarsleutel `2025-12-31` koppelt via de kalender aan boekjaar 2025
     (30 december 2024 tot en met 28 december 2025); een ESEF-stroom met begin 1 januari
     2025 koppelt niet en staat bij de niet-gekoppelde waarnemingen; een ESEF-stand op
     28 december 2025 koppelt aan het einde van dat boekjaar;
   - zonder kalender is alles niet gekoppeld en is er geen status.
4. **CLI** (integratie, nepleverancier en nepregister): na een EODHD- en een ESEF-import
   toont `aimm bevestiging` de verwachte statussen; lezen met geblokkeerd netwerk geeft
   dezelfde uitvoer en nul requests. Een effect zonder `esef`-identifier toont dat ESEF
   ontbreekt, met exit 0. Een effect met twee noteringen die elk een geldige
   `eodhd`-identifier hebben, geeft een niet-nulle exitstatus met de reden, zonder request.
   Bij twee ondernemingen koppelt `bevestiging` alleen de waarnemingen van het eigen effect
   aan de eigen kalender.
5. De bestaande tests van import, normalisatie en volledigheidscontrole blijven ongewijzigd
   groen; `CATALOG_VERSION` blijft 4.

## Beoordeelbare acceptatie

- De bevestiging is een pure functie zonder opslag, netwerk of klok; de CLI delegeert aan een
  use-case die lezen en berekenen coördineert (Securities-patroon).
- Er is geen afleiding van perioden uit datums: koppelen gebeurt alleen via de vastgelegde
  kalender (EODHD-sleutel of exacte datums bij ESEF).
- Tests toetsen onderscheidend gedrag (koppeling, gelijkheid, herpresentatie, validatie,
  gelijktijdigheid), geen implementatiedetails.

## Beschermde invarianten

- Onbekend blijft onbekend: geen nul, standaardvaluta of afgeleide periode.
- Import, normalisatie en leespad van EODHD en ESEF wijzigen niet in gedrag.
- Geen keuze, snapshot of wijziging van de volledigheidscontrole.
- Schema `evidence` blijft alleen toevoegen; de migratie is uitsluitend vooruit.
- Lezen veroorzaakt nul leverancier- en registerrequests.
- De beschermde paden uit `.ai/loop.json` blijven ongewijzigd.

## Acceptatietest eigenaar

De acceptatieomgeving van de lus heeft alleen de fictieve seed en geen EODHD-sleutel; twee
echte bronnen zijn daar niet te tonen. De automatische controles bewijzen het gedrag op de
branch. Deze stap toetst de echte gegevens en is aan Erwin, op aimm-dev, na de release. Hij
schrijft alleen kalenderperioden; dat is gewoon gebruik.

Voorwaarde: Ahold heeft op aimm-dev een geslaagde `fundamentals`-import van EODHD en een
geslaagde ESEF-import (gratis, geen sleutel). Alle commando's draaien in de hoofdmap.

1. Open het Ahold-dossier in de browser en neem het effect-ID uit de adresbalk
   (`/aandelen/<id>`) over in de shell:

   ```bash
   AHOLD=…   # het gekopieerde effect-ID
   docker compose run --rm api aimm kalender toon "$AHOLD"
   ```

   Verwacht: een lege kalender en als voorstel onder meer boekjaar 2025 van 30 december 2024
   tot en met 28 december 2025 en boekjaar 2024 van 1 januari 2024 tot en met 29 december
   2024, beide met filing-ID 23719 (de filing over 2025 bevat 2024 als vergelijkende
   cijfers).
2. Leg beide jaren vast:

   ```bash
   docker compose run --rm api aimm kalender vastleggen "$AHOLD" --soort boekjaar --label 2025 --begin 2024-12-30 --einde 2025-12-28 --bron "ESEF filing 23719" --eodhd 2025-12-31
   docker compose run --rm api aimm kalender vastleggen "$AHOLD" --soort boekjaar --label 2024 --begin 2024-01-01 --einde 2024-12-29 --bron "ESEF filing 23719" --eodhd 2024-12-31
   docker compose run --rm api aimm kalender toon "$AHOLD"
   ```

   Verwacht: drie keer exit 0; de kalender toont beide jaren met bron en sleutel.
3. Toon de bevestiging:

   ```bash
   docker compose run --rm api aimm bevestiging "$AHOLD"
   ```

   Verwacht, in miljoenen en volgens de [ESEF-proef van 8 november](../../../../project/aimm_canonical_validatie.md#4-voorgestelde-eigen-getypeerde-structuur):
   - 2025: `netto_omzet` 92.352 en `liquide_middelen` 3.547 bevestigd;
   - 2024: conflict bij `netto_omzet` (ESEF 89.356, EODHD 89.357), `liquide_middelen`
     (6.157, 6.169), `kortlopende_beleggingen` (323, 40) en `handelsvorderingen`
     (2.721, 2.946);
   - `resultaat_voor_belasting` 2025 met één bron (ESEF 2.895).

Akkoord als de stappen deze uitkomsten geven. Heeft EODHD zijn waarden sinds 8 november
gewijzigd, of verschillen de filings over 2024 onderling (een herpresentatie), dan noteert
het verslag de waarden en beoordeelt Erwin of de status klopt.

## Buiten deze opdracht

- Handmatige waarnemingen, documentvindplaats als derde bron en de verwijderblokkade —
  spec 2.
- Keuze, snapshots, catalogus E→D voor bedragen, koppeling aan de volledigheidscontrole en
  de weergave in het dossier — spec 3.
- Kwartalen bevestigen: ESEF heeft geen kwartalen; dat kan pas met een documentpassage
  (spec 2).
- Een kalender automatisch uit ESEF overnemen: `kalender toon` stelt voor, de eigenaar legt
  vast.
- Rapportagevaluta en verslaggevingsstandaard per boekjaar opslaan.
