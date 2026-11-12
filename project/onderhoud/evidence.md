# Moduleonderhoud — Evidence

## Ronde

- **Datum:** 12 november 2026. Ronde 1: de eerste volledige beoordeling van de module, volgens
  de skill [module-review](../../.claude/skills/module-review.md) met `module = evidence` en
  `modus = volledig`.
- **Beoordelaar:** Claude Code (desktop-app), provider Anthropic, model Claude Opus 5.5
  (`claude-opus-5-5`). Twee read-only subagents (zelfde model) zochten de grenzen en de
  schrijfpaden af; elke bevinding hieronder is daarna in de code zelf gecontroleerd.
- **Bronversie:** `main` op `d90df5fb5a637dd3b056a6d78865b9e2d5a51db5` (boom `9d89e99a`),
  gelezen uit de werkboom.
- **Werkboom bij start:** `git status --short` leeg. `artifacts/` is genegeerd en niet gelezen.
- **Werkboom bij einde:** `git status --short` toont `?? project/onderhoud/evidence.md` (dit
  bestand) en de verslagen `backups.md` en `equity_intelligence.md` van twee gelijktijdige
  sessies, buiten deze scope. HEAD is gelijk aan de start; `git diff --name-only d90df5f..HEAD`
  is leeg.
- **Scope:**
  - `backend/src/aimm/evidence/` (`api.py`, `contracts.py`, `catalog.py`, `completeness.py`,
    `normalization.py`, `html_text.py`, `adapters/postgres.py`, `eodhd.py`, `esef.py`,
    `files.py`, `pdf_text.py`, `web.py`)
  - migraties `0005_evidence.py` tot en met `0016` voor zover ze schema `evidence` raken
  - consumenten: `backend/src/aimm/application/bootstrap.py`, `use_cases.py`, `http.py`, `cli.py`;
    de verwijzing vanuit notities (`equity_intelligence/content.py`) alleen voor het verwijderen
    van documenten
  - in `frontend/src/generated/openapi.json`: de routes onder
    `/api/v1/securities/{security_id}/` voor documenten, passages, bevestiging, waarnemingen,
    keuzes en snapshots, alleen via hun HTTP-laag
  - `[tool.importlinter]` in `backend/pyproject.toml`
  - tests: de integratietests `test_evidence_integration.py`, `test_esef_import_integration.py`,
    `test_documents_integration.py`, `test_document_delete_integration.py`,
    `test_document_url_integration.py`, `test_document_text_integration.py`,
    `test_passage_search_integration.py`, `test_kalender_integration.py`,
    `test_waarneming_integration.py`, `test_keuze_snapshot_integration.py`,
    `test_esef_leidend_integration.py`, `test_bevestiging_http_integration.py`,
    `test_snapshot_http_integration.py`; unit-tests op naam; `scripts/verify-f2.6.sh`,
    `scripts/verify-backup.sh`, `scripts/verify-select.sh`
- **Uitkomst:** ronde nog niet afgerond: vier bevindingen wachten op de beoordeling van Erwin.
  Geen ervan is een structurele afwijking.
- **Beoordeling:** 12 november 2026, getoetst tegen code en bronnen door een aparte Claude
  Code-toetsing en op verzoek van Erwin verwerkt; zie [Beoordeling](#beoordeling). Het risico
  van EVI-2026-01 is lager dan gemeld; het CLI-pad van EVI-2026-02 is onbereikbaar.
- **Afsluiting:** 12 november 2026. EVI-2026-01 is opgelost en gereleased (zie
  [Herstelpakket](#herstelpakket)); EVI-2026-02 tot en met 04 zijn uitgesteld met een trigger.
  Daarmee is de ronde afgerond. De module heeft drie open bevindingen.
- **Scan 1:** 12 november 2026, `modus = scan`, door Claude Code (desktop-app), provider
  Anthropic, model Claude Opus 5.5 (`claude-opus-5-5`), zonder subagents. Bronversie `main` op
  `c5d861079aad1f762215758435c9e16cc0730581` (boom `27bd73b4`), gelezen uit de werkboom. Werkboom
  bij start: `git status --short` leeg. Bij einde: gewijzigd zijn dit verslag en `backups.md` en
  `equity_intelligence.md` van gelijktijdige scans; HEAD is gelijk aan de start. Scope als ronde 1;
  daarin gewijzigd sinds `d90df5f`, allemaal uit looprun 127 (`f21364f`): `evidence/api.py`,
  `evidence/completeness.py`, `evidence/contracts.py`, `application/http.py` (docstring), `openapi.json` (beschrijving), de
  README (kalender en keuze) en de tests `test_keuze_snapshot_integration.py`, `test_snapshot.py`
  en `test_esef_leidend.py`. Uitkomst: geen nieuwe bevinding en geen nieuw signaal binnen de
  onderzochte scope; zie [Scan 1](#scan-1). De module heeft drie open bevindingen.

## Bronnen

| Bron | Toepassingsbereik | Latere besluiten |
|---|---|---|
| [ARCHITECTURE.md:178-318](../../ARCHITECTURE.md#evidence) | Actuele module, per onderdeel (F2.4 t/m F2.9, ESEF, webbron) | Statusregel r3 noemt nog alleen fase-1-code (al gemeld als SEC-2026-02); r200-201 zie EVI-2026-04 |
| [codestandaard](../../.claude/rules/coding-standards.md) r14-31 (Opslagmodellen), r33-40 (Transacties), r42-54 (Leespad), r104-107 (HTTP-grens), r109-123 (Importgrenzen) | Actuele regels voor alle modules | Leespad aangevuld met zoeken (6 nov), rapportage-identiteit (8 nov) en `WebSource` (document-url) |
| [definitie §27](../aimm_definition.md#27-modulaire-architectuur) | Langetermijnrichting | Voor de bouwscope gaan MVP en techstack voor (definitie r3-8) |
| [MVP](../aimm_mvp.md) v1.22, §3 r61-72, Lokale bedrijfsdata r76-108, Minimale datadekking r110-142, Documentinhoud r144-176, Modulegrenzen r178-184, Historie r305-311 | MVP-scope en bronregels | Besluiten 8 en 9 (intake 11 nov) via de canonical-validatie; uitwerking in ESEF leidend |
| [techstack](../aimm_techstack.md) (12 nov), Leveranciersimport r143-188, Bestandsopslag r226-240, Tekst uit bronbestanden r353-375 | Vastgestelde technische uitwerking | Uitzondering `sourceReference` in notities (12 nov) |
| [plan van aanpak](../aimm_plan_van_aanpak.md) v1.4, §2 Beoordelingsregel, F2.4 en F2.6–F2.9 | Fasering en acceptatie; fase 2 nog open | Geen |
| Specs onder [`.ai/features/.archive/`](../../.ai/features/.archive/): `f2-4`, `f2-4-herstel`, `f2-4-verwijderen`, `f2-7`, `f2-7-normalisatie`, `f2-7-catalogus-lease`, `f2-7-jaarverslagaansluiting`, `f2-8-brontype`, `f2-8-tekstextractie`, `f2-8-leesweergave`, `f2-8-zoeken`, `f2-9-bevestiging`, `f2-9-waarneming`, `f2-9-keuze-snapshot`, `f2-9-bevestiging-contract`, `f2-9-dossier-bevestiging`, `f2-9-dossier-snapshot`, `esef-import`, `esef-leidend`, `esef-leidend-herstel`, `document-url`, `rapportage-identiteit`, `f2-1-zoeken`, `evi-keuze-vervalt` | Per spec het gebouwde onderdeel, 6–12 november; hun Beschermde invarianten zijn de toetsbare regels | `f2-9-bevestiging-contract` vervangt de bindingsregel van `f2-9-keuze-snapshot`; `esef-leidend` vervangt de bevestigingsmatrix van `f2-9-bevestiging`; `evi-keuze-vervalt` (besluit EVI-2026-01) breidt "vervallen" uit `f2-9-keuze-snapshot` r65-66 uit naar een gecorrigeerde kalenderperiode |
| [F2.6-opdracht](../opdrachten/f2.6-eodhd-import.md) | Eerste EODHD-import (3 nov), zonder spec | Geen |
| [README](../../README.md) r456-497 (ESEF), r498-718 (kalender, waarneming, keuze, snapshot), r719-775 (EODHD), r776-910 (documenten), r911-952 (URL) | Gebruikersdocumentatie | r522-523 en r628-631: een keuze vervalt bij een gecorrigeerde periode (looprun 127) |

Open specs onder `.ai/features/` (`f2-1-twee-aandelen`, `f2-2-notities-ontwerp`,
`f2-3-zoeken-notities`) wijzigen geen Evidence-gedrag. Reviewbevindingen uit de runverslagen
zijn hier invoer, geen bron.

## Contract

### Hergebruikt bewijs

Stand bij scan 1, op bronversie `c5d8610`. Niets is opnieuw uitgevoerd. Elke testcommit is een
voorouder van de bronversie.

| Controle | Testcommit | Vindplaats | Toepasbaar op de bronversie |
|---|---|---|---|
| `sh scripts/check.sh`, exit 0 | `4849737` (boom `203bc2f2`, gelijk aan release `633b367`) | [runspoor looprun 127](../../.ai/features/.archive/evi-keuze-vervalt/implementation/report.md) r15-17 en r29-30. `release.sh` draait `check.sh` op het mergeresultaat en zet de merge terug bij rood (`scripts/release.sh:14`, `:180`); `4849737` is gedeployd | Ja: `git diff --name-only 4849737..HEAD` bevat alleen `*.md` (stap 4.2) |
| `docker compose run --build --rm test`, exit 0 | `f21364f` (boom `c8ab4028`, de "inhoud" in het runspoor) | idem, r11 en r24 | Ja: `verify-select.sh f21364f` drukt alleen `sh scripts/check.sh` af. Het enige verschil buiten `*.md` is `frontend/src/components/backups-view.tsx` uit looprun 128 (stap 4.3) |
| `sh scripts/verify-backup.sh`, exit 0 | `9659c55` | [implementatieverslag](../aimm_implementation_report.md) r1923 | Ja: `verify-select.sh 9659c55` selecteert `verify-backup` niet (stap 4.3) |
| `sh scripts/verify-f2.6.sh`, exit 0 | `4664d48` | [ui-huisstijl](../../.ai/features/.archive/ui-huisstijl/implementation/report.md) r236 | Nee, historisch (stap 4.4): `verify-select.sh 4664d48` selecteert nu `verify-f2.6`, door `evidence/api.py` en `evidence/contracts.py` in `f21364f`. Het runspoor van looprun 127 noemt geen verify-script |

`check.sh` op `f21364f` (runspoor r23) is niet gebruikt: `verify-select.sh` drukt `check.sh`
altijd af, en het verschil met de bronversie bevat de back-upwijziging. Het runspoor noemt bij
het mergeresultaat (r30) geen commando's; daarom geldt de integratiesuite alleen via `f21364f`.
Het bewijs van ronde 1 op `7e54867` is vervangen: `verify-select.sh 7e54867` selecteert nu de
integratiesuite. Daarmee gelden unit-tests, importcontracten en driftcontrole (via `check.sh`)
en de hele integratiesuite als actueel bewijs, met de nieuwe test van EVI-2026-01. Een test
bewijst alleen de zin die hij raakt.

### Scan 1

`git diff --name-only d90df5f..c5d8610` binnen de scope: zie [Ronde](#ronde). Alle zinnen zijn in
ronde 1 beoordeeld, dus de steekproef had geen oudste zin. Gekozen zijn K8 (de kalender, naast
de wijziging) en K13 (een pad ver van de wijziging).

| Zin | Reden | Uitkomst | Hergebruikt bewijs en waarom |
|---|---|---|---|
| K10 | Gewijzigde code: `current_choices` (`completeness.py:678-707`) en `Evidence._read` (`api.py:1537-1551`). Het herbeoordelingspad (alleen specs) was niet gewijzigd | Zin aangevuld met de bron `evi-keuze-vervalt`; klopt, voldaan | Integratiesuite op `f21364f` (stap 4.3), met `test_keuze_snapshot_integration.py:431`; `check.sh` op `4849737` (stap 4.2) voor `test_snapshot.py` |
| K11 | Gewijzigde code: het snapshot volgt `current_choices`. Het herbeoordelingspad was niet gewijzigd | Klopt nu ook voor een gecorrigeerde periode; voldaan | Als K10 |
| K12 | Herbeoordelingspad `README.md` gewijzigd; de sectie Documenten per aandeel (r776-910) niet | Klopt, voldaan | Integratiesuite op `f21364f` (stap 4.3); `verify-backup.sh` op `9659c55` (stap 4.3) |
| K15 | Herbeoordelingspad `application/http.py` gewijzigd: alleen de docstring van `ChoiceResponse` (`http.py:466-468`) | Ongewijzigd: klopt, behalve het NUL-geval van EVI-2026-02 | Integratiesuite op `f21364f` (stap 4.3) |
| K8 | Steekproef | Klopt, voldaan; de verwijzing naar EVI-2026-01 is bijgewerkt | Integratiesuite op `f21364f` (stap 4.3) |
| K13 | Steekproef | Klopt, voldaan | Integratiesuite op `f21364f` (stap 4.3) |
| K1–K7, K9, K14 | Herbeoordelingspad ongewijzigd, geen steekproef | Niet opnieuw beoordeeld; alleen regelverwijzingen bijgewerkt | `check.sh` op `4849737` (stap 4.2) en integratiesuite op `f21364f` (stap 4.3). Voor K3 en K4 is `verify-f2.6.sh` historisch; de requestteller in `test_evidence_integration.py:175` dekt het netwerkverbod nog |

De gewijzigde code doet wat de spec `evi-keuze-vervalt` vraagt; er is geen gedrag zonder bron
gevonden. Regelverwijzingen in gewijzigde bestanden zijn verschoven naar de bronversie; een
verwijzing met "op `d90df5f`" beschrijft bewust de oude code.

### K1 — Eigendom en importgrens

- **Zin:** alleen de Evidence-adapter leest of schrijft schema `evidence`, en Evidence kent
  effect, notering en onderneming alleen als ID, zonder verwijzende sleutel naar een ander schema.
  Andere code gebruikt alleen `evidence/api.py` en `evidence/contracts.py`; Application
  importeert de rekenkern niet.
- **Bron:** codestandaard r14-24 en r109-123; ARCHITECTURE r180-192, r228-230, r273-276; MVP
  r178-184.
- **Code:** `backend/pyproject.toml:59-67`, `:76-85`, `:88-98`, `:121-148`;
  `application/bootstrap.py:20-26`; geen SQL op `evidence.*` buiten
  `evidence/adapters/postgres.py`; verwijzende sleutels in `0005`–`0015` blijven binnen
  `evidence.*`.
- **Bescherming:** de importcontracten via `check.sh`.
- **Waargenomen:** klopt. `evidence/` importeert geen andere domeinmodule; er is geen
  importcontract dat dat verbiedt, alleen de acyclische regel (notitie).
- **Geverifieerd:** voldaan voor de imports. Dynamische SQL bewijzen importcontroles niet
  (codestandaard r121-123); daarvoor alleen deze review.
- **Testcommit:** `4849737`.
- **Herbeoordeling bij wijziging van:** `backend/pyproject.toml`, `.claude/rules/coding-standards.md`.
- **Laatst beoordeeld:** ronde 1, 12 november 2026.

### K2 — Transactie-eigenaar

- **Zin:** Evidence commit nooit zelf. `Runtime.evidence()` levert één sessie en één transactie;
  use-cases nesten geen transacties van verschillende modules.
- **Bron:** codestandaard r33-40; ARCHITECTURE r180-184.
- **Code:** `application/bootstrap.py:130-133`; geen `commit(` in `evidence/`;
  `application/use_cases.py:318-327`, `573-583`.
- **Bescherming:** `test_documents_integration.py:158`; `test_document_text_integration.py:320`,
  `:415`, `:439`; `test_document_delete_integration.py:229`.
- **Waargenomen:** klopt.
- **Geverifieerd:** voldaan, via de integratiesuite.
- **Testcommit:** `f21364f`, `4849737`.
- **Herbeoordeling bij wijziging van:** `backend/src/aimm/application/bootstrap.py`.
- **Laatst beoordeeld:** ronde 1, 12 november 2026.

### K3 — Netwerk alleen in een expliciete handeling, buiten een transactie

- **Zin:** alleen EODHD-import, ESEF-import, zoeken bij aanmaken, identiteit zoeken en
  "document toevoegen vanaf URL" doen een netwerkrequest, steeds buiten een open transactie.
  Geen lees-, bevestigings-, keuze-, snapshot-, zoek- of extractiepad bereikt een poort.
- **Bron:** codestandaard r42-54; MVP r79-82 en r101-103; techstack r159-160; invarianten van
  `f2-1-zoeken`, `f2-9-*`, `esef-leidend-herstel` en `document-url`.
- **Code:** `application/use_cases.py:325`, `:367`, `:394`, `:518`; `evidence/api.py:554`,
  `:597`; de klasse `Evidence` houdt geen poort (`evidence/api.py:1245-1247`).
- **Bescherming:** `test_evidence_integration.py:175`, `:218`;
  `test_esef_import_integration.py:389`; `test_document_url_integration.py:275`;
  `test_kalender_integration.py:355`; `test_bevestiging_http_integration.py:114`;
  `test_snapshot_http_integration.py:121`; `verify-f2.6.sh` (geblokkeerde leverancier,
  requestteller; historisch sinds `f21364f`).
- **Waargenomen:** klopt.
- **Geverifieerd:** voldaan.
- **Testcommit:** `f21364f`, `4849737`; `4664d48` historisch.
- **Herbeoordeling bij wijziging van:** `.claude/rules/coding-standards.md` (Leespad),
  `backend/src/aimm/application/use_cases.py`.
- **Laatst beoordeeld:** ronde 1, 12 november 2026.

### K4 — EODHD-import

- **Zin:** zonder `force` slaat een actuele dataset over; één import tegelijk. Een gelijke inhoud
  maakt geen nieuwe levering of feiten. Een ongeldige of mislukte levering laat de laatste geldige
  dataset actueel; levering, feiten en importregel slagen samen.
- **Bron:** ARCHITECTURE r180-186; techstack r162-180; MVP r96-100.
- **Code:** `evidence/api.py:1748-1858`; `application/use_cases.py:302-328`;
  `application/bootstrap.py:145-157`.
- **Bescherming:** `test_evidence_integration.py:121`, `:140`, `:209`, `:296`, `:323`, `:359`;
  `verify-f2.6.sh` (historisch sinds `f21364f`).
- **Waargenomen:** klopt.
- **Geverifieerd:** voldaan.
- **Testcommit:** `f21364f`, `4849737`; `4664d48` historisch.
- **Herbeoordeling bij wijziging van:** `project/aimm_techstack.md` (Leveranciersimport).
- **Laatst beoordeeld:** ronde 1, 12 november 2026.

### K5 — ESEF-import

- **Zin:** de import vindt eerst de rapportages, kiest de nieuwste per periode-einde en legt
  elke rapportage in een eigen transactie vast. Een levering van een andere onderneming of een
  fout laat de vorige levering van die rapportage actueel; elke waarneming draagt haar
  `report_id`.
- **Bron:** ARCHITECTURE r204-211; spec `esef-import`.
- **Code:** `application/use_cases.py:340-421`; `evidence/api.py:1862-2010`.
- **Bescherming:** `test_esef_import_integration.py:186`, `:228`, `:281`, `:311`, `:367`, `:516`.
- **Waargenomen:** klopt.
- **Geverifieerd:** voldaan, via de integratiesuite.
- **Testcommit:** `f21364f`, `4849737`.
- **Herbeoordeling bij wijziging van:** `.ai/features/.archive/esef-import/spec.md`.
- **Laatst beoordeeld:** ronde 1, 12 november 2026.

### K6 — Onbekend blijft onbekend

- **Zin:** normalisatie, bevestiging en volledigheidscontrole maken geen nul, standaardvaluta,
  afgeleide periode of som met een ontbrekend onderdeel; normalisatie leest decimaal uit de
  opgeslagen payload.
- **Bron:** MVP r117-118, r309; invarianten van `f2-7`, `f2-7-normalisatie`, `esef-import`,
  `f2-9-*`.
- **Code:** `evidence/normalization.py:47`, `:435-446` (een som alleen met alle onderdelen);
  `evidence/completeness.py:330-348` (een leveranciersnul is een probleem).
- **Bescherming:** `test_evidence_normalization.py`, `test_esef_normalization.py`,
  `test_evidence_volledigheid.py` (via `check.sh`); `test_esef_leidend_integration.py:125`.
- **Waargenomen:** klopt voor de onderzochte plekken; niet elke tak van `normalization.py`
  (836 regels) is gelezen.
- **Geverifieerd:** voldaan.
- **Testcommit:** `f21364f`, `4849737`.
- **Herbeoordeling bij wijziging van:** `project/aimm_mvp.md` (Minimale datadekking).
- **Laatst beoordeeld:** ronde 1, 12 november 2026.

### K7 — Alleen toevoegen

- **Zin:** leveringen, feiten, imports, kalender, handmatige waarnemingen, keuzes, intrekkingen
  en snapshots worden nooit gewijzigd of gewist. Uitzonderingen zijn alleen brontype en
  omschrijving van een document, het vervangen van de extractie, en het wissen van een document
  zonder verwijzing met zijn extractie, passages en herkomst.
- **Bron:** ARCHITECTURE r180-182, r219-241; invarianten van `f2-4`, `f2-8-brontype`,
  `f2-9-*`, `document-url`.
- **Code:** de enige `UPDATE`/`DELETE` staan op `evidence/adapters/postgres.py:1202`, `1236-1247`,
  `1354`, `1370`; rechten van `aimm_app` in `0005_evidence.py:136`, `0007:50`, `0009:24`,
  `0014:54`.
- **Bescherming:** `test_waarneming_integration.py:480`; `test_keuze_snapshot_integration.py:485`;
  `test_document_delete_integration.py:403`, `:438`; `test_document_url_integration.py:310`.
- **Waargenomen:** klopt.
- **Geverifieerd:** voldaan.
- **Testcommit:** `f21364f`, `4849737`.
- **Herbeoordeling bij wijziging van:** `backend/migrations/versions/*`.
- **Laatst beoordeeld:** ronde 1, 12 november 2026.

### K8 — Boekjaarkalender

- **Zin:** actueel is per soort en label de laatst vastgelegde periode. Vastleggen toetst de
  kalender ná het vastleggen (vorm van het label, duur, geen overlap, kwartaal binnen boekjaar,
  unieke EODHD-sleutel), onder een advisory lock per onderneming.
- **Bron:** ARCHITECTURE r219-223.
- **Code:** `evidence/api.py:675-728`, `:1740-1746`; `evidence/adapters/postgres.py:1474-1494`.
- **Bescherming:** `test_kalender_integration.py:141`, `:223`, `:241`, `:277`.
- **Waargenomen:** klopt. Andere datums onder hetzelfde label laten een keuze vervallen (K10,
  spec `evi-keuze-vervalt`); een waarneming verschuift niet mee.
- **Geverifieerd:** voldaan.
- **Testcommit:** `f21364f`, `4849737`.
- **Herbeoordeling bij wijziging van:** `ARCHITECTURE.md` (Evidence, kalender).
- **Laatst beoordeeld:** scan 1, 12 november 2026.

### K9 — Handmatige waarneming

- **Zin:** een waarneming heeft begrip, waarde, eenheid, valuta, reden, een periode uit de
  actuele kalender en een niet-ingetrokken document van dit effect met een bestaande positie.
  Het document blijft gedeeld vergrendeld tot de commit. Een correctie bewaart de betwiste
  bronwaarde die Evidence zelf leest; de bronwaarde blijft ongewijzigd.
- **Bron:** spec `f2-9-waarneming`; MVP r120-124; ARCHITECTURE r228-232.
- **Code:** `evidence/api.py:761-838`, `:1356-1458`; `application/use_cases.py:807-846`.
- **Bescherming:** `test_waarneming_integration.py:184`, `:258`, `:304`, `:348`, `:558`, `:617`,
  `:661`.
- **Waargenomen:** klopt; vrije tekst zonder NUL-controle, zie EVI-2026-02.
- **Geverifieerd:** voldaan.
- **Testcommit:** `f21364f`, `4849737`.
- **Herbeoordeling bij wijziging van:** `.ai/features/.archive/f2-9-waarneming/spec.md`.
- **Laatst beoordeeld:** ronde 1, 12 november 2026.

### K10 — Keuze

- **Zin:** `record_choice` is de enige plek van kiezen en kiest alleen een waarde uit de actuele
  bevestiging, met dezelfde gelezen invoer. Met oorsprong, bronpad en waarde bindt zij aan precies
  die getoonde bronwaarde. De laatste niet-ingetrokken keuze geldt; intrekken bewaart de keuze,
  en een herimport overschrijft haar niet. De actuele keuze is vervallen en telt niet als zij een
  ingetrokken waarneming kiest, of als de actuele kalender voor haar soort en label een ander
  einde, bij een stroom een ander begin, of geen periode heeft; een eerdere keuze neemt haar
  plaats niet in.
- **Bron:** ARCHITECTURE r236-241, r247-249; specs `f2-9-keuze-snapshot`,
  `f2-9-bevestiging-contract`, `evi-keuze-vervalt` r27-33; plan van aanpak F2.9; MVP r131-140;
  README r628-631.
- **Code:** `evidence/api.py:839-929`, `:1460-1508`, `:1594-1615`, `:1543-1550` (`_read` geeft
  de kalender mee); `evidence/completeness.py:678-707`, de vervalregel op `:697-705`.
- **Bescherming:** `test_keuze_snapshot_integration.py:175`, `:279`, `:299`, `:431` (stroom en
  stand, gelijke en andere datums); `test_bevestiging_http_integration.py:257`;
  `test_snapshot.py` (via `check.sh`).
- **Waargenomen:** klopt. De CLI kiest op oorsprong zonder getoonde waarde; een
  leverings- of filing-ID is per inhoud vast, dus dat is geen afwijking. De kalender komt uit
  dezelfde gelezen invoer als keuzes en bevestiging (`api.py:1543`, `:1550`).
- **Geverifieerd:** voldaan.
- **Testcommit:** `f21364f`, `4849737`.
- **Herbeoordeling bij wijziging van:** `.ai/features/.archive/f2-9-bevestiging-contract/spec.md`,
  `.ai/features/.archive/evi-keuze-vervalt/spec.md`, `backend/src/aimm/evidence/completeness.py`
  (`current_choices`).
- **Laatst beoordeeld:** scan 1, 12 november 2026.

### K11 — Snapshot

- **Zin:** een snapshot neemt per combinatie de actuele keuze, anders de automatisch bruikbare
  waarde (`esef-leidend-1`), met de volledigheidscontrole en de bronregel. Het verandert nooit;
  dezelfde inhoud geeft het bestaande snapshot, ook gelijktijdig. Een peildatum in de toekomst
  wordt geweigerd; een eerdere peildatum gebruikt de huidige bevestiging.
- **Bron:** ARCHITECTURE r236-241, r250-255, r256-269; specs `f2-9-keuze-snapshot`,
  `f2-9-dossier-snapshot` r63-65, `esef-leidend`.
- **Code:** `evidence/api.py:1617-1673`; `evidence/completeness.py:754-773`;
  `evidence/adapters/postgres.py:511-524`, `:1646-1675`; uniek `(company_id, fingerprint)` in
  `0015_choices_snapshots.py:82`.
- **Bescherming:** `test_keuze_snapshot_integration.py:337`, `:431`;
  `test_esef_leidend_integration.py:270`; `test_snapshot_http_integration.py:121`, `:204`.
- **Waargenomen:** klopt. Een vervallen keuze, ook bij een gecorrigeerde periode, komt er niet
  in (`completeness.py:761-765`); de automatische waarde van die combinatie wel (`:766-770`).
- **Geverifieerd:** voldaan, ook voor de situatie van EVI-2026-01 (`:431`).
- **Testcommit:** `f21364f`, `4849737`.
- **Herbeoordeling bij wijziging van:** `.ai/features/.archive/f2-9-keuze-snapshot/spec.md`,
  `.ai/features/.archive/esef-leidend/spec.md`, `backend/src/aimm/evidence/completeness.py`
  (`snapshot_values`, `current_choices`).
- **Laatst beoordeeld:** scan 1, 12 november 2026.

### K12 — Documenten toevoegen en wijzigen

- **Zin:** upload en "toevoegen vanaf URL" gebruiken dezelfde controle op type, grootte,
  bestandsnaam en brontype. Een document is uniek per aandeel en SHA-256; het bestand staat op
  zijn hash in de documentmap, buiten elke transactie weggeschreven, en de adapter weigert elke
  verwijzing buiten die map. Alleen brontype en omschrijving zijn te wijzigen.
- **Bron:** ARCHITECTURE r271-283, r308-318; README r776-794; plan van aanpak F2.4; specs
  `f2-4`, `f2-8-brontype`, `document-url`.
- **Code:** `evidence/api.py:997-1150`, `:1253-1315`; `evidence/adapters/files.py:36-95`;
  `evidence/adapters/postgres.py:1122-1152`; `application/use_cases.py:468-543`;
  uniek `(security_id, sha256)` in `0006_documents.py:40`.
- **Bescherming:** `test_documents_integration.py:87`, `:123`, `:158`, `:198`, `:229`, `:251`,
  `:282`, `:312`; `test_document_url_integration.py:141`, `:173`, `:241`; `verify-backup.sh`
  (documentvolume in de back-up).
- **Waargenomen:** klopt.
- **Geverifieerd:** voldaan.
- **Testcommit:** `f21364f`, `4849737`, `9659c55`.
- **Herbeoordeling bij wijziging van:** `README.md` (Documenten per aandeel),
  `.ai/features/.archive/document-url/spec.md`.
- **Laatst beoordeeld:** scan 1, 12 november 2026.

### K13 — Wissen of intrekken van een document

- **Zin:** verwijst een handmatige waarneming (ook een ingetrokken) naar een document, dan wordt
  het ingetrokken; anders wissen document, extractie, passages en herkomst in één transactie.
  Het bestand verdwijnt pas na de commit, buiten de transactie, onder het bestandsslot en alleen
  als geen document het nog gebruikt. Een verwijzing vanuit een notitie beschermt niet.
- **Bron:** MVP r153-162; ARCHITECTURE r232-235, r279-283; spec `f2-4-verwijderen`.
- **Code:** `application/use_cases.py:546-590`; `evidence/adapters/postgres.py:1216-1307`.
- **Bescherming:** `test_document_delete_integration.py:111` t/m `:438`;
  `test_waarneming_integration.py:418`, `:558`.
- **Waargenomen:** klopt. Keuzes en snapshots verwijzen via de waarneming, die de controle wel
  ziet.
- **Geverifieerd:** voldaan.
- **Testcommit:** `f21364f`, `4849737`.
- **Herbeoordeling bij wijziging van:** `project/aimm_mvp.md` (Documentinhoud).
- **Laatst beoordeeld:** scan 1, 12 november 2026.

### K14 — Tekstextractie en zoeken

- **Zin:** de tekst is afgeleid en altijd opnieuw te maken. `pdftotext` draait alleen in
  `adapters/pdf_text.py`, zonder shell en met tijd-, geheugen- en uitvoerlimiet, buiten een
  transactie. Alleen de laatst gestarte run schrijft, in één transactie; lege tekst telt niet
  als gelezen. Zoeken leest alleen passages van extracties `gereed` bij dit aandeel.
- **Bron:** ARCHITECTURE r285-306; techstack r353-375; plan van aanpak F2.8; specs
  `f2-8-tekstextractie`, `f2-8-zoeken`.
- **Code:** `evidence/adapters/pdf_text.py:39-121`; `evidence/api.py:1167-1225`, `:1683-1734`;
  `evidence/adapters/postgres.py:1309-1380`; `application/use_cases.py:628-698`.
- **Bescherming:** `test_document_text_integration.py:116` t/m `:520`;
  `test_passage_search_integration.py:89` t/m `:334`.
- **Waargenomen:** klopt; wat een herextractie betekent voor een opgeslagen vindplaats, zie
  EVI-2026-03.
- **Geverifieerd:** voldaan.
- **Testcommit:** `f21364f`, `4849737`.
- **Herbeoordeling bij wijziging van:** `project/aimm_techstack.md` (Tekst uit bronbestanden).
- **Laatst beoordeeld:** ronde 1, 12 november 2026.

### K15 — Toegang en foutvertaling van de Evidence-routes

- **Zin:** elke Evidence-route onder `/api/v1/securities/{security_id}` vraagt ontgrendeling en
  controleert het effect via Securities. Een weigering van Evidence wordt `422`, een onbekend
  effect, document of snapshot `404`, ongeldige invoer nooit `500`. CLI-fouten geven een
  niet-nul exitstatus.
- **Bron:** codestandaard r104-107; implementatieplan §6; ARCHITECTURE r242-255.
- **Code:** `application/http.py:1402-1403`, `1589-1590`, `1661-1662`, `1711-1712`, `1742-1743`,
  `1859-1860` (`access.require`); vertaling op `http.py:1473-1560`, `1680-1731`, `1810`, `1848`,
  `1906-1918`.
- **Bescherming:** `test_bevestiging_http_integration.py:178`, `:216`;
  `test_snapshot_http_integration.py:221`; `test_passage_search_integration.py:311`, `:334`;
  `test_document_url_integration.py:241`; `test_document_delete_integration.py:151`.
- **Waargenomen:** wijkt af voor vrije tekst met een NUL-teken; zie EVI-2026-02.
- **Geverifieerd:** voldaan voor toegang, 404 en 422; het NUL-geval heeft geen test.
- **Testcommit:** `f21364f`, `4849737`.
- **Herbeoordeling bij wijziging van:** `backend/src/aimm/application/http.py`,
  `.claude/rules/coding-standards.md` (Referentiepatroon).
- **Laatst beoordeeld:** scan 1, 12 november 2026.

## Bevindingen

| ID | Klasse | Locatie | Bron | Last of risico | Zekerheid |
|---|---|---|---|---|---|
| EVI-2026-01 | Gedrag zonder bron | Op `d90df5f`, vóór het herstel: `backend/src/aimm/evidence/api.py:700-702` (zelfde label vervangt de periode); `evidence/adapters/postgres.py:1483-1494`; `evidence/contracts.py:1163-1170` (sleutel van een keuze bevat de oude datums); `evidence/completeness.py:688-691` en `:748-752` (het snapshot neemt elke actuele keuze op, ook zonder bevestiging); `evidence/api.py:1376`, `:1483` (kalender gelezen zonder `lock_calendar`) | Spec `f2-9-keuze-snapshot` r47-48 (de keuze bewaart label, soort, begin en einde "zoals in de kalender op het moment van kiezen"); ARCHITECTURE r220-221 (actueel is de laatst vastgelegde periode per soort en label). Geen bron zegt wat er met een keuze gebeurt als haar periode wordt vervangen | Wordt een boekjaar of kwartaal opnieuw vastgelegd met andere datums (bijvoorbeeld een 52/53-wekenjaar), dan blijft een keuze op de oude datums actueel. Elk nieuw snapshot neemt haar op. Een nieuwe keuze of automatische waarde voor de nieuwe datums krijgt een eigen sleutel, zodat het snapshot twee waarden voor hetzelfde begrip en label kan bevatten. Dat raakt het risico "stille rekenfouten" uit Proportioneel testen. Geen test dekt het. | [ZEKER] voor het codepad; [TE VERIFIËREN] wat de volledigheidscontrole met twee waarden doet, en of `aimm-dev` zulke keuzes bevat |
| EVI-2026-02 | Functionele fout | `backend/src/aimm/evidence/api.py:766` (reden waarneming), `:1443` en `:1600` (reden intrekken), `:1478` (reden keuze), `:683` (bron kalenderperiode); `application/http.py:621-649`; `http.py:1036` (alleen `OperationalError` wordt 503) | Codestandaard r104-107: ongeldige invoer wordt `422`. Dezelfde module weigert een NUL-teken wel in de omschrijving (`api.py:1054`) en de zoekterm (`api.py:535`) | Een NUL-teken in deze vrije tekst bereikt de database. PostgreSQL weigert dat; de HTTP-route geeft dan `500` in plaats van `422` met reden, de CLI een traceback. Er wordt niets opgeslagen; laag risico. | [ZEKER] voor de code; [TE VERIFIËREN] de feitelijke 500 (niet uitgevoerd) |
| EVI-2026-03 | Tegenstrijdige betekenis | `backend/src/aimm/evidence/api.py:1408-1428` (een waarneming bewaart document, bestandsnaam en positie, geen tekst of extractierevisie); `evidence/adapters/postgres.py:1353-1356` (herextractie vervangt de passages) | Techstack r364-365: "Bij herextractie veranderen broncitaten in blijvende vastleggingen niet stilzwijgend: behoud de gebruikte tekst en extractierevisie." Spec `f2-9-waarneming` r47: de vindplaats is document plus positie | Voor een PDF is de positie de fysieke pagina en dus stabiel. Bij een tekst- of HTML-document kan een nieuwe extractorversie de passages anders nummeren; de vindplaats van een waarneming wijst dan naar andere tekst. De waarde zelf verandert niet. Laag risico. | [TE VERIFIËREN]: of een vindplaats een "broncitaat" is, is niet gedefinieerd |
| EVI-2026-04 | Verouderde documentatie | `ARCHITECTURE.md:200-201` | ARCHITECTURE r162-165 (Securities, na SEC-2026-01); README r442-445; spec `sec-identifier-per-effect` | De Evidence-sectie zegt nog dat "een rijvergrendeling op die notering" het bij één geldige identifier per bron houdt. Sinds run 126 geldt de regel per effect en vergrendelt toevoegen het effect. Een lezer vindt twee regels. | [ZEKER] |

Notities zonder bevinding (geen bron, of een risico buiten Proportioneel testen):

- Handmatige waarnemingen hebben geen uniciteit; een dubbele invoer geeft twee gelijke
  waarnemingen. Gelijke documentwaarden geven geen conflict.
- De herkomst-URL wordt niet genormaliseerd: hoofdletters in schema of host geven een tweede
  herkomstregel (`0014_document_url.py:50`).
- De HTTP-laag telt de 200 tekens van de omschrijving vóór het trimmen
  (`application/http.py:413`), Evidence erna (`evidence/api.py:1052`).
- De CLI accepteert een positie boven 2.147.483.647; dat eindigt met een niet-nul exitstatus.
- Een ESEF-levering van een andere onderneming wordt als mislukte import bewaard; de techstack
  (r165-166) staat dat toe.
- Een tweede upload van hetzelfde bestand negeert nieuw brontype en nieuwe naam; README r780-781
  legt dat vast.
- Scan 1: de herbeoordelingspaden van K10 en K11 noemden alleen specs. De codewijziging van
  looprun 127 zou hun herbeoordeling daardoor niet hebben gestart; beide zijn toch beoordeeld en
  hebben nu ook `evidence/completeness.py` als pad.
- Scan 1: een keuze vervalt door vergelijking met de actuele kalender. Wordt een periode later
  weer met de oorspronkelijke datums vastgelegd, dan geldt de keuze opnieuw. Dat volgt uit de
  regel in `evi-keuze-vervalt` r27-29; de test dekt alleen gelijke datums zonder tussenstap.
- Scan 1: `verify-f2.6.sh` is voor K3 en K4 historisch (zie Hergebruikt bewijs). De gewijzigde
  regels van `evidence/api.py` (`:1543-1550`) lezen alleen uit de database; het netwerkverbod
  houdt bescherming via `test_evidence_integration.py:175`. Geen risico uit Proportioneel testen.

### Beoordeling

| ID | Oordeel | Reden |
|---|---|---|
| EVI-2026-01 | Gedeeltelijk geldig; risico lager | Op `d90df5f` klopt het codepad (`api.py:700-702`, `contracts.py:1163-1170`, `completeness.py:748-752`). Maar `check_completeness` keurt een afwijkende periode af (`completeness.py:382-386`, getest in `test_evidence_volledigheid.py:224`); een verouderde stroomkeuze wordt dus `ongeldig` of verliest van de nieuwe waarde, en het overzicht markeert haar. Stil blijft alleen een standkeuze op de oude einddatum, als extra waarde in `values` die nu niemand leest. Geen stille rekenfout zolang niets `values` gebruikt. Gemiste bron: [F2.9 waarneming](../../.ai/features/.archive/f2-9-waarneming/spec.md) r51-53 (een waarneming verschuift niet mee met een gecorrigeerde periode); voor keuzes zwijgt de bron. |
| EVI-2026-02 | Gedeeltelijk geldig; alleen HTTP | De `500` via HTTP klopt voor de vier redenvelden (`application/http.py:627`, `640`, `649`; middleware `973-976`). Het CLI-pad kan niet optreden: argv kan op Linux geen NUL-teken bevatten en de CLI leest geen stdin of bestand; de kalenderbron is alleen via de CLI bereikbaar. |
| EVI-2026-03 | Geldig | Bevestigd (`api.py:1408-1428`, `adapters/postgres.py:1353-1356`). Gemiste bronnen voor het besluit: techstack r360 (stabiele passageverwijzingen binnen de bronrevisie) en r366-368 (notities volgen de actuele extractie op document en positie). |
| EVI-2026-04 | Geldig | `ARCHITECTURE.md:200-201` noemt een vergrendeling per notering; de code vergrendelt sinds looprun 126 het effect (`securities/api.py:160`). Gevolg van het herstel van SEC-2026-01. |

## Herstelpakket

Eén pakket, in te voeren als spec in de gewone cyclus. Er is geen refactor: geen bevinding is
een structurele afwijking.

**Besluit Erwin, 12 november 2026:** optie A. Een keuze waarvan de periode niet meer gelijk
is aan de actuele kalenderperiode met dezelfde soort en hetzelfde label, is vervallen.
Uitwerking: [spec](../../.ai/features/.archive/evi-keuze-vervalt/spec.md); die vervangt punt 2 hieronder.

**Gegevenscontrole na de release (Erwin).** Geen acceptatie van de bouw, maar een aparte taak
in de todo. Ze toont welke keuzes op `aimm-dev` na de release vervallen zijn.

- **Criterium:** op `aimm-dev` is geen niet-ingetrokken keuze gebonden aan een periode die niet
  meer in de actuele kalender staat.
- **Toets:** deze alleen-lezen query, direct na de release.
- **Beslisregel:** geen rijen: voldaan. Wel rijen: kies voor die combinaties opnieuw; de
  bevestiging toont ze als vervallen.

```sql
WITH huidig AS (
  SELECT DISTINCT ON (company_id, kind, label) company_id, kind, label, start_date, end_date
  FROM evidence.fiscal_periods
  ORDER BY company_id, kind, label, recorded_at DESC
)
SELECT c.company_id, c.concept, c.period_kind, c.period_label, count(*) AS keuzes
FROM evidence.choices c
LEFT JOIN evidence.choice_withdrawals w ON w.choice_id = c.id
LEFT JOIN huidig p ON p.company_id = c.company_id AND p.kind = c.period_kind
  AND p.label = c.period_label
WHERE w.choice_id IS NULL
  AND (p.label IS NULL OR p.end_date <> c.period_end
       OR (c.period_start IS NOT NULL AND p.start_date <> c.period_start))
GROUP BY c.company_id, c.concept, c.period_kind, c.period_label;
```

**Uitkomst, 12 november 2026: voldaan.** Op verzoek van Erwin door Claude Code uitgevoerd in
`aimm-dev-db-1`, na de deploy van `4849737`, in een alleen-lezen transactie
(`default_transaction_read_only = on`). De query gaf 0 rijen. Ter context: `aimm-dev` had op
die datum nog geen keuzes en geen kalenderregels; de controle is dus voldaan zonder dat er iets
te vervallen viel.

**Uitvoering en bewijs EVI-2026-01.** Gebouwd in looprun 127; zie het
[verslag met runspoor](../../.ai/features/.archive/evi-keuze-vervalt/implementation/report.md).

- **Code:** `f21364f` (`current_choices` krijgt de kalender en laat een keuze op een
  gecorrigeerde periode vervallen). Release `633b367` na bijwerken met de release van run 128;
  merge `4849737`.
- **Controles:** `sh scripts/check.sh` en `docker compose run --build --rm test` groen (exit 0)
  op inhoud `c8ab4028ac7c`, en opnieuw groen op het mergeresultaat met `main`.
- **Review:** Codex (`gpt-6.1-sol`), ronde 1 PASS met score 10, geen bevindingen.
- **Acceptatie:** AKKOORD, alle zeven stappen zoals verwacht. Erwin accepteerde de release op
  12 november 2026, 19:20.
- **Release:** `artifacts/release-20261112T182311Z.log`: `aimm-dev` draait op `4849737`, met
  back-up vooraf.

**1. Besluit over EVI-2026-01 (Erwin).** Het gaat om de domeinbetekenis van een keuze na een
kalendercorrectie. Aanbeveling: A.

- **A.** Een keuze waarvan de periode niet meer gelijk is aan de actuele kalenderperiode met
  dezelfde soort en hetzelfde label, is **vervallen**, zoals een keuze voor een ingetrokken
  waarneming. Zij telt niet in een snapshot en de bevestiging toont haar als vervallen. Geen
  migratie; het begrip bestaat al.
- **B.** Weiger het vervangen van een periode zolang er een actieve keuze of waarneming op staat.
- **C.** Accepteer het huidige gedrag en leg het vast.

**2. Bugfix bij keuze A (EVI-2026-01).**

- **Probleem en ingreep:** `current_choices` (`completeness.py:678-694` op `d90df5f`) kent de kalender niet.
  Geef de actuele kalender mee en markeer een keuze als vervallen als haar soort, label en
  datums niet bij de actuele periode passen.
- **Verdwijnt:** een keuze op oude datums in een nieuw snapshot. **Anders:** de bevestiging toont
  zo'n keuze als vervallen. **Blijft:** opgeslagen keuzes en oude snapshots (alleen toevoegen),
  de bindingsregel en de vingerafdruk van ongewijzigde invoer.
- **Geraakte consumenten:** `Evidence.confirmation`, `record_choice` en `make_snapshot`, en via
  hen `GET /confirmation`, `POST /snapshots` en de CLI `aimm bevestiging` en `aimm snapshot`. Het
  pad via de UI (dossier, Bevestiging en Snapshots) loopt over dezelfde HTTP-routes en is daarmee
  gedekt.
- **Label:** bugfix (een keuze telt niet meer in een snapshot).
- **Acceptatie:** één integratietest in `test_keuze_snapshot_integration.py`: kies voor boekjaar
  2025, leg 2025 opnieuw vast met andere datums, maak een snapshot. Verwacht: geen waarde met de
  oude datums, en `GET /confirmation` toont de keuze als vervallen. Bestaande tests van K10 en K11
  blijven groen.

**3. Bugfix EVI-2026-02.**

- **Probleem en ingreep:** weiger een NUL-teken in elke vrije tekst van Evidence op één plek in
  `api.py`, met dezelfde melding als bij de omschrijving.
- **Verdwijnt:** de 500 bij een NUL-teken. **Blijft:** alle andere validatie en de opslag.
- **Geraakte consumenten:** `POST /observations`, `POST /observations/{id}/withdrawal`,
  `POST /choices` en `POST /choices/{id}/withdrawal`, via `evidence/api.py`. De CLI is niet
  geraakt: argv kan geen NUL-teken bevatten (zie Beoordeling).
- **Label:** bugfix.
- **Acceptatie:** één geval per veld in de bestaande weigeringstests van waarneming en keuze;
  verwacht `InvalidObservationError` of `InvalidChoiceError` zonder opslag, via HTTP `422`.

**4. Besluit en documentherstel EVI-2026-03 (Erwin).** Aanbeveling: verduidelijk in de techstack
dat een vindplaats (document en positie) geen broncitaat is, en dat een blijvend broncitaat pas
met fase 5 tekst en extractierevisie bewaart. Kiest Erwin anders, dan volgt een eigen spec.

**5. Documentherstel EVI-2026-04.** Pas `ARCHITECTURE.md:200-201` aan op de regel per effect, of
verwijs naar de Securities-sectie. Alleen Markdown.

**Gegevenscontrole na de release van punt 2 (Erwin).** Geen acceptatie van de bouw, maar een
aparte todo-regel; ze toetst bestaande gegevens op `aimm-dev`, niet de code.

- **Criterium:** geen niet-ingetrokken keuze heeft andere datums dan de actuele kalenderperiode
  met dezelfde soort en hetzelfde label.
- **Toets:** deze alleen-lezen query.
- **Beslisregel:** geen rijen: voldaan. Wel rijen: die keuzes tellen na de release als vervallen;
  de eigenaar kiest per onderneming opnieuw.

```sql
SELECT c.id, c.company_id, c.concept, c.period_kind, c.period_label
FROM evidence.choices c
LEFT JOIN evidence.choice_withdrawals w ON w.choice_id = c.id
JOIN LATERAL (
    SELECT f.start_date, f.end_date
    FROM evidence.fiscal_periods f
    WHERE f.company_id = c.company_id AND f.kind = c.period_kind AND f.label = c.period_label
    ORDER BY f.recorded_at DESC
    LIMIT 1
) cur ON true
WHERE w.choice_id IS NULL
  AND (cur.end_date <> c.period_end
       OR (c.period_start IS NOT NULL AND cur.start_date <> c.period_start));
```

## Open punten

Op 12 november 2026 opgenomen in de [todo](../aimm_todo.md): EVI-2026-01 in fase 2, buiten de
nummering en vóór opdracht 4; de andere punten onder Nice-to-have.

| ID | Trigger voor heroverweging | Voorgestelde todo-regel |
|---|---|---|
| EVI-2026-01 | Opgelost op 12 november 2026 in looprun 127 (merge `4849737`); gegevenscontrole op `aimm-dev` voldaan | Afgevinkt. |
| EVI-2026-02 | Bij de volgende wijziging aan de validatie in `evidence/api.py` | `- [ ] Weiger een NUL-teken in alle vrije tekst van Evidence met 422 (EVI-2026-02).` (Nice-to-have) |
| EVI-2026-03 | Bij de specificatie van fase 5 (broncitaten), of bij een nieuwe versie van extractor `aimm-html` of de tekstsplitsing | `- [ ] Bepaal of een vindplaats van een handmatige waarneming een broncitaat is en pas techstack of waarneming daarop aan (EVI-2026-03).` (Nice-to-have) |
| EVI-2026-04 | Bij de volgende wijziging aan `ARCHITECTURE.md` | `- [ ] Werk de identifierregel in ARCHITECTURE.md (Evidence, rapportagebron) bij naar één per effect (EVI-2026-04).` (Nice-to-have) |

Scan 1 (12 november 2026): geen trigger is afgegaan.

- **EVI-2026-02:** `evidence/api.py` is gewijzigd, maar alleen in `_read` (`:1543-1550`), niet in
  de validatie. Het defect bestaat nog: `:766`, `:1443`, `:1478`, `:1600` en `:683` weigeren geen
  NUL-teken; de code is daar gelijk aan `d90df5f`.
- **EVI-2026-03:** geen nieuwe spec onder `.ai/features/` (nog `f2-1-twee-aandelen`,
  `f2-2-notities-ontwerp`, `f2-3-zoeken-notities`) en geen wijziging aan `evidence/html_text.py`
  of `evidence/adapters/`.
- **EVI-2026-04:** `ARCHITECTURE.md` is niet gewijzigd; r200-201 noemt nog de rijvergrendeling
  op de notering, de code vergrendelt het effect (`securities/api.py:160`).

## Niet onderzocht

- Geen test, build of container gedraaid; `aimm-dev` niet bekeken. Of daar keuzes bestaan die
  EVI-2026-01 raken, is onbekend.
- De oorspronkelijke logs van het hergebruikte bewijs: die stonden in opgeruimde worktrees. Alleen
  de samenvattingen in de verslagen zijn gelezen.
- De volledige inhoud van `normalization.py` (mappingtabellen per taxonomie), `catalog.py`
  (begrippen) en de matrix van `completeness.confirm`: alleen gelezen voor K6, K10 en K11. De
  inhoudelijke juistheid van mapping en catalogus hoort bij de canonical-validatie.
- `adapters/eodhd.py`, `adapters/esef.py` en `adapters/web.py` op protocolniveau (endpoints,
  parsing, adresbeveiliging); alleen hun plek als poort en hun aanroepers.
- De frontend en de live verify-scripts (`verify-*-live.sh`).
- Prestaties van lezen (`_read` leest bij elke bevestiging alle ESEF-leveringen opnieuw) en de
  lockkey van de kalender op 4 bytes van het UUID (alleen extra wachten bij een botsing).
- `artifacts/`, bewust niet gelezen.
- Scan 1: K1–K7, K9 en K14 zijn niet opnieuw beoordeeld; hun herbeoordelingspaden zijn
  ongewijzigd. Hun regelverwijzingen zijn wel naar de bronversie verschoven.
- Scan 1: de wijziging `frontend/src/components/backups-view.tsx` (looprun 128) valt buiten deze
  scope. De weergave van een vervallen keuze in het dossier is alleen bewezen door stap 7 van de
  acceptatie van looprun 127; de HTTP-test van `expired` (`test_bevestiging_http_integration.py:378`)
  gebruikt een ingetrokken waarneming.
- Scan 1: welke commando's PromptManager op het mergeresultaat draaide (runspoor r30), en of de
  bouwer van looprun 127 verify-scripts draaide.

## Meting

- **Start:** 12 november 2026, 18:03 (CET), volgens `date` bij de startcontrole.
- **Einde:** 12 november 2026, 18:12 (CET), volgens `date` bij de slotcontrole.
- **Omvang van dit bestand:** 463 regels, ongeveer 32,1 kB, gemeten vóór het invullen van deze
  meting.
- **Beoordeling:** 12 november 2026; tijd niet apart gemeten. Een aparte Claude Code-toetsing
  bereidde haar voor.
- **Scan 1:** start 12 november 2026, 19:32 (CET), einde 19:38 (CET), volgens `date`. Omvang
  na de scan: 622 regels, ongeveer 45,6 kB, gemeten vóór het invullen van deze regel.
