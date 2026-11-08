# Rapportage-identiteit — De onderneming vinden bij het register van gedeponeerde rapportages

**Status:** ontwerpkeuzes door Erwin akkoord bevonden (8 november 2026: zoeken op naam op de
dossierpagina met bevestiging, één generieke rapportagebron met implementaties per regio);
afgesplitst van de [importspec](../esef-import/spec.md); wacht op specreview, nog niet
vrijgegeven voor de lus.
**Plan:** [plan van aanpak §5, F2.6/F2.7](../../../project/aimm_plan_van_aanpak.md#5-fase-2--aandelendossier-en-eerste-data-import).
**Aanleiding:** [besluit 9](../../../project/aimm_canonical_validatie.md#4-voorgestelde-eigen-getypeerde-structuur):
gedeponeerde rapportages worden de primaire bron voor jaarcijfers. De import van die
rapportages ([importspec](../esef-import/spec.md)) heeft per notering een betrouwbare
identiteit bij het register nodig. Een LEI typen is foutgevoelig: zoeken op "Ahold Delhaize"
geeft bij GLEIF 8 geldige, actieve entiteiten, waarvan één de beursgenoteerde.
**Bronnen:** [MVP → Lokale bedrijfsdata](../../../project/aimm_mvp.md#lokale-bedrijfsdata-als-analysebron);
[codestandaard](../../../.claude/rules/coding-standards.md) (Leespad voor bedrijfsdata, het
patroon van zoeken bij het aanmaken uit F2.1); [testing](../../../.claude/rules/testing.md).
**Cyclus:** [lus van PromptManager](../../../.claude/rules/workflow.md#lus-van-promptmanager);
de voortgang staat alleen in de todo.

## Resultaat

De eigenaar zoekt op de dossierpagina op naam naar de onderneming bij het register van
gedeponeerde rapportages en bevestigt een kandidaat. Daarna heeft de notering een
leveranciersidentifier van de rapportagebron. Voor Europa is dat `esef` met de LEI als code.

### 1. De rapportagebron

Evidence krijgt een poort **rapportagebron**, naast die van EODHD, met per regio een adapter.
Deze opdracht levert de eerste twee operaties en de ESEF-adapter; de
[importspec](../esef-import/spec.md) voegt het ophalen toe.

| Operatie | Invoer | Uitvoer |
|---|---|---|
| Identiteit zoeken | naam, ISIN van het effect | kandidaten: identifier (schema en code), juridische naam, land, status, en de controles "ISIN-koppeling" en "rapportages aanwezig" |
| Rapportages vinden | identifier, periodebereik | nul of meer rapportageverwijzingen (bron-ID, periode-einde, originele vindplaats) |

- Per regio verschillen bewust het identiteitsschema (LEI, later CIK) en het register. Die
  horen in de adapter, niet in de poort.
- ESEF-adapter: identiteit zoeken bij GLEIF (`api.gleif.org`, geen sleutel), op naam, met de
  ISIN-koppeling uit GLEIF; rapportages vinden bij `filings.xbrl.org` (XBRL International,
  geen sleutel), op LEI.

### 2. Zoeken en bevestigen op de dossierpagina

- **Zoeken.** De dossierpagina heeft de actie "Rapportage-identiteit zoeken" met een
  zoekveld, voorgevuld met de ondernemingsnaam. Scherm en route zijn bronneutraal. Per
  kandidaat toont het scherm identifier, juridische naam, land en status.
- **Markeren.** Per kandidaat de twee controles uit de poort. Kandidaten met beide staan
  bovenaan; is er precies één, dan is die voorgeselecteerd. Bij Ahold heeft alleen
  Koninklijke Ahold Delhaize N.V. (`724500C9GNBV20UYRX36`) beide.
- **Bevestigen.** Pas na bevestiging slaat het systeem de identifier op de notering op, via
  de bestaande Securities-operatie met de bestaande controle op dubbele codes. Zoeken slaat
  niets op.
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
- [ARCHITECTURE.md](../../../ARCHITECTURE.md) noemt de rapportagebron als grens in Evidence,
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
3. **Bevestigen:** de `esef`-identifier staat daarna op de notering; een LEI die al aan een
   andere notering hangt, wordt geweigerd met `409`; een bestaande identifier blijft staan.
4. **Scherm:** de dossierpagina toont de actie, de kandidaten met hun markeringen en de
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

1. Een agent draait de zoekoperatie van de ESEF-adapter tegen de echte diensten, in de
   PromptManager-runner, en legt commando en uitvoer vast in het verslag. Verwacht voor
   "Ahold Delhaize" met ISIN `NL0011794037`: 8 kandidaten; alleen `724500C9GNBV20UYRX36`
   heeft "ISIN-koppeling" en "rapportages aanwezig".
2. Erwin opent op aimm-dev de dossierpagina van Ahold, kiest "Rapportage-identiteit zoeken"
   met "Ahold Delhaize" en bevestigt de voorgeselecteerde kandidaat. Verwacht: dezelfde 8
   kandidaten en voorselectie; na bevestigen toont het dossier de `esef`-identifier.

Akkoord als beide stappen de verwachte kandidaat tonen en stap 2 de identifier opslaat.

## Buiten deze opdracht

- Rapportages ophalen, normaliseren en opslaan — de [importspec](../esef-import/spec.md).
- De SEC-adapter (CIK zoeken via de SEC) — bij het eerste Amerikaanse dossier (Micron).
- De identiteit zoeken bij het aanmaken van een aandeel — kan later dezelfde poort gebruiken.
- De LEI op ondernemingsniveau: de identifier hangt, net als die van EODHD, aan de notering.
