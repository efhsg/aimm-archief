# Rapportage-identiteit — De onderneming vinden bij het register van gedeponeerde rapportages

**Status:** ontwerpkeuzes door Erwin akkoord bevonden (8 november 2026: zoeken op naam op de
dossierpagina met bevestiging, één generieke rapportagebron met implementaties per regio);
afgesplitst van de [importspec](../../esef-import/spec.md); specreview 1 verwerkt (RI-01 t/m
RI-08, besluit Erwin bij RI-01: doelnotering kiezen, voorgeselecteerd de EODHD-notering);
nog niet vrijgegeven voor de lus.
**Plan:** [plan van aanpak §5, F2.6/F2.7](../../../../project/aimm_plan_van_aanpak.md#5-fase-2--aandelendossier-en-eerste-data-import).
**Aanleiding:** [besluit 9](../../../../project/aimm_canonical_validatie.md#4-voorgestelde-eigen-getypeerde-structuur):
gedeponeerde rapportages worden de primaire bron voor jaarcijfers. De import van die
rapportages ([importspec](../../esef-import/spec.md)) heeft per notering een betrouwbare
identiteit bij het register nodig. Een LEI typen is foutgevoelig: zoeken op "Ahold Delhaize"
geeft bij GLEIF 8 geldige, actieve entiteiten, waarvan één de beursgenoteerde.
**Bronnen:** [MVP → Lokale bedrijfsdata](../../../../project/aimm_mvp.md#lokale-bedrijfsdata-als-analysebron);
[codestandaard](../../../../.claude/rules/coding-standards.md) (Leespad voor bedrijfsdata, het
patroon van zoeken bij het aanmaken uit F2.1); [testing](../../../../.claude/rules/testing.md).
**Cyclus:** [lus van PromptManager](../../../../.claude/rules/workflow.md#lus-van-promptmanager);
de voortgang staat alleen in de todo.

## Resultaat

De eigenaar zoekt op de dossierpagina op naam naar de onderneming bij het register van
gedeponeerde rapportages en bevestigt een kandidaat. Daarna heeft de notering een
leveranciersidentifier van de rapportagebron. Voor Europa is dat `esef` met de LEI als code.

### 1. De rapportagebron

Evidence krijgt een poort **rapportagebron**, naast die van EODHD, met per regio een adapter.
Deze opdracht levert de eerste twee operaties en de ESEF-adapter; de
[importspec](../../esef-import/spec.md) voegt het ophalen toe.

| Operatie | Invoer | Uitvoer |
|---|---|---|
| Identiteit zoeken | naam, ISIN van het effect | kandidaten: identifier (schema en code), juridische naam, land, status, en de controles "ISIN-koppeling" en "rapportages aanwezig" |
| Rapportages vinden | identifier, periodebereik | nul of meer rapportageverwijzingen (bron-ID, periode-einde, registratiemoment in het register, originele vindplaats) |

- **Rapportages vinden** levert alleen rapportages met een periode-einde binnen het bereik,
  grenzen inclusief, elk met bron-ID, periode-einde, registratiemoment en originele vindplaats. Nul treffers is
  een geldig leeg resultaat. Een onbereikbaar register is een fout, geen lege lijst en geen
  negatieve markering "rapportages aanwezig".
- Per regio verschillen bewust het identiteitsschema (LEI, later CIK) en het register. Die
  horen in de adapter, niet in de poort.
- ESEF-adapter: identiteit zoeken bij GLEIF (`api.gleif.org`, geen sleutel), op naam, met de
  ISIN-koppeling uit GLEIF; rapportages vinden bij `filings.xbrl.org` (XBRL International,
  geen sleutel), op LEI.

### 2. Zoeken en bevestigen op de dossierpagina

- **Zoeken.** De dossierpagina heeft de actie "Rapportage-identiteit zoeken" met een
  zoekveld, voorgevuld met de ondernemingsnaam. Scherm en route zijn bronneutraal. Per
  kandidaat toont het scherm identifier, juridische naam, land en status.
- **Invoer.** De zoekterm volgt de grens van F2.1: na trimmen 2 tot en met 100 tekens;
  anders een invoermelding zonder request. Een effect zonder ISIN kan niet zoeken: de actie
  noemt de reden en doet geen request.
- **CLI.** `aimm identiteit zoek "<naam>" --isin <ISIN>` draait dezelfde zoekoperatie zonder
  database en drukt de kandidaten met hun markeringen af; het slaat niets op.
- **Markeren.** Per kandidaat de twee controles uit de poort. Kandidaten met beide staan
  bovenaan; is er precies één, dan is die voorgeselecteerd. Bij Ahold heeft alleen
  Koninklijke Ahold Delhaize N.V. (`724500C9GNBV20UYRX36`) beide.
- **Doelnotering** (besluit Erwin, 8 november). Heeft het effect één notering, dan is dat de
  doelnotering. Heeft het er meer, dan kiest de eigenaar in de bevestiging; voorgeselecteerd
  is de notering met de geldige EODHD-identifier.
- **Bevestigen.** Pas na bevestiging slaat het systeem de identifier op de doelnotering op.
  Securities krijgt daarvoor een publieke operatie die een leveranciersidentifier aan een
  bestaande notering toevoegt, met dezelfde validatie en uniciteit als bij het aanmaken; de
  identifier is geldig vanaf de bevestigingsdatum, zonder einddatum. Effect, onderneming,
  andere noteringen en bestaande identifiers blijven ongewijzigd. Zoeken slaat niets op.
- **Eén per notering.** Een notering heeft hooguit één geldige identifier per bron. Een
  tweede bevestiging met een andere code wordt geweigerd met `409`; dezelfde bevestiging
  opnieuw voegt niets toe. Bij gelijktijdige bevestigingen blijft er één; de andere krijgt
  `409`. Succes volgt pas na de commit.
- **Toegang.** Zoeken en bevestigen volgen het toegangscontract van de andere routes
  ([implementatieplan §6](../../../../project/aimm_implementation_plan.md#6-single-user-toegang-fase-1b)).
- **Afwijkingen.** Geen treffer: melding. Geen kandidaat met ISIN-koppeling: geen
  voorselectie en een waarschuwing. Meer dan één kandidaat met beide controles: geen
  voorselectie. Status anders dan ACTIVE/ISSUED: waarschuwing bij die kandidaat. Een
  bestaande identifier van deze bron op de notering: de actie toont die en vervangt niets.
- **Netwerk.** Zoeken volgt het patroon van F2.1: de route roept GLEIF en het register aan
  buiten een transactie, slaat niets op, en een onbereikbare dienst geeft `503` met een
  melding. Geen enkel leespad gebruikt dit zoeken.

### 3. Documentatie

- De codestandaard (`.claude/rules/coding-standards.md` → Leespad voor bedrijfsdata) noemt
  naast zoeken bij het aanmaken (F2.1) het zoeken van de rapportage-identiteit als tweede
  uitzondering op "alleen het importpad roept een externe bron aan", met dezelfde grenzen.
- [ARCHITECTURE.md](../../../../ARCHITECTURE.md) noemt de rapportagebron als grens in Evidence,
  met ESEF als eerste adapter.
- De README beschrijft de actie op de dossierpagina.

## Meetbare acceptatie

1. `sh scripts/check.sh` eindigt met exit 0 (`LAAG 1 GESLAAGD`);
   `docker compose run --build --rm test` eindigt met exit 0; de controles uit
   `sh scripts/verify-select.sh` eindigen met exit 0.
2. **Zoeken** (nep-GLEIF en nepregister, met requestteller):
   - Acht kandidaten, waarvan één met ISIN-koppeling en rapportages: die staat bovenaan en is
     voorgeselecteerd; zoeken slaat niets op.
   - Geen treffer, geen kandidaat met ISIN-koppeling, twee kandidaten met beide controles en
     een status LAPSED geven de melding of waarschuwing uit paragraaf 2, zonder voorselectie
     waar dat staat.
   - Een onbereikbare dienst geeft `503`.
   - Een lege term, alleen witruimte en 101 tekens geven een invoermelding; een effect
     zonder ISIN geeft de reden; in alle gevallen nul requests.
   - **Rapportages vinden:** een nepregister met rapportages vóór, op en na de grenzen van
     het bereik levert alleen die op en binnen de grenzen, met bron-ID, periode-einde, registratiemoment en
     vindplaats; een bereik zonder rapportages levert nul verwijzingen; een onbereikbaar
     register is een fout.
3. **Bevestigen** (integratie, PostgreSQL):
   - De `esef`-identifier staat daarna op de gekozen notering, geldig vanaf de
     bevestigingsdatum; een effect met twee noteringen krijgt hem alleen op de gekozen.
   - Een LEI die al aan een andere notering hangt, en een tweede LEI op dezelfde notering,
     worden geweigerd met `409`; dezelfde bevestiging opnieuw voegt niets toe.
   - Twee gelijktijdige bevestigingen met verschillende LEI's op dezelfde notering laten
     er één staan; de andere krijgt `409`.
   - Een opslag die vóór de commit faalt, laat de beginsituatie staan en meldt geen succes.
4. **Toegang:** zoeken en bevestigen zonder geldige toegang geven `401`, bevestigen met een
   vreemde Origin `403` en met een verkeerd mediatype `415`; in alle gevallen nul requests
   naar GLEIF en het register en geen write.
5. **Scherm:** de dossierpagina toont de actie, de kandidaten met hun markeringen en de
   bevestiging. Controle: statische controles en de korte browsercontrole uit `testing.md`.

## Beoordeelbare acceptatie

- De poort bevat geen ESEF-begrippen: schema, register en GLEIF zitten in de adapter.
- De route en het scherm volgen het patroon van zoeken bij het aanmaken (F2.1); geen
  bedrijfslogica in de frontend.

## Beschermde invarianten

- Zoeken slaat niets op; alleen bevestigen schrijft, in één transactie.
- Geen leespad roept GLEIF of het register aan.
- Bestaande identifiers, EODHD-import en het aanmaken van een aandeel wijzigen niet in gedrag.
- De beschermde paden uit `.ai/loop.json` blijven ongewijzigd.

## Acceptatietest eigenaar

Stap 1 is uitvoerbaar door een agent, zonder aimm-dev en zonder database. Stap 2 is de
echte inrichting van Ahold op aimm-dev en is aan Erwin. Het exacte aantal kandidaten toetst
alleen de vaste fixture (acceptatie 2); live kan het register veranderen.

1. Zoek live tegen GLEIF en het register, in de PromptManager-runner:

   ```bash
   docker exec -w /projects/aim/aimm/backend pma_yii uv run --locked aimm identiteit zoek "Ahold Delhaize" --isin NL0011794037
   ```

   Verwacht: exit 0; bovenaan en voorgeselecteerd `724500C9GNBV20UYRX36` (Koninklijke
   Ahold Delhaize N.V.) met "ISIN-koppeling" en "rapportages aanwezig"; geen andere
   kandidaat heeft beide. Leg tijdstip en aantal kandidaten vast in het verslag.
2. Erwin opent op aimm-dev de dossierpagina van Ahold, kiest "Rapportage-identiteit zoeken"
   met "Ahold Delhaize" en bevestigt de voorgeselecteerde kandidaat. Verwacht: dezelfde
   voorselectie; na bevestigen toont het dossier de `esef`-identifier op de notering.

Akkoord als stap 1 exit 0 geeft met de verwachte voorselectie en stap 2 de identifier opslaat.

## Buiten deze opdracht

- Rapportages ophalen, normaliseren en opslaan — de [importspec](../../esef-import/spec.md).
- De SEC-adapter (CIK zoeken via de SEC) — bij het eerste Amerikaanse dossier (Micron).
- De identiteit zoeken bij het aanmaken van een aandeel — kan later dezelfde poort gebruiken.
- De LEI op ondernemingsniveau: de identifier hangt, net als die van EODHD, aan de notering.
