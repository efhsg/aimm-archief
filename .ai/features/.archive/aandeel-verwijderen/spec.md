# Aandeel verwijderen

**Doel:** Erwin kan een aandeel met zijn hele dossier in de browser verwijderen, zodat hij een
dossier opnieuw kan opbouwen. **Aanleiding:** Erwin wil Ahold op `aimm-dev` helemaal opnieuw
inrichten (todo "Ahold tot een snapshot"). Dat kan nu niet: er is geen verwijderfunctie, en het
ISIN is uniek, dus een tweede Ahold kan er niet naast. De functionele evaluatie van fase 2 noemde
"verwijderen van een effect" al als tekort.
**Sluit:** geen acceptatie-ID.
**Status:** opgesteld op 15 november 2026; na de specreview (`artifacts/spec-review/aandeel-verwijderen/review_1/`,
AV-01 tot en met AV-07) herzien en dezelfde dag door Erwin goedgekeurd, met de aanbevelingen
bij de keuzes.
**UI:** het bevestigingsblok volgt het bestaande patroon van "Notitie verwijderen"
(`frontend/src/components/security-notes.tsx`, knoppen uit `ui.tsx`). UI-regels:
[ui.md](../../../../.claude/rules/ui.md).
**Cyclus:** [lus van PromptManager](../../../../.claude/rules/workflow.md#lus-van-promptmanager).

## Keuzes (goedgekeurd)

1. **Eén transactie over de drie modules.** Securities, Evidence en Equity Intelligence
   verwijderen elk hun eigen rijen, binnen één sessie en één transactie die
   `application/bootstrap.py` levert. Dit is de eerste use-case die een transactie over modules
   nodig heeft ([codestandaard](../../../../.claude/rules/coding-standards.md#referentiepatroon-securities)).
   Alternatief: per module een eigen transactie; dan kan een half verwijderd aandeel blijven
   staan. Aanbeveling: één transactie.
2. **Het aandeel neemt zijn onderneming mee.** De app maakt per aandeel één onderneming
   (`create_security`). Heeft de onderneming toch een ander aandeel, dan weigert de server en
   verwijdert niets. Aanbeveling: meenemen, met de weigering.
3. **Bevestigen door de naam te typen; geen automatische back-up.** Het blok verwijst naar
   Beheer. Aanbeveling: naam typen.
4. **Een heel dossier is de enige uitzondering op blijvend bronbehoud (AV-01, AV-03).** Het MVP
   bewaart leveringen, waarnemingen, keuzes en snapshots blijvend, en sinds F2.9 faalt `DELETE`
   op keuzes en snapshots als `aimm_app`. Die bescherming blijft: `aimm_app` krijgt geen
   `DELETE`-recht op die tabellen. Een nieuwe migratie levert voor Evidence en voor Securities
   elk één databasefunctie
   (`SECURITY DEFINER`, vaste `search_path`) die alleen alle rijen van één dossier wist; `aimm_app`
   krijgt daarop alleen `EXECUTE`. Een losse snapshot, keuze of waarneming blijft dus
   onverwijderbaar. Alternatieven: (b) `DELETE` op alle tabellen toestaan, eenvoudiger maar de
   bescherming uit F2.9 vervalt; (c) alleen dossiers zonder waarnemingen, keuzes en snapshots
   verwijderen, genoeg voor Ahold nu, maar niet voor een volgend proefdossier. Aanbeveling: (a)
   databasefuncties.
5. **Een schrijfactie die al liep, mag een wees-rij achterlaten (AV-02).** Het verwijderen houdt
   het importslot, dus een import en een verwijdering lopen niet tegelijk. Een upload, notitie
   of import die het aandeel al had gelezen en pas ná het verwijderen commit, kan rijen achterlaten
   onder de ID's van het verwijderde aandeel. Die rijen zijn nergens zichtbaar en raken geen ander
   dossier, net als een wees-bestand bij `delete_document`. AIMM heeft één gebruiker; het venster
   is milliseconden. Alternatief: elke schrijver controleert het aandeel opnieuw binnen zijn eigen
   transactie; dat raakt alle schrijfpaden van drie modules. Aanbeveling: wees-rijen accepteren.

## Resultaat

### 1. API en use-case

- Nieuwe route `DELETE /api/v1/securities/{security_id}`, achter de bestaande toegangsgrens
  ([implementatieplan §6](../../../../project/aimm_implementation_plan.md#6-single-user-toegang-fase-1b)).
  Antwoord `204` na verwijderen; `404` bij een onbekend aandeel; `409` met reden als er een import
  loopt ("Er loopt al een import") of als de onderneming nog een ander aandeel heeft. Elke
  afwijzing, ook `401` en `403`, wijzigt niets.
- Een use-case verwijdert, onder het importslot en in één transactie (keuze 1), het hele dossier:
  - Evidence, via zijn databasefunctie (keuze 4): alle rijen van de noteringen van het aandeel
    (imports, leveringen, koersen, handelingen, financiële waarnemingen, ook van ESEF), van het
    aandeel (documenten met extractie, passages, herkomst en intrekkingen) en van de onderneming
    (boekjaren, handmatige waarnemingen en hun intrekkingen, keuzes en hun intrekkingen,
    snapshots);
  - Equity Intelligence: de notities van het aandeel;
  - Securities, via zijn databasefunctie: identifiers, noteringen, het aandeel en de onderneming.
- Elke module wist alleen zijn eigen tabellen via zijn publieke API.
- Na de commit ruimt de use-case de documentbestanden op die geen ander document meer gebruikt,
  onder het bestandsslot, zoals `delete_document`. Mislukt dat, dan blijft een wees-bestand achter
  en blijft het `DELETE` geslaagd.
- De frontendtypen komen uit OpenAPI.

### 2. Scherm

- Onderaan Gegevens een kaart "Aandeel verwijderen" met een knop in de gevaarstijl van "Notitie
  verwijderen".
- De knop opent het bevestigingsblok: "*naam* wordt definitief verwijderd, met alle documenten,
  notities, bedrijfsdata, boekjaren, waarnemingen, keuzes en snapshots. Dit kan niet ongedaan
  worden gemaakt." Daaronder één regel over de back-up (AV-04):
  - met een back-up: "Laatste back-up: *datum en tijd*. Een herstel zet de database terug;
    documentbestanden vragen een handmatige stap." met "Naar Beheer";
  - zonder back-up: "Er is nog geen back-up." met "Naar Beheer";
  - als de lijst niet laadt: "Back-ups zijn niet geladen." met "Naar Beheer".
- Daarna het veld "Typ de naam om te bevestigen", "Definitief verwijderen" (pas actief bij de
  exacte naam) en "Annuleren".
- Na het verwijderen opent de aandelenlijst met de statusregel "*naam* is verwijderd."
- Een `409` toont de reden in het blok; er verdwijnt niets.

## Meetbare acceptatie

De integratietests (marker `integration`) draaien de verwijderketen als `aimm_app`, zoals
`backend/tests/test_document_delete_integration.py`.

1. Een fixture met twee aandelen. Het eerste heeft: een import met koersen en dividenden, een
   ESEF-import met financiële waarnemingen, een boekjaar, een document met herkomst dat het deelt
   met het tweede aandeel, een tweede document met unieke inhoud, een handmatige waarneming op het
   gedeelde document plus een ingetrokken waarneming, een keuze plus een ingetrokken keuze, een
   notitie en een snapshot. Na `DELETE` van het eerste, zonder gelijktijdige schrijfactie
   (keuze 5):
   - geeft `GET /api/v1/securities/{security_id}` `404`;
   - staat van het aandeel, zijn noteringen en zijn onderneming geen rij meer in `securities`,
     `evidence` of `equity_intelligence`;
   - is het tweede aandeel met al zijn rijen ongewijzigd;
   - staat het gedeelde bestand er nog en is het unieke bestand weg.
2. Een opgewekte fout bij het opruimen van een bestand na de commit laat alleen een wees-bestand
   achter; het `DELETE` blijft geslaagd.
3. Een fout bij het wissen van de Securities-rijen verwijdert niets, ook niet in Evidence,
   Equity Intelligence of de bestandsopslag.
4. Een lopende import, of een tweede aandeel bij de onderneming, geeft `409` met reden en
   verwijdert niets.
5. Als `aimm_app` faalt `DELETE` op `evidence.choices`, `evidence.snapshots` en
   `evidence.manual_observations` nog steeds (keuze 4).
6. Hetzelfde ISIN kan daarna opnieuw worden aangemaakt.
7. "Definitief verwijderen" is pas actief bij de exact getypte naam.
8. Op 375 px is `scrollWidth` gelijk aan `innerWidth` op Gegevens, ook met het open blok.
9. `sh scripts/check.sh` is groen, en de verify-scripts uit `verify-select.sh` zijn geslaagd.

## Beoordeelbare acceptatie

- Het bevestigingsblok maakt zonder uitleg duidelijk wat verdwijnt, dat het onomkeerbaar is en
  wat een back-up wel en niet terugzet.

## Beschermde invarianten

- Een verwijdering raakt alleen het gekozen aandeel en zijn onderneming; elk ander aandeel en
  elke back-up blijft ongewijzigd.
- Een snapshot, keuze of waarneming verandert nooit en is los niet te verwijderen; ze verdwijnt
  alleen als deel van een heel dossier (keuze 4).
- Elke module wist alleen zijn eigen tabellen; de importgrenzen blijven gelijk.
- De bestaande toegangsgrens geldt ongewijzigd; een afgewezen verzoek wijzigt niets.
- Geen leveranciersaanroep in het verwijderpad.
- Geen nieuwe dependency; de enige migratie is die uit keuze 4.

## Acceptatietest eigenaar

Draai in de acceptatieomgeving (`ACCEPTANCE_URL`) van de branch, met de seed (het fictieve
"AIMM Demo-aandeel").

1. Noteer bij "AIMM Demo-aandeel" het aantal documenten en notities. Maak via "Nieuw aandeel"
   handmatig een tweede aandeel aan: naam "Proef Verwijderen", ISIN `NL0000000016`, beurs `XAMS`,
   ticker `PRVW`, valuta `EUR`. Voeg bij Documenten een tekstbestand `proef.txt` toe met de inhoud
   "Proef verwijderen" en maak bij Notities een notitie met titel "Proef". Verwacht: het dossier
   toont het document en de notitie.
2. Open bij "Proef Verwijderen" het tabblad Gegevens en klik "Aandeel verwijderen". Verwacht: het
   blok toont de back-upregel. Typ "Proef". Verwacht: "Definitief verwijderen" blijft uit. Typ
   "Proef Verwijderen". Verwacht: de knop wordt actief. Klik hem. Verwacht: de aandelenlijst met
   "Proef Verwijderen is verwijderd." en zonder dat aandeel.
3. Verwacht: "AIMM Demo-aandeel" heeft hetzelfde aantal documenten en notities als in stap 1.
4. Maak "Proef Verwijderen" opnieuw aan met hetzelfde ISIN. Verwacht: het lukt, en Documenten en
   Notities zijn leeg.
5. Maak screenshots van Gegevens met het open blok op 1280 en 375 px, licht en donker, en meet op
   375 px `scrollWidth` tegen `innerWidth`. Verwacht: geen overloop.

## Budget

Herstelrondes: 3

## Buiten deze opdracht

- Een aandeel archiveren of herstellen na verwijderen; een back-up dekt dat.
- Een notering, identifier, snapshot, keuze of waarneming afzonderlijk verwijderen.
- Wees-rijen van een late schrijfactie opruimen (keuze 5).
- Verwijderen via de CLI.
