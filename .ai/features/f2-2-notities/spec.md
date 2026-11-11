# F2.2 notities — Rijke notities met bronverwijzing in het dossier

**Status:** opgesteld op 11 november 2026; ter beoordeling door Erwin, met de keuzes
hieronder. Staat los van [F2.8 zoeken](../.archive/f2-8-zoeken/spec.md); F2.3 (zoeken in notities)
bouwt hierop voort. De [todo](../../../project/aimm_todo.md) beheert de bouwvolgorde.
Erwin heeft op 11 november 2026 gekozen: eerst F2.8 zoeken. Deze spec start pas na
die merge, vanaf de bijgewerkte `main`, met de dan volgende migratie.
**Plan:** [plan van aanpak §5, F2.2](../../../project/aimm_plan_van_aanpak.md#5-fase-2--aandelendossier-en-eerste-data-import):
een Tiptap-document met opmaak en ondersteunde verwijzing opslaan, heropenen en wijzigen.
**Bronnen:** [techstack, teksteditor](../../../project/aimm_techstack.md#teksteditor--tiptap-vastgesteld)
en [documentopslag](../../../project/aimm_techstack.md#documentopslag-en-zoeken--vastgesteld);
[MVP, modules](../../../project/aimm_mvp.md#3-modules-en-eigenaarschap);
[codestandaard](../../../.claude/rules/coding-standards.md); [testing](../../../.claude/rules/testing.md).
**Cyclus:** [lus van PromptManager](../../../.claude/rules/workflow.md#lus-van-promptmanager).

## Keuzes ter beoordeling

1. **Module Equity Intelligence.** Notities zijn eigen onderzoek, geen brongegeven; het MVP
   plaatst Research en these bij Equity Intelligence. Nieuw: `backend/src/aimm/equity_intelligence/`
   volgens het [Securities-patroon](../../../.claude/rules/coding-standards.md#referentiepatroon-securities),
   met schema `equity_intelligence`.
2. **Eén soort verwijzing:** een bronverwijzing naar een pagina of passage van een document
   van hetzelfde effect (document-ID en positie, getypeerd). Geen links naar het web.
3. **Een verwijzing houdt een document niet vast.** Verwijderen van een document blijft zoals
   het is; de notitie houdt de verwijzing en toont "bron niet meer beschikbaar". Zo is geen
   transactie over twee modules nodig. Alternatief: intrekken zoals bij een waarneming.
4. **Alleen de actuele inhoud** met een revisienummer tegen ongemerkt overschrijven; geen
   versiegeschiedenis en geen verwijderen van notities in deze stap.

## Resultaat

### 1. Opslag en contract

- De bij start volgende migratie, met de actuele Alembic-head als voorganger, maakt
  `equity_intelligence.notes`: `id`, `security_id`,
  `title`, `content` (`jsonb`), `schema_version` (1), `revision`, `created_at`, `updated_at`.
  Geen verwijzende sleutel naar een tabel van een andere module. `aimm_app` mag lezen,
  toevoegen en wijzigen.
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

### 2. HTTP

Onder `/api/v1/securities/{security_id}/notes`, met dezelfde toegang als de documentroutes.

- `GET`: de notities van dit effect, laatst gewijzigd eerst: ID, titel, revisie, `updated_at`.
- `POST` met titel en inhoud: `201` met de notitie, revisie 1.
- `GET /{note_id}`: de notitie met inhoud, en per bronverwijzing bestandsnaam, mediatype,
  `withdrawn_at` en `available` (false als het document of de positie niet meer bestaat).
- `PUT /{note_id}` met titel, inhoud en de verwachte `revision`: `200` met revisie + 1. Een
  andere opgeslagen revisie geeft `409` met de actuele revisie; er is niets gewijzigd.
  Ongewijzigde titel en inhoud geven `200` zonder nieuwe revisie.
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

### 4. Documentatie

README (notities, toegestane opmaak, gedrag bij een verwijderd brondocument) en
ARCHITECTURE.md (module Equity Intelligence en haar grens).

## Budget

Herstelrondes: 2

## Meetbare acceptatie

1. `sh scripts/check.sh` eindigt met exit 0, inclusief importgrenzen en OpenAPI-drift;
   `docker compose run --build --rm test` eindigt met exit 0.
2. **Validatie** (zonder database): een vaste fixture die de geconfigureerde editor oplevert,
   met alle toegestane nodes, marks en een bronverwijzing, is geldig; elk ongeldig geval uit
   Resultaat §1 geeft een fout met reden.
3. **Integratie** (PostgreSQL):
   - opslaan en teruglezen geeft dezelfde JSON-waarde, titel en revisie 1;
   - wijzigen met de juiste revisie geeft revisie 2; met revisie 1 daarna `409` en geen wijziging;
     twee gelijktijdige wijzigingen op dezelfde revisie: precies één slaagt;
   - een notitie van effect A staat niet in de lijst van B en geeft via B `404`;
   - een nieuwe verwijzing naar een document van een ander effect of een niet-bestaande
     positie geeft `422`; na het verwijderen van het document blijft de notitie op te slaan en
     geeft `GET` `available: false`; bij een ingetrokken document `available: true` met
     `withdrawn_at`;
   - een NUL-teken in tekst of titel geeft `422`, geen `500`.
4. Zonder geldige toegang `401` op elke route; `POST`/`PUT` met sessiecookie en verkeerde
   Origin `403`, zonder JSON `415`, telkens zonder wijziging. Nul requests naar een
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
- Een `409` of `422` laat de opgeslagen notitie ongewijzigd.
- De beschermde paden uit `.ai/loop.json` blijven ongewijzigd.

## Acceptatietest eigenaar

Browsercontrole in de acceptatieomgeving van de branch (`ACCEPTANCE_URL`). Geen sleutel en
geen betaalde request.

1. Maak het aandeel handmatig aan: Koninklijke Ahold Delhaize N.V., naam Ahold Delhaize,
   ISIN NL0011794037, aandelenklasse Gewoon, notering XAMS AD in EUR. Voeg in Documenten het
   jaarverslag toe vanaf
   `https://media.aholddelhaize.com/media/xiknotj4/financial-statements-and-sustainability-notes.pdf`,
   brontype jaarverslag. Verwacht: extractie `gereed`.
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

Akkoord als elke stap de verwachte uitkomst heeft.

## Buiten deze opdracht

- Zoeken in notities (F2.3), met zoektekst en zoekvector.
- Versiegeschiedenis, verwijderen, delen of exporteren van notities.
- Andere verwijzingen (naar analyses, snapshots of het web) en tabellen of afbeeldingen.
- Een CLI voor notities.
