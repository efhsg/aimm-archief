# F2.2 notities — Rijke notities met bronverwijzing in het dossier

**Sluit:** F2.2. Opdracht 1 in de [todo](../../../project/aimm_todo.md).
**Status:** opgesteld op 11 november 2026; op 12 november aangescherpt na de strategische
intake en het ontwerpinterview met Erwin. De besluiten hieronder zijn genomen.
[F2.3 zoeken in notities](../f2-3-zoeken-notities/spec.md)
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
3. **Een notitieverwijzing houdt een document niet vast.** De notitie houdt na verwijderen
   van het document de verwijzing en toont "bron niet meer beschikbaar". Een verwijzing
   vanuit een waarneming of andere blijvende vastlegging blijft het document wel beschermen,
   volgens het [MVP](../../../project/aimm_mvp.md#documentinhoud-en-kwalitatief-onderzoek).
4. **Alleen de actuele inhoud, plus verwijderen.** Een revisienummer voorkomt ongemerkt
   overschrijven; een notitie is te verwijderen, definitief en zonder prullenbak. Geen
   versiegeschiedenis.
5. **De zoektekst ontstaat al bij opslaan.** Elke notitie krijgt vanaf het begin de afgeleide
   `search_text`, zodat F2.3 geen bestaande notities hoeft te vullen. Een bronverwijzing
   levert geen zoektekst: haar label komt van Evidence, en een herbouw kan een verwijderd
   document niet meer lezen. De uitzondering staat in de
   [techstack](../../../project/aimm_techstack.md#documentopslag-en-zoeken--vastgesteld).
   De bestandsnaam wordt niet bij opslaan als label in de node vastgelegd.
6. **Onderzoek per vraag.** De primaire werkwijze is een notitie per onderzoeksvraag,
   met vier bewerkbare startkoppen. Geen verplichte categorieën, aparte statusvelden
   of beheer van sjablonen. De concrete bediening staat onder Resultaat §3.
7. **Eenvoudige bediening.** Bronverwijzingen openen in een nieuw tabblad. Opslaan is
   handmatig, met een waarschuwing bij verlaten. Bij een revisieconflict blijft de eigen
   tekst staan totdat Erwin het laden van de actuele versie bevestigt; hij kan eerst tekst
   kopiëren. Geen automatische samenvoeging, herstelkopie of lokaal conceptherstel.
8. **Blijvend geheugen bij later analysegebruik.** Het
   [MVP](../../../project/aimm_mvp.md#onderzoeksnotities-en-analysegebruik) bepaalt het
   onveranderlijk bewaren van gebruikte tekst en bronnen bij een analyseversie.
   Dat is een voorwaarde voor die latere functie, geen bouwopdracht in F2.2.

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
- Bronverwijzingen volgen de actuele extractie op het opgeslagen document-ID en de
  positie, volgens de [techstack](../../../project/aimm_techstack.md#tekst-uit-bronbestanden).
  Herextractie kan de getoonde tekst veranderen; een verdwenen positie geeft
  `available: false`. De notitie legt geen extractierevisie vast.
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
  Iedere geslaagde opslag verhoogt de revisie, ook bij ongewijzigde titel en inhoud.
- `DELETE /{note_id}?revision=N`: `204`; de notitie is definitief weg. Een andere opgeslagen
  revisie geeft `409` met de actuele revisie; er is niets verwijderd. Daarna geeft elke route
  voor die notitie `404`.
- Ongeldige invoer `422` met de reden; onbekend effect, onbekende notitie of een notitie van
  een ander effect `404`.

### 3. Dossier

- Onderdeel **Notities** na Documenten: de lijst (titel, laatst gewijzigd) en **Nieuwe notitie**.
- De onderzoeksvraag dient als titel. Een nieuwe notitie begint met vier koppen op niveau 2,
  elk gevolgd door een lege alinea: **Voorlopig antwoord**, **Onderbouwing en bronnen**,
  **Tegenbewijs**, **Nog uitzoeken**. Het zijn gewone bewerkbare nodes, geen aparte velden.
  Erwin mag ze wijzigen of verwijderen; bij heropenen komen verwijderde koppen niet terug.
  De backend verplicht deze indeling niet. **Nieuwe notitie** slaat nog niets op.
- De editor: titelveld, knoppen voor kop, vet, cursief, opsomming, genummerde lijst en citaat,
  en **Bron invoegen** (document met extractie `gereed` en pagina- of passagenummer). Ongedaan maken en
  opnieuw met het toetsenbord. Plakken houdt alleen de toegestane opmaak over.
- Een bronverwijzing toont "bestandsnaam p. 3" of "bestandsnaam passage 3" en opent de lezer
  in een nieuw tabblad op die positie (`?document=…&positie=…`). De oorspronkelijke editor
  behoudt zijn onopgeslagen inhoud. Niet beschikbaar: "bron niet meer beschikbaar".
- Handmatig **Opslaan**; "Niet opgeslagen" zolang er wijzigingen zijn. Bij wisselen van
  notitie of dossier met onopgeslagen wijzigingen biedt AIMM **Blijven** en **Verwerpen**.
  **Blijven** behoudt de tekst en annuleert de navigatie; **Verwerpen** voert de navigatie uit.
  Erwin slaat vooraf op met de bestaande knop; de waarschuwing slaat niets op.
  Bij sluiten of herladen van het tabblad gebruikt AIMM de browserwaarschuwing.
  Een opslagfout laat de eigen tekst en de melding "Niet opgeslagen" staan.
  Een browsercrash kan wijzigingen sinds de laatste opslag verliezen; er is geen lokaal
  conceptherstel.
- Een `409` toont "Deze notitie is intussen gewijzigd" met **Nieuwe versie laden**.
  De eigen tekst blijft beschikbaar om te kopiëren. Vóór het laden waarschuwt AIMM dat
  onopgeslagen tekst verdwijnt en vraagt bevestiging; annuleren behoudt de editorinhoud.
- **Verwijderen** vraagt eerst een bevestiging met de titel en de melding dat het definitief
  is; daarna verdwijnt de notitie uit de lijst. Opslaan van een notitie die intussen is
  verwijderd, toont "Deze notitie is verwijderd"; de eigen tekst blijft in de editor.

### 4. Documentatie

README (onderzoeksvraag en startkoppen, toegestane opmaak, bron openen in een nieuw
tabblad, handmatig opslaan en verlies bij een browsercrash, revisieconflict,
definitief verwijderen, gedrag bij een verwijderd brondocument) en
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
   regels, en neemt van een bronverwijzing geen document-ID, nodenaam of label op.
3. **Integratie** (PostgreSQL):
   - opslaan en teruglezen geeft dezelfde JSON-waarde, titel en revisie 1, en `search_text`
     volgens de extractor; een `409` laat ook `search_text` ongewijzigd;
   - wijzigen met de juiste revisie geeft revisie 2; met revisie 1 daarna `409` en geen wijziging;
     twee gelijktijdige wijzigingen op dezelfde revisie: precies één slaagt;
     een geldige `PUT` met ongewijzigde titel en inhoud verhoogt de revisie ook met 1;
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
2. Kies bij Ahold **Nieuwe notitie**. Verwacht: de vier startkoppen uit Resultaat §3,
   elk met een lege alinea; de notitie is nog niet opgeslagen.
3. Maak de titel "Kan Ahold zijn marge behouden?". Vul onder **Voorlopig antwoord** de
   zin "Ik onderzoek of Ahold zijn marge kan behouden." in, met "marge" vetgedrukt.
   Voeg onder **Onderbouwing en bronnen** een opsomming toe met "Prijsdruk" en "Kosten",
   en via **Bron invoegen** het jaarverslag pagina 3. **Opslaan**. Verwacht: opgeslagen.
4. Herlaad en open de notitie. Verwacht: dezelfde tekst, startkoppen, opmaak en de bron
   "financial-statements-and-sustainability-notes.pdf p. 3".
5. Typ onder **Tegenbewijs** "Prijsdruk kan de marge verlagen." zonder op te slaan en klik
   op de bronverwijzing. Verwacht: de lezer opent op pagina 3 in een nieuw tabblad;
   het oorspronkelijke tabblad behoudt de nieuwe zin en toont "Niet opgeslagen".
6. Ga terug naar het oorspronkelijke tabblad. Sla de notitie op en verwijder daarna de kop
   **Nog uitzoeken**. Sla opnieuw op en herlaad.
   Verwacht: de nieuwe zin blijft bewaard en de verwijderde kop komt niet terug.
7. Typ "Navigatieproef" en kies **Nieuwe notitie**. Verwacht: alleen **Blijven** en
   **Verwerpen**. Kies **Blijven**. Verwacht: de eigen tekst staat nog in de editor.
8. Sla op met **Opslaan** en kies daarna **Nieuwe notitie**. Verwacht: de nieuwe editor
   opent zonder waarschuwing. Open de oorspronkelijke notitie; "Navigatieproef" staat erin.
9. Typ "Verwerpproef" en navigeer naar het fictieve aandeel uit de seed. Kies **Verwerpen**.
   Verwacht: navigatie gaat door; Notities is daar leeg. Open de Ahold-notitie opnieuw;
   "Verwerpproef" staat er niet in.
10. Typ "Herlaadproef" en herlaad het tabblad. Annuleer de browserwaarschuwing.
    Verwacht: de eigen tekst blijft staan. Sla daarna op.
11. Open de notitie in een tweede tabblad; sla in het eerste de toevoeging "Eerste tabblad"
    op. Typ in het tweede "Tweede tabblad" en kies **Opslaan**.
    Verwacht: "Deze notitie is intussen gewijzigd"; de editor behoudt "Tweede tabblad"
    als kopieerbare tekst en toont "Niet opgeslagen".
12. Kies in het tweede tabblad **Nieuwe versie laden** en annuleer de bevestiging.
    Verwacht: "Tweede tabblad" blijft staan. Kies opnieuw **Nieuwe versie laden** en bevestig.
    Verwacht: de opgeslagen versie bevat "Eerste tabblad" en niet "Tweede tabblad".
13. Typ, maak ongedaan met Ctrl+Z en opnieuw met Ctrl+Y. Plak een stuk opgemaakte tekst van een
    webpagina. Verwacht: alleen kop, vet, cursief, lijsten en citaat blijven. Sla daarna op.
14. Verwijder het jaarverslag bij Ahold en open de notitie. Verwacht: "bron niet meer
    beschikbaar"; opslaan lukt nog.
15. Open de notitie in een tweede tabblad. Kies in het eerste **Verwijderen** en bevestig.
    Verwacht: de notitie staat niet meer in de lijst. Wijzig in het tweede tabblad een zin en
    sla op. Verwacht: "Deze notitie is verwijderd"; de eigen tekst staat nog in de editor.

Akkoord als elke stap de verwachte uitkomst heeft.

## Buiten deze opdracht

- Zoeken in notities (F2.3): zoekvector, zoekroute, zoekveld en herbouw.
- Versiegeschiedenis, een prullenbak, delen of exporteren van notities.
- Automatisch opslaan, lokaal conceptherstel, automatisch samenvoegen en een knop om
  een conflict als nieuwe notitie op te slaan.
- Verplichte onderzoeksvelden, categorieën, statusbeheer en beheer van sjablonen.
- Vastleggen van gebruikte notitietekst en bronpassages bij een analyseversie; dit volgt
  bij later analysegebruik volgens het MVP.
- Andere verwijzingen (naar analyses, snapshots of het web) en tabellen of afbeeldingen.
- Een CLI voor notities.
