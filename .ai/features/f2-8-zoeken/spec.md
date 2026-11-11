# F2.8 zoeken — Zoeken in de uitgelezen tekst van documenten

**Status:** opgesteld op 11 november 2026; ter beoordeling door Erwin. Staat los van
[snapshots in het dossier](../.archive/f2-9-dossier-snapshot/spec.md) en kan daarnaast worden gebouwd.
De [todo](../../../project/aimm_todo.md) beheert de bouwvolgorde. Erwin heeft op 11 november
2026 gekozen: eerst F2.8 zoeken; F2.2 start na die merge, vanaf de bijgewerkte `main`
met de dan volgende migratie.
**Plan:** [plan van aanpak §5, F2.8](../../../project/aimm_plan_van_aanpak.md#5-fase-2--aandelendossier-en-eerste-data-import):
"zoek een bekende passage"; de tekst is terug te vinden onder de juiste bronrevisie en
fysieke PDF-pagina of passage. Stap 3 uit [tekstextractie](../.archive/f2-8-tekstextractie/spec.md).
**Bronnen:** [techstack, documentopslag en zoeken](../../../project/aimm_techstack.md#documentopslag-en-zoeken--vastgesteld);
[codestandaard](../../../.claude/rules/coding-standards.md); [testing](../../../.claude/rules/testing.md).
**Cyclus:** [lus van PromptManager](../../../.claude/rules/workflow.md#lus-van-promptmanager).

## Resultaat

De eigenaar zoekt in het dossier van een aandeel in de tekst van al zijn documenten en opent
een treffer in de lezer op de juiste pagina of passage.

1. **Zoekrepresentatie.** De volgende migratie (nu 0016) geeft `evidence.document_passages` een gegenereerde
   kolom `search_vector` (`tsvector`, `STORED`) met een GIN-index: de Engelse en de
   Nederlandse configuratie samen, over precies de eerste 100.000 tekens van de passage
   (of de hele passage als die korter is; tekens, geen bytes). De grens staat in de migratie
   en de README. Tekst na de grens blijft leesbaar, maar is niet doorzoekbaar. Een nieuwe
   extractie werkt de kolom in dezelfde transactie bij; er is geen aparte herbouw.
2. **HTTP.** `GET /api/v1/securities/{security_id}/passages?q=…`, met dezelfde toegang als de
   documentroutes. De zoekterm volgt `websearch_to_tsquery` (woorden, `"woordgroep"`, `-woord`),
   met beide configuraties. Alleen passages van documenten van dit effect met extractie
   `gereed` tellen; een ingetrokken document telt mee. Antwoord: hoogstens 50 treffers, best
   passend eerst, dan nieuwste document, dan laagste positie, plus `truncated`. Per treffer:
   document-ID, bestandsnaam, mediatype, `sha256`, `added_at`, `withdrawn_at`, positie en een
   fragment rond de treffer als lijst van tekstdelen met per deel of het een treffer is.
   Een lege of na trimmen lege, te lange (meer dan 200 tekens) of NUL bevattende zoekterm
   geeft `422`. Een term die in beide taalconfiguraties een lege query oplevert (zoals `is`,
   `"` of `-` afzonderlijk) geeft nul treffers. Een onbekend effect geeft `404`.
3. **Dossier.** In het onderdeel Documenten staat boven de lijst een zoekveld met de knop
   **Zoeken**. De resultaten tonen bestandsnaam, toevoegdatum en -tijd (`added_at`), de eerste
   12 tekens van `sha256`, "p. 3" bij een PDF of "passage 3" bij tekst en HTML,
   "ingetrokken" waar dat geldt, en het fragment met de treffers gemarkeerd. Een klik opent
   de lezer op die positie, zoals de vindplaats in Bevestiging (`?document=…&positie=…`).
   Geen treffers: "Geen treffers in uitgelezen documenten". Bij `truncated`: "Meer dan
   50 treffers; verfijn de zoekterm." Een `422` staat als melding bij het veld.
4. **Documentatie.** README (zoeken in documenten, de tekengrens en de PostgreSQL-beperking
   voor woordgroepen: posities boven 16.383 vallen samen; samenvoegen van taalvectoren
   verschuift de tweede taal, zodat woordgroepen ook binnen de tekengrens kunnen missen)
   en ARCHITECTURE.md (de zoekroute bij Evidence).

## Budget

Herstelrondes: 2

## Meetbare acceptatie

1. `sh scripts/check.sh` eindigt met exit 0, inclusief de OpenAPI-driftcontrole;
   `docker compose run --build --rm test` eindigt met exit 0.
2. **Integratie** (PostgreSQL, tekstbestanden als fixture, geen netwerk):
   - "tax" vindt een passage met "Income taxes"; "belastingen" vindt een passage met
     "belasting"; `"income before income taxes"` vindt alleen de passage met die woordgroep;
     elk fragment van deze voorbeeldtreffers bevat minstens één als treffer gemarkeerd deel;
   - twee documenten van hetzelfde effect met dezelfde bestandsnaam en zoekzin, maar
     verschillende verdere inhoud, geven twee treffers met eigen `document_id`, `sha256`
     en hun `added_at`; de inhoud verschilt zodat bestaande ontdubbeling ze niet samenvoegt;
   - een treffer bij effect A is niet te vinden via effect B; een document met extractie
     `bezig` of `mislukt` geeft geen treffer; een ingetrokken document wel, met `withdrawn_at`;
   - na een nieuwe extractie met andere tekst vindt de oude term niets meer en de nieuwe wel;
   - een ASCII-passage van 2 MiB zonder lege regels, met minstens 100.000 verschillende
     woorden van hoogstens 16 letters, gescheiden door spaties, laat de extractie `gereed`
     eindigen en is volledig te lezen; het unieke losse woord `grensvoor` eindigt op teken
     100.000, gevolgd door één spatie en het unieke losse woord `grensna` vanaf teken
     100.002: zoeken op `grensvoor` geeft een treffer, op `grensna` nul treffers;
   - een passage met letterlijk `<b>x</b>` geeft die tekens terug als tekst, niet als markering;
   - meer dan 50 treffers geeft er 50 met `truncated` waar;
   - `q` leeg, met alleen spaties, van 201 tekens of met NUL geeft `422`;
     `is` (stopwoord in beide talen), `"` en `-` afzonderlijk geven `200` met nul treffers.
3. Zonder geldige toegang geeft de route `401`; een onbekend effect met geldige toegang
   geeft `404`; met netwerk geblokkeerd doet de zoekroute nul requests.

## Beoordeelbare acceptatie

- De route vertaalt alleen; query en fragment komen uit de opslagadapter van Evidence via een
  publiek contract, zonder ORM-objecten.
- Het fragment wordt alleen voor de getoonde treffers gemaakt.
- De browser toont tekst als tekst; geen `dangerouslySetInnerHTML`. Transporttypen zijn
  gegenereerd uit OpenAPI.
- Geen nieuwe abstractie voor zoeken in het algemeen; F2.3 krijgt later zijn eigen route.

## Beschermde invarianten

- Documenten, passages en extracties wijzigen niet door zoeken; de migratie verandert geen
  bestaande tekst.
- De zoekroute en het zoekscherm doen geen request naar een leverancier of het web.
- De beschermde paden uit `.ai/loop.json` blijven ongewijzigd.

## Acceptatietest eigenaar

Browsercontrole in de acceptatieomgeving van de branch (`ACCEPTANCE_URL`). Geen sleutel en
geen betaalde request; het jaarverslag is gratis.

1. Maak het aandeel handmatig aan: Koninklijke Ahold Delhaize N.V., naam Ahold Delhaize,
   ISIN NL0011794037, aandelenklasse Gewoon, notering XAMS AD in EUR.
2. Draai in de worktree van de branch, tegen dezelfde acceptatieomgeving,
   `sh scripts/verify-f2.8-live.sh`. Het script voegt via de API van die omgeving het
   jaarverslag toe vanaf
   `https://media.aholddelhaize.com/media/xiknotj4/financial-statements-and-sustainability-notes.pdf`,
   brontype jaarverslag, bij het aandeel uit stap 1. Verwacht: exit 0 en
   `VERIFICATIE GESLAAGD` (extractie `gereed` met 111 pagina's, de bekende SHA-256 en een
   treffer op pagina 3). Herlaad daarna het dossier in de browser. Verwacht: het jaarverslag
   staat in Documenten met extractie `gereed`.
3. Zoek `"income before income taxes"`. Verwacht: treffers, waaronder "p. 3", met de
   woordgroep gemarkeerd in het fragment.
4. Klik op de treffer "p. 3". Verwacht: de lezer opent op pagina 3 met de geconsolideerde
   resultatenrekening ("Consolidated income statement").
5. Zoek `zzqxvw`. Verwacht: "Geen treffers in uitgelezen documenten".
6. Zoek de letter `a` precies 201 keer achter elkaar. Verwacht: een melding bij het veld;
   er verschijnen geen resultaten.

Akkoord als elke stap de verwachte uitkomst heeft.

## Buiten deze opdracht

- Zoeken in notities (F2.3) en zoeken over alle aandelen.
- Markering van de treffer in de lezer, filters op brontype of datum, semantisch zoeken.
- Een CLI-commando voor zoeken.
- Spreker per transcriptpassage.
