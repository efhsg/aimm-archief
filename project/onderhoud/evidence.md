# Moduleonderhoud — Evidence

## Ronde

Eerdere rondes, één regel per ronde of scan; details in Git (`git log -- project/onderhoud/evidence.md`):

- **Ronde 1** (volledig), 12 november 2026, Claude Code, Claude Opus 5.5, op `d90df5f`: vier
  bevindingen. Beoordeeld op 12 november; EVI-2026-01 opgelost in looprun 127 (merge `4849737`),
  EVI-2026-02 tot en met 04 uitgesteld met een trigger. Ronde afgerond.
- **Scan 1**, 12 november 2026, Claude Code, Claude Opus 5.5, op `c5d8610`: geen nieuwe bevinding
  en geen nieuw signaal binnen de onderzochte scope.

**Scan 2** (deze stand):

- **Datum en modus:** 12–13 november 2026, `modus = scan`, als stap 2 van de
  [afsluiting van fase 2](../opdrachten/fase-2-afsluiting.md), volgens de skill
  [module-review](../../.claude/skills/module-review.md) met `module = evidence`.
- **Beoordelaar:** Claude Code (desktop-app), provider Anthropic, model Claude Opus 5.5
  (`claude-opus-5-5`), zonder subagents.
- **Bronversie:** `main` op `733acf18670e621d08a2d5723c12c268968b78b0` (boom `a558236`), gelijk
  aan de opgegeven getoetste versie `733acf1`; gelezen uit de werkboom.
- **Werkboom bij start:** `git status --short` leeg. **Bij einde:** van deze scan alleen dit verslag gewijzigd
  binnen de scope; HEAD gelijk aan de start. Gelijktijdige scans van andere modules schrijven
  alleen hun eigen verslag.
- **Scope:** als ronde 1: `backend/src/aimm/evidence/`; migraties `0005`–`0018` voor zover ze
  schema `evidence` raken; de consumenten `application/bootstrap.py`, `use_cases.py`,
  `http.py` en `cli.py`; de Evidence-routes in `frontend/src/generated/openapi.json`;
  `[tool.importlinter]` in `backend/pyproject.toml`; de integratietests van Evidence, de
  unit-tests op naam en `scripts/verify-f2.6.sh`, `verify-backup.sh` en `verify-select.sh`.
  Nieuw in de scope: `backend/src/aimm/text_search.py`, sinds F2.3 gedeeld met Evidence.
- **Gewijzigd binnen de scope sinds `c5d8610`:** `evidence/adapters/postgres.py` en het nieuwe
  `text_search.py` (looprun 129, `a3beee9`: de zoekcode verhuist); `backend/pyproject.toml`
  (contract voor `text_search`); `application/http.py`, `use_cases.py` en `cli.py`, `openapi.json`,
  `README.md` en migratie `0018` (alleen zoeken in notities); `ARCHITECTURE.md` (r3, r305-306 en
  r340-355); `.claude/rules/coding-standards.md` (Referentiepatroon, `60e3ff5`).
- **Uitkomst:** geen nieuwe bevinding en geen nieuw signaal binnen de onderzochte scope; zie
  [Scan 2](#scan-2). De trigger van EVI-2026-04 is afgegaan zonder herstel of gedragswijziging.
  De module heeft drie open bevindingen.

## Bronnen

| Bron | Toepassingsbereik | Latere besluiten |
|---|---|---|
| [ARCHITECTURE.md:178-318](../../ARCHITECTURE.md#evidence), [r350-355](../../ARCHITECTURE.md#gedeelde-zoekcode) | Actuele module per onderdeel (F2.4, F2.6–F2.9, ESEF, webbron); gedeelde zoekcode | Statusregel r3 is sinds `60e3ff5` actueel; r200-201 zie EVI-2026-04 |
| [codestandaard](../../.claude/rules/coding-standards.md) r14-31 (Opslagmodellen), r33-40 (Transacties), r42-54 (Leespad), r106-109 (HTTP-grens), r111-125 (Importgrenzen) | Actuele regels voor alle modules | Sinds `60e3ff5` beheert ARCHITECTURE het Securities-gedrag (r81-84); de regels zelf zijn gelijk |
| [definitie §27](../aimm_definition.md#27-modulaire-architectuur) | Langetermijnrichting | Voor de bouwscope gaan MVP en techstack voor |
| [MVP](../aimm_mvp.md) v1.22, §3 r61-72, r76-108, r110-142, r144-176, r178-184, r305-311 | MVP-scope en bronregels | Besluiten 8 en 9 via de canonical-validatie |
| [techstack](../aimm_techstack.md), r143-188 (Leveranciersimport), r226-240 (Bestandsopslag), r353-375 (Tekst uit bronbestanden) | Vastgestelde technische uitwerking | Geen sinds ronde 1 |
| [plan van aanpak](../aimm_plan_van_aanpak.md) v1.4, §2 Beoordelingsregel, §5 F2.4 en F2.6–F2.9 | Fasering en acceptatie; fase 2 in afsluiting | Geen |
| Specs onder [`.ai/features/.archive/`](../../.ai/features/.archive/): `f2-4`, `f2-4-herstel`, `f2-4-verwijderen`, `f2-7`, `f2-7-normalisatie`, `f2-7-catalogus-lease`, `f2-7-jaarverslagaansluiting`, `f2-8-brontype`, `f2-8-tekstextractie`, `f2-8-leesweergave`, `f2-8-zoeken`, `f2-9-bevestiging`, `f2-9-waarneming`, `f2-9-keuze-snapshot`, `f2-9-bevestiging-contract`, `f2-9-dossier-bevestiging`, `f2-9-dossier-snapshot`, `esef-import`, `esef-leidend`, `esef-leidend-herstel`, `document-url`, `rapportage-identiteit`, `f2-1-zoeken`, `evi-keuze-vervalt`, `f2-3-zoeken-notities` (r22-27, r98-102) | Per spec het gebouwde onderdeel, 6–12 november; hun Beschermde invarianten zijn de toetsbare regels | `f2-9-bevestiging-contract` vervangt de bindingsregel van `f2-9-keuze-snapshot`; `esef-leidend` vervangt de bevestigingsmatrix van `f2-9-bevestiging`; `evi-keuze-vervalt` breidt "vervallen" uit naar een gecorrigeerde kalenderperiode; `f2-3-zoeken-notities` verplaatst de zoekcode zonder gedragswijziging |
| [F2.6-opdracht](../opdrachten/f2.6-eodhd-import.md) | Eerste EODHD-import (3 nov), zonder spec | Geen |
| [README](../../README.md) r456-497 (ESEF), r498-718 (kalender, waarneming, keuze, snapshot), r719-775 (EODHD), r776-910 (documenten), r911-952 (URL) | Gebruikersdocumentatie | r522-523 en r628-631: vervallen keuze (looprun 127) |

Open specs onder `.ai/features/` (`hoofdmap-alleen-conflict`, `nieuwste-deploylog-leidend`,
`refactor-loop`) gaan over de werkwijze en raken geen Evidence-gedrag. Reviewbevindingen uit
de runverslagen zijn invoer, geen bron.

## Contract

### Hergebruikt bewijs

Stand bij scan 2, op bronversie `733acf1`. Niets is opnieuw uitgevoerd. Elke testcommit is een
voorouder van de bronversie.

| Controle | Testcommit | Vindplaats | Toepasbaar op de bronversie |
|---|---|---|---|
| `sh scripts/check.sh`, exit 0 | `85ab0d1` (boom `31508a07`, de "inhoud" `31508a073b7a` in het runspoor) | [runspoor looprun 131](../../.ai/features/.archive/f2-1-twee-aandelen/implementation/report.md) r99 en r111 | Ja: gelijke boom (stap 4.1), en `git diff --name-only 85ab0d1..HEAD` bevat alleen `*.md` (stap 4.2) |
| `docker compose run --build --rm test`, exit 0 | `85ab0d1` | idem, r112 | Ja, als hierboven |
| `sh scripts/verify-f2.6.sh`, exit 0 | `a3beee9` | [runspoor looprun 129](../../.ai/features/.archive/f2-3-zoeken-notities/implementation/report.md) r47 | Ja: `verify-select.sh a3beee9` drukt alleen `check.sh` en `verify-f2.1.sh` af (stap 4.3). Buiten `*.md` verschillen alleen drie frontendbestanden uit looprun 131 |
| `sh scripts/verify-backup.sh`, exit 0 | `9659c55` | [implementatieverslag](../aimm_implementation_report.md) r1923 | Ja: `verify-select.sh 9659c55` selecteert `verify-backup` niet (stap 4.3) |

Het bewijs van scan 1 (`check.sh` op `4849737`, integratiesuite op `f21364f`) is vervangen door
het nieuwere bewijs hierboven. `verify-f2.6.sh` was in scan 1 historisch en is via `a3beee9`
weer actueel. Unit-tests, importcontracten en driftcontrole gelden via `check.sh`. Een test
bewijst alleen de zin die hij raakt.

### Scan 2

`git diff --name-only c5d8610..733acf1` binnen de scope: zie [Ronde](#ronde). Steekproef: van de
zinnen die sinds ronde 1 niet zijn beoordeeld (K2, K4–K6, K9) zijn K2 en K9 gekozen.

| Zin | Reden | Uitkomst | Hergebruikt bewijs |
|---|---|---|---|
| K1 | `backend/pyproject.toml` en de codestandaard gewijzigd | Klopt, voldaan. De Evidence-adapter importeert nu `aimm.text_search` (`evidence/adapters/postgres.py:29`). Dat is geen domeinmodule maar gedeelde pure code met een bron en een eigen importcontract (`pyproject.toml:137`, `:150-160`) | `check.sh` op `85ab0d1` (stap 4.1) |
| K3 | `application/use_cases.py` gewijzigd: alleen `search_notes` en `rebuild_note_search` (`use_cases.py:1066-1083`), zonder Evidence of poort | Klopt, voldaan | Integratiesuite op `85ab0d1`; `verify-f2.6.sh` op `a3beee9` (stap 4.3) |
| K7 | Migratie `0018_note_search.py` nieuw | Klopt, voldaan: `0018` raakt alleen schema `equity_intelligence` en laat de rechten gelijk | Integratiesuite op `85ab0d1` |
| K14 | Code gewijzigd: `search_passages` gebruikt `text_search`. Het herbeoordelingspad (techstack) was niet gewijzigd | Klopt, voldaan. De zoek-SQL (`evidence/adapters/postgres.py:1337-1372`) is op de naam van één constante na gelijk aan `c5d8610`; `text_search.py:28-102` bevat de verplaatste code ongewijzigd. Pad aangevuld | Integratiesuite op `85ab0d1`, met `test_passage_search_integration.py` |
| K15 | `application/http.py` en de codestandaard (Referentiepatroon) gewijzigd | Ongewijzigd: http.py kreeg alleen het zoeken in notities; de Evidence-routes zijn alleen verschoven. Klopt, behalve het NUL-geval van EVI-2026-02 | Integratiesuite op `85ab0d1` |
| K2 | Steekproef | Klopt, voldaan | Integratiesuite op `85ab0d1` |
| K9 | Steekproef | Klopt, voldaan; NUL-geval zie EVI-2026-02 | Integratiesuite op `85ab0d1` |
| K4–K6, K8, K10–K13 | Herbeoordelingspad ongewijzigd. Voor K8 is `ARCHITECTURE.md` gewijzigd, maar niet de kalender (r219-223) | Niet opnieuw beoordeeld; alleen regelverwijzingen bijgewerkt | `check.sh` en integratiesuite op `85ab0d1`; `verify-f2.6.sh` op `a3beee9` voor K4; `verify-backup.sh` op `9659c55` voor K12 |

De gewijzigde code voegt geen Evidence-gedrag toe; er is geen gedrag zonder bron gevonden.
Regelverwijzingen in gewijzigde bestanden zijn naar de bronversie verschoven.

### Contractzinnen

Per zin: bron, code, bescherming, oordeel (waargenomen; geverifieerd), testcommit, herbeoordelingspad en laatste beoordeling. Testcommit is steeds `85ab0d1`, tenzij anders vermeld.

**K1 — Eigendom en importgrens.** Alleen de Evidence-adapter leest of schrijft schema `evidence`. Evidence kent effect, notering en onderneming alleen als ID, zonder verwijzende sleutel naar een ander schema. Andere code gebruikt alleen `evidence/api.py` en `evidence/contracts.py`; Application importeert de rekenkern niet.
- Bron: codestandaard r14-24 en r111-125; ARCHITECTURE r180-192, r228-230, r273-276; MVP r178-184.
- Code: `backend/pyproject.toml:59-67`, `:76-85`, `:88-98`, `:121-160`; `application/bootstrap.py:20-26`; geen SQL op `evidence.*` buiten `evidence/adapters/postgres.py`.
- Bescherming: de importcontracten via `check.sh`. Dynamische SQL bewijzen die niet (codestandaard r123-125); daarvoor alleen deze review.
- Oordeel: klopt; voldaan voor de imports. Herbeoordeling: `backend/pyproject.toml`, `.claude/rules/coding-standards.md`. Laatst: scan 2.

**K2 — Transactie-eigenaar.** Evidence commit nooit zelf. `Runtime.evidence()` levert één sessie en één transactie; use-cases nesten geen transacties van verschillende modules.
- Bron: codestandaard r33-40; ARCHITECTURE r180-184.
- Code: `application/bootstrap.py:129-133`; geen `commit(` in `evidence/`; `application/use_cases.py:320-329`, `:575-585`.
- Bescherming: `test_documents_integration.py:158`; `test_document_text_integration.py:320`, `:415`, `:439`; `test_document_delete_integration.py:229`.
- Oordeel: klopt; voldaan. Herbeoordeling: `backend/src/aimm/application/bootstrap.py`. Laatst: scan 2.

**K3 — Netwerk alleen in een expliciete handeling, buiten een transactie.** Alleen EODHD-import, ESEF-import, zoeken bij aanmaken, identiteit zoeken en "document toevoegen vanaf URL" doen een netwerkrequest, steeds buiten een open transactie. Geen lees-, bevestigings-, keuze-, snapshot-, zoek- of extractiepad bereikt een poort.
- Bron: codestandaard r42-54; MVP r79-82 en r101-103; techstack r159-160; invarianten van `f2-1-zoeken`, `f2-9-*`, `esef-leidend-herstel` en `document-url`.
- Code: `application/use_cases.py:327`, `:369`, `:396`, `:520`; `evidence/api.py:554`, `:597`; de klasse `Evidence` houdt geen poort (`evidence/api.py:1245-1247`).
- Bescherming: `test_evidence_integration.py:175`, `:218`; `test_esef_import_integration.py:389`; `test_document_url_integration.py:275`; `test_kalender_integration.py:355`; `test_bevestiging_http_integration.py:114`; `test_snapshot_http_integration.py:121`; `verify-f2.6.sh` (geblokkeerde leverancier, requestteller).
- Oordeel: klopt; voldaan. Testcommit: `85ab0d1`, `a3beee9`. Herbeoordeling: `.claude/rules/coding-standards.md` (Leespad), `backend/src/aimm/application/use_cases.py`. Laatst: scan 2.

**K4 — EODHD-import.** Zonder `force` slaat een actuele dataset over; één import tegelijk. Een gelijke inhoud maakt geen nieuwe levering of feiten. Een ongeldige of mislukte levering laat de laatste geldige dataset actueel; levering, feiten en importregel slagen samen.
- Bron: ARCHITECTURE r180-186; techstack r162-180; MVP r96-100.
- Code: `evidence/api.py:1748-1858`; `application/use_cases.py:304-330`; `application/bootstrap.py:145-157`.
- Bescherming: `test_evidence_integration.py:121`, `:140`, `:209`, `:296`, `:323`, `:359`; `verify-f2.6.sh`.
- Oordeel: klopt; voldaan. Testcommit: `85ab0d1`, `a3beee9`. Herbeoordeling: `project/aimm_techstack.md` (Leveranciersimport). Laatst: ronde 1.

**K5 — ESEF-import.** De import vindt eerst de rapportages, kiest de nieuwste per periode-einde en legt elke rapportage in een eigen transactie vast. Een levering van een andere onderneming of een fout laat de vorige levering van die rapportage actueel; elke waarneming draagt haar `report_id`.
- Bron: ARCHITECTURE r204-211; spec `esef-import`.
- Code: `application/use_cases.py:342-423`; `evidence/api.py:1862-2010`.
- Bescherming: `test_esef_import_integration.py:186`, `:228`, `:281`, `:311`, `:367`, `:516`.
- Oordeel: klopt; voldaan. Herbeoordeling: `.ai/features/.archive/esef-import/spec.md`. Laatst: ronde 1.

**K6 — Onbekend blijft onbekend.** Normalisatie, bevestiging en volledigheidscontrole maken geen nul, standaardvaluta, afgeleide periode of som met een ontbrekend onderdeel; normalisatie leest decimaal uit de opgeslagen payload.
- Bron: MVP r117-118, r309; invarianten van `f2-7`, `f2-7-normalisatie`, `esef-import`, `f2-9-*`.
- Code: `evidence/normalization.py:47`, `:435-446` (een som alleen met alle onderdelen); `evidence/completeness.py:330-348` (een leveranciersnul is een probleem).
- Bescherming: `test_evidence_normalization.py`, `test_esef_normalization.py`, `test_evidence_volledigheid.py` (via `check.sh`); `test_esef_leidend_integration.py:125`.
- Oordeel: klopt voor de onderzochte plekken (niet elke tak van `normalization.py`); voldaan. Herbeoordeling: `project/aimm_mvp.md` (Minimale datadekking). Laatst: ronde 1.

**K7 — Alleen toevoegen.** Leveringen, feiten, imports, kalender, handmatige waarnemingen, keuzes, intrekkingen en snapshots worden nooit gewijzigd of gewist. Uitzonderingen zijn alleen brontype en omschrijving van een document, het vervangen van de extractie, en het wissen van een document zonder verwijzing met zijn extractie, passages en herkomst.
- Bron: ARCHITECTURE r180-182, r219-241; invarianten van `f2-4`, `f2-8-brontype`, `f2-9-*`, `document-url`.
- Code: de enige `UPDATE`/`DELETE` staan op `evidence/adapters/postgres.py:1120`, `:1154-1165`, `:1272`, `:1288`; rechten van `aimm_app` in `0005_evidence.py:136`, `0007:50`, `0009:24`, `0014:54`.
- Bescherming: `test_waarneming_integration.py:480`; `test_keuze_snapshot_integration.py:485`; `test_document_delete_integration.py:403`, `:438`; `test_document_url_integration.py:310`.
- Oordeel: klopt; voldaan. Herbeoordeling: `backend/migrations/versions/*`. Laatst: scan 2.

**K8 — Boekjaarkalender.** Actueel is per soort en label de laatst vastgelegde periode. Vastleggen toetst de kalender ná het vastleggen (vorm van het label, duur, geen overlap, kwartaal binnen boekjaar, unieke EODHD-sleutel), onder een advisory lock per onderneming.
- Bron: ARCHITECTURE r219-223.
- Code: `evidence/api.py:675-728`, `:1740-1746`; `evidence/adapters/postgres.py:1393-1413`.
- Bescherming: `test_kalender_integration.py:141`, `:223`, `:241`, `:277`.
- Oordeel: klopt; voldaan. Andere datums onder hetzelfde label laten een keuze vervallen (K10); een waarneming verschuift niet mee. Herbeoordeling: `ARCHITECTURE.md` (Evidence, kalender). Laatst: scan 1.

**K9 — Handmatige waarneming.** Een waarneming heeft begrip, waarde, eenheid, valuta, reden, een periode uit de actuele kalender en een niet-ingetrokken document van dit effect met een bestaande positie. Het document blijft gedeeld vergrendeld tot de commit. Een correctie bewaart de betwiste bronwaarde die Evidence zelf leest; de bronwaarde blijft ongewijzigd.
- Bron: spec `f2-9-waarneming`; MVP r120-124; ARCHITECTURE r228-232.
- Code: `evidence/api.py:761-800`, `:1356-1430`; `application/use_cases.py:809-846`.
- Bescherming: `test_waarneming_integration.py:184`, `:258`, `:304`, `:348`, `:558`, `:617`, `:661`.
- Oordeel: klopt; vrije tekst zonder NUL-controle (EVI-2026-02); voldaan. Herbeoordeling: `.ai/features/.archive/f2-9-waarneming/spec.md`. Laatst: scan 2.

**K10 — Keuze.** `record_choice` is de enige plek van kiezen en kiest alleen een waarde uit de actuele bevestiging, met dezelfde gelezen invoer. Met oorsprong, bronpad en waarde bindt zij aan precies die getoonde bronwaarde. De laatste niet-ingetrokken keuze geldt; intrekken bewaart de keuze, en een herimport overschrijft haar niet. De actuele keuze is vervallen en telt niet als zij een ingetrokken waarneming kiest, of als de actuele kalender voor haar soort en label een ander einde, bij een stroom een ander begin, of geen periode heeft; een eerdere keuze neemt haar plaats niet in.
- Bron: ARCHITECTURE r236-241, r247-249; specs `f2-9-keuze-snapshot`, `f2-9-bevestiging-contract`, `evi-keuze-vervalt` r27-33; plan van aanpak F2.9; MVP r131-140; README r628-631.
- Code: `evidence/api.py:839-929`, `:1460-1508`, `:1594-1615`, `:1543-1550` (`_read` geeft de kalender mee); `evidence/completeness.py:678-707`, de vervalregel op `:697-705`.
- Bescherming: `test_keuze_snapshot_integration.py:175`, `:279`, `:299`, `:431`; `test_bevestiging_http_integration.py:257`; `test_snapshot.py` (via `check.sh`).
- Oordeel: klopt; voldaan. De CLI kiest op oorsprong zonder getoonde waarde; een leverings- of filing-ID is per inhoud vast. Herbeoordeling: `.ai/features/.archive/f2-9-bevestiging-contract/spec.md`, `.ai/features/.archive/evi-keuze-vervalt/spec.md`, `backend/src/aimm/evidence/completeness.py` (`current_choices`). Laatst: scan 1.

**K11 — Snapshot.** Een snapshot neemt per combinatie de actuele keuze, anders de automatisch bruikbare waarde (`esef-leidend-4`, ook een afgeleide nul), met de volledigheidscontrole en de bronregel. Het verandert nooit; dezelfde inhoud geeft het bestaande snapshot, ook gelijktijdig. Een peildatum in de toekomst wordt geweigerd; een eerdere peildatum gebruikt de huidige bevestiging.
- Bron: ARCHITECTURE r236-241, r250-269; specs `f2-9-keuze-snapshot`, `f2-9-dossier-snapshot` r63-65, `esef-leidend`.
- Code: `evidence/api.py:1617-1673`; `evidence/completeness.py:754-773`; `evidence/adapters/postgres.py:429-442`, `:1565-1594`; uniek `(company_id, fingerprint)` in `0015_choices_snapshots.py:82`.
- Bescherming: `test_keuze_snapshot_integration.py:337`, `:431`; `test_esef_leidend_integration.py:270`; `test_snapshot_http_integration.py:121`, `:204`.
- Oordeel: klopt; voldaan. Een vervallen keuze komt er niet in (`evidence/completeness.py:761-765`); de automatische waarde van die combinatie wel (`:766-770`). Herbeoordeling: `.ai/features/.archive/f2-9-keuze-snapshot/spec.md`, `.ai/features/.archive/esef-leidend/spec.md`, `backend/src/aimm/evidence/completeness.py` (`snapshot_values`, `current_choices`). Laatst: scan 1.

**K12 — Documenten toevoegen en wijzigen.** Upload en "toevoegen vanaf URL" gebruiken dezelfde controle op type, grootte, bestandsnaam en brontype. Een document is uniek per aandeel en SHA-256; het bestand staat op zijn hash in de documentmap, buiten elke transactie weggeschreven, en de adapter weigert elke verwijzing buiten die map. Alleen brontype en omschrijving zijn te wijzigen.
- Bron: ARCHITECTURE r271-283, r308-318; README r776-794; plan van aanpak F2.4; specs `f2-4`, `f2-8-brontype`, `document-url`.
- Code: `evidence/api.py:997-1150`, `:1253-1315`; `evidence/adapters/files.py:36-95`; `evidence/adapters/postgres.py:1040-1070`; `application/use_cases.py:470-545`; uniek `(security_id, sha256)` in `0006_documents.py:40`.
- Bescherming: `test_documents_integration.py:87`, `:123`, `:158`, `:198`, `:229`, `:251`, `:282`, `:312`; `test_document_url_integration.py:141`, `:173`, `:241`; `verify-backup.sh` (documentvolume).
- Oordeel: klopt; voldaan. Testcommit: `85ab0d1`, `9659c55`. Herbeoordeling: `README.md` (Documenten per aandeel), `.ai/features/.archive/document-url/spec.md`. Laatst: scan 1.

**K13 — Wissen of intrekken van een document.** Verwijst een handmatige waarneming (ook een ingetrokken) naar een document, dan wordt het ingetrokken; anders wissen document, extractie, passages en herkomst in één transactie. Het bestand verdwijnt pas na de commit, buiten de transactie, onder het bestandsslot en alleen als geen document het nog gebruikt. Een verwijzing vanuit een notitie beschermt niet.
- Bron: MVP r153-162; ARCHITECTURE r232-235, r279-283; spec `f2-4-verwijderen`.
- Code: `application/use_cases.py:548-592`; `evidence/adapters/postgres.py:1134-1225`.
- Bescherming: `test_document_delete_integration.py:111` t/m `:438`; `test_waarneming_integration.py:418`, `:558`.
- Oordeel: klopt; keuzes en snapshots verwijzen via de waarneming; voldaan. Herbeoordeling: `project/aimm_mvp.md` (Documentinhoud). Laatst: scan 1.

**K14 — Tekstextractie en zoeken.** De tekst is afgeleid en altijd opnieuw te maken. `pdftotext` draait alleen in `adapters/pdf_text.py`, zonder shell en met tijd-, geheugen- en uitvoerlimiet, buiten een transactie. Alleen de laatst gestarte run schrijft, in één transactie; lege tekst telt niet als gelezen. Zoeken leest alleen passages van extracties `gereed` bij dit aandeel.
- Bron: ARCHITECTURE r285-306, r350-355; techstack r353-375; plan van aanpak F2.8; specs `f2-8-tekstextractie`, `f2-8-zoeken`, `f2-3-zoeken-notities` r22-27 (verplaatsing zonder gedragswijziging).
- Code: `evidence/adapters/pdf_text.py:39-121`; `evidence/api.py:1167-1225`, `:1683-1734`; `evidence/adapters/postgres.py:1227-1391` (filter op `gereed` en effect op `:1347-1349`); `backend/src/aimm/text_search.py:28-102`; `application/use_cases.py:630-697`.
- Bescherming: `test_document_text_integration.py:116` t/m `:520`; `test_passage_search_integration.py:89` t/m `:334`.
- Oordeel: klopt; voldaan. Een herextractie en een opgeslagen vindplaats: zie EVI-2026-03. Herbeoordeling: `project/aimm_techstack.md` (Tekst uit bronbestanden), `backend/src/aimm/evidence/adapters/postgres.py` (`search_passages`, extractie), `backend/src/aimm/text_search.py`. Laatst: scan 2.

**K15 — Toegang en foutvertaling van de Evidence-routes.** Elke Evidence-route onder `/api/v1/securities/{security_id}` vraagt ontgrendeling en controleert het effect via Securities. Een weigering van Evidence wordt `422`, een onbekend effect, document of snapshot `404`, ongeldige invoer nooit `500`. CLI-fouten geven een niet-nul exitstatus.
- Bron: codestandaard r106-109; implementatieplan §6; ARCHITECTURE r242-255.
- Code: `application/http.py:1423`, `:1610`, `:1682`, `:1732`, `:1763`, `:1880` (`access.require`); vertaling op `http.py:1493-1580`, `:1700-1751`, `:1830`, `:1868`, `:1927-1938`.
- Bescherming: `test_bevestiging_http_integration.py:178`, `:216`; `test_snapshot_http_integration.py:221`; `test_passage_search_integration.py:311`, `:334`; `test_document_url_integration.py:241`; `test_document_delete_integration.py:151`.
- Oordeel: wijkt af voor vrije tekst met een NUL-teken (EVI-2026-02); voldaan voor toegang, 404 en 422, het NUL-geval heeft geen test. Herbeoordeling: `backend/src/aimm/application/http.py`, `.claude/rules/coding-standards.md` (Referentiepatroon). Laatst: scan 2.

## Bevindingen

| ID | Klasse | Uitkomst | Verwijzing |
|---|---|---|---|
| EVI-2026-01 | Gedrag zonder bron (keuze na een gecorrigeerde kalenderperiode) | Opgelost: besluit A, een keuze op een gecorrigeerde periode is vervallen | [spec evi-keuze-vervalt](../../.ai/features/.archive/evi-keuze-vervalt/spec.md); looprun 127, merge `4849737` |

Open bevindingen, met het oordeel uit de beoordeling van ronde 1 verwerkt:

| ID | Klasse | Locatie | Bron | Last of risico | Zekerheid |
|---|---|---|---|---|---|
| EVI-2026-02 | Functionele fout | `backend/src/aimm/evidence/api.py:766` (reden waarneming), `:1443` en `:1600` (reden intrekken), `:1478` (reden keuze), `:683` (bron kalenderperiode, alleen via de CLI); `application/http.py:628`, `:641`, `:650`; middleware `http.py:993-996`; alleen `OperationalError` wordt 503 (`http.py:1056`) | Codestandaard r106-109: ongeldige invoer wordt `422`. Dezelfde module weigert een NUL-teken wel in de omschrijving (`evidence/api.py:1054`) en de zoekterm (`evidence/api.py:535`) | Een NUL-teken in een redenveld bereikt de database; PostgreSQL weigert het en de HTTP-route geeft `500` in plaats van `422`. Er wordt niets opgeslagen; laag risico. Het CLI-pad kan niet optreden: argv kan op Linux geen NUL-teken bevatten | [ZEKER] voor de code; [TE VERIFIËREN] de feitelijke 500 (niet uitgevoerd) |
| EVI-2026-03 | Tegenstrijdige betekenis | `backend/src/aimm/evidence/api.py:1408-1428` (een waarneming bewaart document, bestandsnaam en positie, geen tekst of extractierevisie); `evidence/adapters/postgres.py:1271-1274` (herextractie vervangt de passages) | Techstack r364-365: broncitaten veranderen bij herextractie niet stilzwijgend; behoud tekst en extractierevisie. Spec `f2-9-waarneming` r47: de vindplaats is document plus positie. Ook techstack r360 en r366-368 | Bij een tekst- of HTML-document kan een nieuwe extractorversie de passages anders nummeren; de vindplaats wijst dan naar andere tekst. Voor een PDF is de positie de fysieke pagina. De waarde zelf verandert niet; laag risico | [TE VERIFIËREN]: of een vindplaats een "broncitaat" is, is niet gedefinieerd |
| EVI-2026-04 | Verouderde documentatie | `ARCHITECTURE.md:200-201` | ARCHITECTURE r160-165 (Securities); README r442-445; spec `sec-identifier-per-effect` | De Evidence-sectie noemt nog "een rijvergrendeling op die notering"; sinds looprun 126 geldt de regel per effect en vergrendelt toevoegen het effect (`securities/api.py:160`). Een lezer vindt twee regels | [ZEKER] |

Notities zonder bevinding (geen bron, of een risico buiten Proportioneel testen):

- Handmatige waarnemingen hebben geen uniciteit; een dubbele invoer geeft twee gelijke waarnemingen.
- De herkomst-URL wordt niet genormaliseerd (`0014_document_url.py:50`): hoofdletters in schema
  of host geven een tweede herkomstregel.
- De HTTP-laag telt de 200 tekens van de omschrijving vóór het trimmen (`application/http.py:414`),
  Evidence erna (`evidence/api.py:1052`).
- De CLI accepteert een positie boven 2.147.483.647; dat eindigt met een niet-nul exitstatus.
- Een ESEF-levering van een andere onderneming wordt als mislukte import bewaard (techstack r165-166).
- Een tweede upload van hetzelfde bestand negeert nieuw brontype en nieuwe naam (README r780-781).
- Wordt een gecorrigeerde periode later weer met de oorspronkelijke datums vastgelegd, dan geldt
  de vervallen keuze opnieuw (`evi-keuze-vervalt` r27-29); de test dekt alleen gelijke datums.
- Herbeoordelingspaden die alleen naar een spec of document wijzen, missen een codewijziging: in
  scan 1 bij K10 en K11, in scan 2 bij K14. De zinnen zijn toch beoordeeld en hun codepad toegevoegd.
- `text_search.py` heeft geen eigen unit-test; de integratietests van passages en notities dekken
  de verplaatste code. Geen risico uit Proportioneel testen.

## Herstelpakket

Eén pakket, als spec in de gewone cyclus; geen refactor, want geen bevinding is een structurele
afwijking.

**EVI-2026-01, uitgevoerd** (besluit A van Erwin). Code `f21364f`, merge `4849737`; `check.sh` en
integratiesuite groen; review Codex PASS; acceptatie AKKOORD op 12 november 2026; release
`artifacts/release-20261112T182311Z.log`; runspoor in het
[verslag](../../.ai/features/.archive/evi-keuze-vervalt/implementation/report.md). Gegevenscontrole
op `aimm-dev` na de release: voldaan (0 rijen; er waren nog geen keuzes of kalenderregels).

**EVI-2026-02, bugfix.** Weiger een NUL-teken in elke vrije tekst van Evidence op één plek in
`evidence/api.py`, met dezelfde melding als bij de omschrijving. Verdwijnt: de 500; blijft: alle
andere validatie en de opslag. Geraakt: `POST /observations`, `POST /choices` en hun
`/withdrawal`-routes, ook via het dossier in de UI; de CLI niet. Acceptatie: één geval per veld
in de bestaande weigeringstests van waarneming en keuze; verwacht `InvalidObservationError` of
`InvalidChoiceError` zonder opslag, via HTTP `422`.

**EVI-2026-03, besluit Erwin.** Aanbeveling: verduidelijk in de techstack dat een vindplaats
(document en positie) geen broncitaat is, en dat een blijvend broncitaat pas met fase 5 tekst en
extractierevisie bewaart. Kiest Erwin anders, dan volgt een eigen spec.

**EVI-2026-04, documentherstel.** Pas `ARCHITECTURE.md:200-201` aan op de regel per effect, of
verwijs naar de Securities-sectie. Alleen Markdown.

## Open punten

Opgenomen in de [todo](../aimm_todo.md) onder Nice-to-have; EVI-2026-01 is afgevinkt.

| ID | Trigger voor heroverweging | Voorgestelde todo-regel |
|---|---|---|
| EVI-2026-02 | Bij de volgende wijziging aan de validatie in `evidence/api.py` | `- [ ] Weiger een NUL-teken in alle vrije tekst van Evidence met 422 (EVI-2026-02).` |
| EVI-2026-03 | Bij de specificatie van fase 5 (broncitaten), of bij een nieuwe versie van extractor `aimm-html` of de tekstsplitsing | `- [ ] Bepaal of een vindplaats van een handmatige waarneming een broncitaat is en pas techstack of waarneming daarop aan (EVI-2026-03).` |
| EVI-2026-04 | Bij de volgende wijziging aan `ARCHITECTURE.md` (afgegaan in scan 2, zie onder) | `- [ ] Werk de identifierregel in ARCHITECTURE.md (Evidence, rapportagebron) bij naar één per effect (EVI-2026-04).` |

Toetsing in scan 2:

- **EVI-2026-02:** niet afgegaan; `evidence/api.py` is sinds `c5d8610` ongewijzigd en het defect
  bestaat nog op de genoemde regels.
- **EVI-2026-03:** niet afgegaan; geen spec voor fase 5, en `evidence/html_text.py` en de extractie
  in de adapter zijn ongewijzigd. De herbouw van F2.3 geldt alleen de zoektekst van notities.
- **EVI-2026-04:** afgegaan zonder gedragswijziging: `ARCHITECTURE.md` veranderde in `60e3ff5`
  (statusregel) en `a3beee9` (zoeken in notities), maar r200-201 is nog verouderd. Voorstel voor
  Erwin: trigger "bij de volgende inhoudelijke wijziging van de Evidence- of Securities-sectie".

## Niet onderzocht

- Geen test, build of container gedraaid; `aimm-dev` en `artifacts/` niet bekeken.
- De oorspronkelijke logs van het hergebruikte bewijs; alleen de runsporen en verslagen. Welke
  commando's op het mergeresultaat van looprun 131 draaiden, noemt het runspoor niet.
- De volledige inhoud van `normalization.py`, `catalog.py` en de matrix van `completeness.confirm`
  (alleen gelezen voor K6, K10 en K11); `adapters/eodhd.py`, `esef.py` en `web.py` op
  protocolniveau (alleen hun plek als poort en hun aanroepers).
- De frontend, ook `document-reader.tsx` en `security-documents.tsx` uit looprun 131, en de live
  verify-scripts (`verify-*-live.sh`).
- Prestaties van `_read` (leest bij elke bevestiging alle ESEF-leveringen) en de lockkey van de
  kalender op 4 bytes van het UUID.
- Scan 2: K4–K6, K8 en K10–K13 zijn niet opnieuw beoordeeld; hun regelverwijzingen zijn wel op de
  bronversie gecontroleerd.

## Meting

- **Ronde 1:** 12 november 2026, 18:03–18:12 (CET); 463 regels. **Scan 1:** 19:32–19:38; 622 regels.
- **Scan 2:** 12 november 2026, 23:57 tot 13 november 2026, 00:05 (CET), volgens `date`.
  Omvang na de scan: 285 regels (`wc -l`), teruggebracht van 623.
