# F2.8 zoeken — Zoeken in de uitgelezen tekst van documenten

**Status:** opgesteld op 11 november 2026; ter beoordeling door Erwin. Staat los van
[snapshots in het dossier](../f2-9-dossier-snapshot/spec.md) en kan daarnaast worden gebouwd.
De [todo](../../../project/aimm_todo.md) beheert de bouwvolgorde.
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
   Nederlandse configuratie samen, over de eerste tekens van de passage tot een vaste grens
   van ten hoogste 100.000. De grens staat in de migratie en de README. Een nieuwe extractie
   werkt de kolom in dezelfde transactie bij; er is geen aparte herbouw.
2. **HTTP.** `GET /api/v1/securities/{security_id}/passages?q=…`, met dezelfde toegang als de
   documentroutes. De zoekterm volgt `websearch_to_tsquery` (woorden, `"woordgroep"`, `-woord`),
   met beide configuraties. Alleen passages van documenten van dit effect met extractie
   `gereed` tellen; een ingetrokken document telt mee. Antwoord: hoogstens 50 treffers, best
   passend eerst, dan nieuwste document, dan laagste positie, plus `truncated`. Per treffer:
   document-ID, bestandsnaam, brontype, mediatype, `sha256`, `withdrawn_at`, positie en een
   fragment rond de treffer als lijst van tekstdelen met per deel of het een treffer is.
   Een lege, te lange (meer dan 200 tekens) of NUL bevattende zoekterm geeft `422`; een term
   die na normalisatie leeg is (alleen stopwoorden) geeft nul treffers.
3. **Dossier.** In het onderdeel Documenten staat boven de lijst een zoekveld met de knop
   **Zoeken**. De resultaten tonen bestandsnaam, "p. 3" bij een PDF of "passage 3" bij tekst,
   "ingetrokken" waar dat geldt, en het fragment met de treffers gemarkeerd. Een klik opent
   de lezer op die positie, zoals de vindplaats in Bevestiging (`?document=…&positie=…`).
   Geen treffers: "Geen treffers". Bij `truncated`: "Meer dan 50 treffers; verfijn de
   zoekterm." Een `422` staat als melding bij het veld.
4. **Documentatie.** README (zoeken in documenten, de tekengrens) en ARCHITECTURE.md (de
   zoekroute bij Evidence).

## Budget

Herstelrondes: 2

## Meetbare acceptatie

1. `sh scripts/check.sh` eindigt met exit 0, inclusief de OpenAPI-driftcontrole;
   `docker compose run --build --rm test` eindigt met exit 0.
2. **Integratie** (PostgreSQL, tekstbestanden als fixture, geen netwerk):
   - "tax" vindt een passage met "Income taxes"; "belastingen" vindt een passage met
     "belasting"; `"income before income taxes"` vindt alleen de passage met die woordgroep;
   - een treffer bij effect A is niet te vinden via effect B; een document met extractie
     `bezig` of `mislukt` geeft geen treffer; een ingetrokken document wel, met `withdrawn_at`;
   - na een nieuwe extractie met andere tekst vindt de oude term niets meer en de nieuwe wel;
   - een passage van 2 MB zonder lege regels laat de extractie `gereed` eindigen en is te lezen;
   - een passage met letterlijk `<b>x</b>` geeft die tekens terug als tekst, niet als markering;
   - meer dan 50 treffers geeft er 50 met `truncated` waar;
   - `q` leeg, van 201 tekens of met NUL geeft `422`; alleen stopwoorden geeft nul treffers;
     `"` of `-` alleen geeft geen `500`.
3. Zonder geldige toegang geeft de route `401`; met netwerk geblokkeerd doet ze nul requests.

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
- Geen route of scherm doet een request naar een leverancier of het web.
- De beschermde paden uit `.ai/loop.json` blijven ongewijzigd.

## Acceptatietest eigenaar

Browsercontrole in de acceptatieomgeving van de branch (`ACCEPTANCE_URL`). Geen sleutel en
geen betaalde request; het jaarverslag is gratis.

1. Maak het aandeel handmatig aan: Koninklijke Ahold Delhaize N.V., naam Ahold Delhaize,
   ISIN NL0011794037, aandelenklasse Gewoon, notering XAMS AD in EUR.
2. Voeg in Documenten het jaarverslag toe vanaf
   `https://media.aholddelhaize.com/media/xiknotj4/financial-statements-and-sustainability-notes.pdf`,
   brontype jaarverslag. Verwacht: na enige tijd extractie `gereed`.
3. Zoek `"income before income taxes"`. Verwacht: treffers, waaronder "p. 3", met de
   woordgroep gemarkeerd in het fragment.
4. Klik op de treffer "p. 3". Verwacht: de lezer opent op pagina 3 met de geconsolideerde
   resultatenrekening ("Consolidated income statement").
5. Zoek `zzqxvw`. Verwacht: "Geen treffers".
6. Zoek een term van 201 tekens. Verwacht: een melding bij het veld; er verschijnen geen
   resultaten.

Akkoord als elke stap de verwachte uitkomst heeft.

## Buiten deze opdracht

- Zoeken in notities (F2.3) en zoeken over alle aandelen.
- Markering van de treffer in de lezer, filters op brontype of datum, semantisch zoeken.
- Een CLI-commando voor zoeken.
- Spreker per transcriptpassage.
