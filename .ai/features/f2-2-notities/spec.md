# F2.2 notities — Rijke notities met bronverwijzing in het dossier

**Sluit:** F2.2. Opdracht 1 in de [todo](../../../project/aimm_todo.md).
**Status:** opgesteld op 11 november 2026; de besluiten hieronder heeft Erwin op 12 november
genomen. [F2.3 zoeken in notities](../f2-3-zoeken-notities/spec.md)
bouwt hierop voort. F2.8 zoeken staat op `main`; de bouw start vanaf de actuele `main`.
**Plan:** [plan van aanpak §5, F2.2](../../../project/aimm_plan_van_aanpak.md#5-fase-2--aandelendossier-en-eerste-data-import):
een Tiptap-document met opmaak en ondersteunde verwijzing opslaan, heropenen en wijzigen.
**Bronnen:** [techstack, teksteditor](../../../project/aimm_techstack.md#teksteditor--tiptap-vastgesteld)
en [documentopslag](../../../project/aimm_techstack.md#documentopslag-en-zoeken--vastgesteld);
[MVP, modules](../../../project/aimm_mvp.md#3-modules-en-eigenaarschap);
[codestandaard](../../../.claude/rules/coding-standards.md); [testing](../../../.claude/rules/testing.md).
**Cyclus:** [lus van PromptManager](../../../.claude/rules/workflow.md#lus-van-promptmanager).

## Besluiten (Erwin, 12 november 2026)

1. **Module Equity Intelligence.** Notities zijn eigen onderzoek, geen brongegeven; het MVP
   plaatst Research en these bij Equity Intelligence. Nieuw: `backend/src/aimm/equity_intelligence/`
   volgens het [Securities-patroon](../../../.claude/rules/coding-standards.md#referentiepatroon-securities),
   met schema `equity_intelligence`.
2. **Eén soort verwijzing:** een bronverwijzing naar een pagina of passage van een document
   van hetzelfde effect (document-ID en positie, getypeerd). Geen links naar het web.
3. **Een verwijzing houdt een document niet vast.** Verwijderen van een document blijft zoals
   het is; de notitie houdt de verwijzing en toont "bron niet meer beschikbaar". Zo is geen
   transactie over twee modules nodig. Niet gekozen: intrekken zoals bij een waarneming.
4. **Alleen de actuele inhoud, plus verwijderen.** Een revisienummer voorkomt ongemerkt
   overschrijven; een notitie is te verwijderen, definitief en zonder prullenbak. Geen
   versiegeschiedenis.
5. **De zoektekst ontstaat al bij opslaan.** Elke notitie krijgt vanaf het begin de afgeleide
   `search_text`, zodat F2.3 geen bestaande notities hoeft te vullen. Een bronverwijzing
   levert geen zoektekst: haar label komt van Evidence, en een herbouw kan een verwijderd
   document niet meer lezen. Dat wijkt af van de
   [techstack](../../../project/aimm_techstack.md#documentopslag-en-zoeken--vastgesteld),
   die zichtbare labels van eigen nodes vindbaar wil maken. Niet gekozen: de bestandsnaam bij
   opslaan als label in de node vastleggen.

## Resultaat

### 1. Opslag en contract

- De bij start volgende migratie, met de actuele Alembic-head als voorganger, maakt
  `equity_intelligence.notes`: `id`, `security_id`,
  `title`, `content` (`jsonb`), `schema_version` (1), `revision`, `search_text`, `created_at`,
  `updated_at`. Geen verwijzende sleutel naar een tabel van een andere module. `aimm_app` mag lezen,
  toevoegen, wijzigen en verwijderen.
- De backend valideert de inhoud zelf, onafhankelijk van React. Toegestaan zijn precies de
  nodes `doc`, `paragraph`, `text`, `hardBreak`, `heading` (niveau 2 en 3), `bulletList`,
  `orderedList`, `listItem`, `blockquote` en `sourceReference`, en de marks `bold` en `italic`,
  met alleen de attributen die de geconfigureerde editor oplevert. `sourceReference` heeft
  `documentId` (UUID) en `position` (geheel getal vanaf 1). Ongeldig: een andere node, mark of
  attribuut, een NUL-teken, nesting dieper dan 20, inhoud groter dan 1 MB als JSON, of een
  titel die na trimmen leeg is of langer dan 200 tekens.
- Een bronverwijzing die nieuw is ten opzichte van de opgeslagen revisie moet wijzen naar een
  bestaande pagina of passage van een document van hetzelfde effect (via het publieke
  contract van Evidence). Een verwijzing die al in de opgeslagen revisie stond, blijft
  toegestaan, ook als het document intussen weg is.
- `search_text` is de leesbare tekst van de inhoud, gemaakt door een pure extractor zonder
  React of database. De extractor volgt de leesvolgorde, voegt tekst die door opmaak is
  gesplitst zonder spatie samen, scheidt blokken (alinea, kop, lijstitem, citaat) met een
  regeleinde en maakt van `hardBreak` een regeleinde. Nodenamen, attributen en
  bronverwijzingen leveren geen tekst. Inhoud en `search_text` worden in dezelfde transactie
  opgeslagen; `search_text` is niet via de API te wijzigen.

### 2. HTTP

Onder `/api/v1/securities/{security_id}/notes`, met dezelfde toegang als de documentroutes.

- `GET`: de notities van dit effect, laatst gewijzigd eerst: ID, titel, revisie, `updated_at`.
- `POST` met titel en inhoud: `201` met de notitie, revisie 1.
- `GET /{note_id}`: de notitie met inhoud, en per bronverwijzing bestandsnaam, mediatype,
  `withdrawn_at` en `available` (false als het document of de positie niet meer bestaat).
- `PUT /{note_id}` met titel, inhoud en de verwachte `revision`: `200` met revisie + 1. Een
  andere opgeslagen revisie geeft `409` met de actuele revisie; er is niets gewijzigd.
  Ongewijzigde titel en inhoud geven `200` zonder nieuwe revisie.
- `DELETE /{note_id}?revision=N`: `204`; de notitie is definitief weg. Een andere opgeslagen
  revisie geeft `409` met de actuele revisie; er is niets verwijderd. Daarna geeft elke route
  voor die notitie `404`.
- Ongeldige invoer `422` met de reden; onbekend effect, onbekende notitie of een notitie van
  een ander effect `404`.

### 3. Dossier

- Onderdeel **Notities** na Documenten: de lijst (titel, laatst gewijzigd) en **Nieuwe notitie**.
- De editor: titelveld, knoppen voor kop, vet, cursief, opsomming, genummerde lijst en citaat,
  en **Bron invoegen** (document met extractie `gereed` en paginanummer). Ongedaan maken en
  opnieuw met het toetsenbord. Plakken houdt alleen de toegestane opmaak over.
- Een bronverwijzing toont "bestandsnaam p. 3" of "bestandsnaam passage 3" en opent de lezer
  op die positie (`?document=…&positie=…`); niet beschikbaar: "bron niet meer beschikbaar".
- **Opslaan**; "Niet opgeslagen" zolang er wijzigingen zijn, en de browser waarschuwt bij
  verlaten. Een `409` toont "Deze notitie is intussen gewijzigd" met **Nieuwe versie laden**;
  de eigen tekst blijft in de editor tot die keuze.
- **Verwijderen** vraagt eerst een bevestiging met de titel en de melding dat het definitief
  is; daarna verdwijnt de notitie uit de lijst. Opslaan van een notitie die intussen is
  verwijderd, toont "Deze notitie is verwijderd"; de eigen tekst blijft in de editor.

### 4. Documentatie

README (notities, toegestane opmaak, definitief verwijderen, gedrag bij een verwijderd
brondocument) en
ARCHITECTURE.md (module Equity Intelligence en haar grens).

## Budget

Herstelrondes: 2

## Meetbare acceptatie

1. `sh scripts/check.sh` eindigt met exit 0, inclusief importgrenzen en OpenAPI-drift;
   `docker compose run --build --rm test` eindigt met exit 0.
2. **Validatie** (zonder database): een vaste fixture die de geconfigureerde editor oplevert,
   met alle toegestane nodes, marks en een bronverwijzing, is geldig; elk ongeldig geval uit
   Resultaat §1 geeft een fout met reden. De extractor maakt van een alinea met "be" vet en
   "lasting" normaal het woord `belasting`, van een kop en een lijst met twee items drie
   regels, en neemt van een bronverwijzing geen document-ID of nodenaam op.
3. **Integratie** (PostgreSQL):
   - opslaan en teruglezen geeft dezelfde JSON-waarde, titel en revisie 1, en `search_text`
     volgens de extractor; een `409` laat ook `search_text` ongewijzigd;
   - wijzigen met de juiste revisie geeft revisie 2; met revisie 1 daarna `409` en geen wijziging;
     twee gelijktijdige wijzigingen op dezelfde revisie: precies één slaagt;
   - verwijderen met de juiste revisie geeft `204`; daarna staat de notitie niet in de lijst
     en geven `GET` en `PUT` `404`; verwijderen met een verouderde revisie geeft `409` en
     laat de notitie staan; verwijderen via een ander effect geeft `404`;
   - een notitie van effect A staat niet in de lijst van B en geeft via B `404`;
   - een nieuwe verwijzing naar een document van een ander effect of een niet-bestaande
     positie geeft `422`; na het verwijderen van het document blijft de notitie op te slaan en
     geeft `GET` `available: false`; bij een ingetrokken document `available: true` met
     `withdrawn_at`;
   - een NUL-teken in tekst of titel geeft `422`, geen `500`.
4. Zonder geldige toegang `401` op elke route; `POST`, `PUT` en `DELETE` met sessiecookie en
   verkeerde Origin `403`; `POST` en `PUT` zonder JSON `415`; telkens zonder wijziging. Nul requests naar een
   leverancier of het web.

## Beoordeelbare acceptatie

- Routes vertalen alleen; validatie en revisiecontrole zitten in de module, de controle van
  verwijzingen in de use-case via de contracten van Evidence en Equity Intelligence.
- Importgrenzen voor de nieuwe module als contracten in `backend/pyproject.toml`, zoals bij
  Evidence; Evidence kent Equity Intelligence niet.
- Eén ingekapselde editorcomponent; Tiptap-pakketten met exacte versies via pnpm; geen
  betaalde extensies; `immediatelyRender: false` tegen hydratatiefouten in Next.js.
- Geen `dangerouslySetInnerHTML`; transporttypen gegenereerd uit OpenAPI.

## Beschermde invarianten

- Documenten, passages, waarnemingen en snapshots wijzigen niet door notities.
- Een `409`, `404` of `422` laat de opgeslagen notitie ongewijzigd, ook bij verwijderen.
- De beschermde paden uit `.ai/loop.json` blijven ongewijzigd.

## Acceptatietest eigenaar

Browsercontrole in de acceptatieomgeving van de branch (`ACCEPTANCE_URL`). Geen sleutel en
geen betaalde request.

1. Maak het aandeel handmatig aan: Koninklijke Ahold Delhaize N.V., naam Ahold Delhaize,
   ISIN NL0011794037, aandelenklasse Gewoon, notering XAMS AD in EUR. Draai daarna in de
   worktree van de branch `sh scripts/verify-f2.8-live.sh`; dat voegt het gratis jaarverslag
   via de API aan dit aandeel toe. Verwacht: exit 0 en `VERIFICATIE GESLAAGD`. Herlaad het
   dossier. Verwacht: het jaarverslag staat in Documenten met extractie `gereed`.
2. Maak de notitie "These Ahold" met een kop, een vetgedrukt woord, een opsomming van twee
   punten en via **Bron invoegen** het jaarverslag pagina 3. **Opslaan**. Verwacht: opgeslagen.
3. Herlaad de pagina en open de notitie. Verwacht: dezelfde opmaak en de bron
   "financial-statements-and-sustainability-notes.pdf p. 3"; een klik opent de lezer op pagina 3.
4. Wijzig een zin, sla op, herlaad. Verwacht: de wijziging staat er.
5. Open de notitie in een tweede tabblad; sla in het eerste een wijziging op, daarna in het
   tweede. Verwacht in het tweede: "Deze notitie is intussen gewijzigd"; de eigen tekst staat
   nog in de editor.
6. Typ, maak ongedaan met Ctrl+Z en opnieuw met Ctrl+Y. Plak een stuk opgemaakte tekst van een
   webpagina. Verwacht: alleen kop, vet, cursief, lijsten en citaat blijven.
7. Open het fictieve aandeel uit de seed. Verwacht: Notities is leeg.
8. Verwijder het jaarverslag bij Ahold en open de notitie. Verwacht: "bron niet meer
   beschikbaar"; opslaan lukt nog.
9. Open de notitie in een tweede tabblad. Kies in het eerste **Verwijderen** en bevestig.
   Verwacht: de notitie staat niet meer in de lijst. Wijzig in het tweede tabblad een zin en
   sla op. Verwacht: "Deze notitie is verwijderd"; de eigen tekst staat nog in de editor.

Akkoord als elke stap de verwachte uitkomst heeft.

## Buiten deze opdracht

- Zoeken in notities (F2.3): zoekvector, zoekroute, zoekveld en herbouw.
- Versiegeschiedenis, een prullenbak, delen of exporteren van notities.
- Andere verwijzingen (naar analyses, snapshots of het web) en tabellen of afbeeldingen.
- Een CLI voor notities.
