# F2.4 verwijderen — Plan

Uitwerking van [spec.md](spec.md); de spec blijft leidend. Gelezen op `main` @ `3a18ed4`,
7 november 2026.

## Uitgangspunt

- `evidence.documents` is uniek per (aandeel, SHA-256); het bestand staat in de documentmap op
  zijn inhoudshash (`<sha[:2]>/<sha>`). Hetzelfde bestand bij twee aandelen is dus twee rijen
  en één fysiek bestand.
- `use_cases.add_document` schrijft het bestand buiten een transactie en legt daarna in een
  korte transactie de metadata vast. Tussen die twee stappen staat het bestand er al, maar
  het document nog niet.
- Passages verwijzen naar de extractie, de extractie naar het document; geen `ON DELETE
  CASCADE` (0008). `aimm_app` mag passages en extracties al verwijderen (0008), maar
  `evidence.documents` alleen lezen, toevoegen en het brontype wijzigen (0006, 0007).

## Volgorde van verwijderen

1. **Eén transactie** (`Evidence.delete_document`, adapter `delete_document`):
   - het document van dit aandeel `FOR UPDATE` (anders niet-gevonden, niets gewijzigd);
   - de extractierij `FOR UPDATE`: een lopende `record_extraction` houdt die rij al vast en
     schrijft dus eerst af, zodat de volgende `DELETE` ook diens nieuwe passages ziet;
   - `DELETE` passages, extractie, document, in die volgorde, expliciet.
2. **Commit** bij het verlaten van de context. Vanaf hier is het document weg; niets hierna
   draait dat terug.
3. **Na de commit, onder het alleenrecht op het bestand** (`Runtime.document_file_lock(sha256)`):
   een korte leestransactie `file_in_use(sha256, storage_ref)`; alleen als geen enkel document
   (bij welk aandeel ook) die inhoud of dat bestand nog gebruikt, `DocumentStorage.remove`.
4. Elke fout in stap 3 (lock, database, bestandssysteem) wordt gelogd
   (`Documentbestand niet opgeruimd na verwijderen`) en niet doorgegeven: het antwoord blijft
   204, er blijft hooguit een wees-bestand achter.

Een extractie die na het verwijderen eindigt, vindt in `record_extraction` geen extractierij
meer (`SELECT … FOR UPDATE` geeft niets) en legt dus niets vast; `run_extraction` geeft `None`.

## Waarom een gelijktijdige toevoeging nooit een document zonder bestand oplevert

Het gevaar: een toevoeging van hetzelfde bestand bij een ander aandeel heeft het bestand al
weggeschreven (of zag dat het er al stond), maar haar document nog niet gecommit. Controleert
het verwijderen op dat moment "gebruikt nog iemand dit bestand?", dan ziet het niets en
verwijdert het bestand; daarna commit de toevoeging een document zonder bestand.

Een databaselock binnen één transactie lost dat niet op, want het wegschrijven valt bewust
buiten elke transactie. Daarom een **advisory lock per bestand** op een eigen verbinding zonder
transactie, zoals de bestaande `import_lock`:

- `add_document` houdt het alleenrecht van opzoeken, via wegschrijven, tot en met de commit
  van het document.
- `delete_document` houdt het alleenrecht tijdens de controle en het verwijderen van het
  bestand (stap 3).

De twee kritieke stukken lopen dus nooit door elkaar:

- **Toevoeging eerst:** haar document is gecommit vóór de controle; de controle ziet het en
  laat het bestand staan.
- **Verwijderen eerst:** het bestand is weg vóór de toevoeging begint; `store` ziet geen
  bestand en schrijft het opnieuw weg vóór het document wordt vastgelegd.

Het verwijderen van de documentrij hoeft niet onder de lock: zodra de controle draait, is die
rij gecommit en telt ze niet meer mee. De sleutel is `pg_advisory_lock(0x41494D44,
<eerste 32 bits van de SHA-256>)`; de vorm met twee sleutels botst nooit met de importlock
(één 64-bitsleutel). Een andere inhoud met dezelfde eerste 32 bits wacht onnodig mee; dat is
alleen trager. Een afgebroken proces geeft de lock vrij doordat zijn verbinding sluit. De
volgorde staat als docstring bij `use_cases.delete_document` en `Runtime.document_file_lock`.

Verworpen: alleen de volgorde omdraaien (bestand eerst controleren, dan commit) laat het
bestand binnen of vóór de commit verdwijnen, wat de spec verbiedt; een lockvrije variant met
een tweede controle na de toevoeging lost het gat tussen controle en verwijderen niet op.

## Rechten (migratie 0009)

Zonder `DELETE` op `evidence.documents` faalt verwijderen in productie (`aimm_app`); de tests
draaien als eigenaar en zouden dat niet zien. Migratie `0009` doet alleen
`GRANT DELETE ON evidence.documents TO aimm_app`: geen tabel, kolom of constraint wijzigt en er
komt geen `ON DELETE CASCADE`. De invariant "geen schemawijziging" lees ik als: geen wijziging
van de tabelstructuur. Een test controleert het recht via `has_table_privilege`. Dit staat als
aandachtspunt in het verslag.

## HTTP en toegang

- `DELETE /api/v1/securities/{security_id}/documents/{document_id}` → 204; `DocumentNotFoundError`
  → 404 `Document niet gevonden`.
- `_Access.require` eiste voor elke mutatie behalve POST een JSON-mediatype. DELETE heeft geen
  body; de Origin-controle blijft, het mediatype vervalt voor DELETE.

## Frontend

- `deleteDocument` in `api-client.ts` (methode `DELETE`, geen antwoordbody).
- `security-documents.tsx`: knop **Verwijderen** per document, vóór **Brontype wijzigen**
  (zodat Tab vanaf de laatste **Brontype wijzigen** naar de tabel blijft gaan). Een inline
  bevestiging zoals bij herstellen in het beheermenu, met de bestandsnaam en "Verwijderen kan
  niet ongedaan worden gemaakt."; **Definitief verwijderen** of **Annuleren**. Na succes sluiten
  leesweergave en brontypeformulier van dat document en ververst de lijst.
- De bestaande Playwright-keten met nagebootste API krijgt één stap: annuleren laat het document
  staan; bevestigen roept DELETE aan, sluit de open leesweergave en de lijst ververst.

## Tests (`backend/tests/test_document_delete_integration.py`)

Eén test per meetbaar criterium uit de spec, plus de twee volgordegaranties:

- document, extractie en passages weg, ongebruikt bestand weg; download, passage en extractie 404;
- gedeeld bestand blijft tot het laatste document weg is;
- onbekend, al verwijderd, ander aandeel en onbekend aandeel geven 404 en wijzigen niets;
- opnieuw toevoegen: `created` waar, nieuwe ID, nieuwe extractie;
- een extractie die na het verwijderen eindigt, laat niets achter;
- het bestand verdwijnt pas na de commit en buiten elke transactie;
- een mislukte bestandsverwijdering laat het document verwijderd (wees-bestand, logregel);
- gelijktijdige toevoeging bij een ander aandeel: deterministisch via een vastgehouden `store`
  en `pg_locks`; mutatieproef zonder lock moet rood zijn;
- `aimm_app` mag verwijderen, maar `sha256` en `storage_ref` niet wijzigen.

## Documentatie

- MVP: de nieuwe alinea na de alinea met "met een bronrevisie;".
- README: verwijderen, de regel voor gedeelde bestanden, herstel van een oudere back-up; de
  zin "Omdat documenten niet verdwijnen …" in Back-up en herstel klopt niet meer en wordt
  aangepast.
- ARCHITECTURE: de transactie- en lockvolgorde in één alinea.
