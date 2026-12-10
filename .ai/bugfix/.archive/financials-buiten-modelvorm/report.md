# Banken en verzekeraars buiten de modelvorm

**Status:** open
**Methode met bron:** de eerste modelvorm ondersteunt gewone niet-financiële ondernemingen; banken en verzekeraars
vallen erbuiten, en een berekening buiten de ondersteunde modelvorm krijgt een duidelijke beperking
([MVP, Eén financieel contract](../../../../project/aimm_mvp.md#één-financieel-contract)). Herkenning volgt de
GICS-indeling (MSCI en S&P Dow Jones Indices, *Global Industry Classification Standard*, herziening 2023):
industriegroepen **Banks** (4010) en **Insurance** (4030) binnen Financials. Financial Services (4020, onder meer
betaalverwerkers en vermogensbeheerders) blijft binnen de modelvorm.
**Doel:** een bank of verzekeraar staat niet als "data incompleet" met open punten die geen document kan vullen,
maar als aandeel buiten de modelvorm, met die beperking zichtbaar tot in de analyse.
**Vereiste kwaliteit:** de [principes](../../../../CLAUDE.md#principes); geen poort: import, Bevestiging, snapshot en
analyse lopen door. Bestaande mechanismen: de lokale EODHD-fundamentals (`General`, zoals
`market_company_context` in `evidence/api.py` al leest), de verplichting uit `analytics/leesbehoefte.py` via
`obligations` in Evidence, het snapshot en de aanbevelingsprompt. Geen tweede bron, geen nieuw scherm.
**Vastgelegd:** 9 december 2026, na NN Group (besluit Erwin: "A").

## Symptoom

NN Group NV (NL0010773842, XAMS NN), aimm-dev 9 december 2026: Inrichten staat op stap 3 met "6 waarden vragen
een keuze of een waarneming"; Bevestiging boekjaar 2025 "Nodig: 13 van 19 tellen". Ontbrekend:
aandelengebaseerde beloning, leasebetalingen, kortlopende beleggingen, voorraden, schulden aan leveranciers (de
meeste "Geen waarde in jaarverslag 2025"); capex telt niet. Documenten lezen vult ze niet. Daarnaast rekent het
model met een operationele kasstroom van −2.346 mln en een mutatie werkkapitaal van −5.799 mln, die bij een
verzekeraar geen bedrijfskasstroom zijn.

## Oorzaak

De verplichting (`LEESBEHOEFTE`, `verplicht=True`) is één lijst voor elk aandeel, gemaakt voor de balans en
kasstroom van een niet-financiële onderneming. Niets in AIMM herkent een bank of verzekeraar, dus begrippen die
daar niet bestaan worden open punten en het model rekent zonder beperking door.

## Gewenst gedrag

1. **Herkenning.** Evidence leest `General.GicGroup` uit de laatst geslaagde EODHD-fundamentalsimport van de
   notering. Is die `Banks` of `Insurance`, dan valt het aandeel buiten de modelvorm, met reden
   "{Bank|Verzekeraar} (GICS {GicGroup}): het rekenmodel is gemaakt voor niet-financiële ondernemingen." Zonder
   import of zonder `GicGroup` blijft het aandeel binnen de modelvorm, zoals nu.
2. **Bevestiging, Inrichten en snapshot.** Buiten de modelvorm is geen begrip verplicht, ook niet in de
   volledigheidscontrole van het snapshot (dezelfde `obligations`, `evidence/api.py` r. 3025 en 3591): de regels
   staan onder Aanvullend, niets vraagt aandacht omdat het ontbreekt, en stap 3 is klaar zodra een waarde telt. Bevestiging en stap 3 van
   Inrichten tonen de reden ([design.md](design.md)). Waarden worden gewoon geïmporteerd, gekozen en geteld.
3. **Snapshot en analyse.** Het snapshot legt de reden vast bij het maken (zoals `p0_shares_reason`). Analyse toont
   haar boven het advies; de aanbevelingsprompt krijgt haar als feit en benoemt de beperking in het oordeel.
4. **Wat Erwin ziet.** Bij NN Group melden Bevestiging en Inrichten "Verzekeraar (GICS Insurance) …".
   Bevestiging telt 0 open punten, de tab heeft geen teller en Inrichten staat op stap 4.

## Acceptatie

- `sh scripts/check.sh` slaagt, net als de integratietests die `sh scripts/verify-select.sh main` noemt.
- Eenheidstest herkenning: `GicGroup` `Insurance` en `Banks` geven buiten de modelvorm met reden; `Financial
  Services` en een ontbrekende `General` geven binnen.
- Eenheidstest Bevestiging: hetzelfde overzicht met een ontbrekende `voorraden` op het laatste jaareinde heeft
  binnen de modelvorm `attention` "geen bruikbare waarde" en buiten de modelvorm `attention` None.
- Eenheidstest: de aanbevelingsprompt bevat de reden uit het snapshot.

`sh scripts/verify-financials-buiten-modelvorm-live.sh --acceptatie` maakt NN Group aan (NN.AS, NL0010773842,
XAMS, EUR), stelt de rapportage-identiteit vast en importeert EODHD en ESEF. Het toetst of de Bevestiging-API de
reden met "Insurance" geeft zonder `attention` voor ontbrekende waarden en of een nieuw snapshot de reden bevat en geen ontbrekende waarde als verplicht tekort noemt.
Erwin controleert punt 4. Na analyse van dat snapshot ziet hij de beperking boven het advies in **Analyse**.

## Beschermde invarianten

- Voor een aandeel binnen de modelvorm (ASML, Ahold, Apple) veranderen verplichting, open punten, snapshots en
  modeluitkomsten niet; opgeslagen snapshots en runs blijven gelijk.

## Buiten deze opdracht

- Een analysemodel voor banken of verzekeraars (solvabiliteit, kapitaalgeneratie, dividendcapaciteit).
- Ontbrekende Q1- en Q3-documenten van NN Group (NN publiceert daar alleen korte trading updates).

## Reparatie

**Oorzaak.** Evidence gaf elk aandeel dezelfde `obligations` uit de leesbehoefte, zowel in het overzicht
van Bevestiging (`Evidence._state`) als in de volledigheidscontrole van het snapshot (`make_snapshot`).
Niets las de GICS-industriegroep, dus een bank of verzekeraar kreeg verplichte regels die geen document
kan vullen.

**Wijziging.**
- `evidence/api.py`: `model_scope_reason(fundamentals)` leest `General.GicGroup`; `Banks` en
  `Insurance` geven de reden uit het rapport, al het andere None. `_read` leest haar uit de laatst
  geslaagde fundamentalsimport (`_Inputs.out_of_scope`). `_obligations_for` geeft buiten de modelvorm
  een lege verplichting, in Bevestiging en in het snapshot; binnen de modelvorm blijft alles gelijk.
- De reden staat op `ConfirmationOverview.model_scope_reason` en in de Bevestiging-API, op
  `Snapshot.model_scope_reason`, alleen bij een reden opgeslagen in `completeness` (zoals
  `p0_shares_reason`). Daardoor blijven vingerafdruk en opslag van snapshots binnen de modelvorm gelijk.
  De snapshot-API en `Analyse.modelvorm_reden` lezen haar uit het snapshot.
- De aanbevelingsopdracht leest de reden uit het snapshot van de run en geeft haar als feit `B` aan de
  prompt, met de opdracht de beperking in these en tegenbewijs te benoemen. Runs veranderen niet.
- Frontend volgens [design.md](design.md): de notitie in Bevestiging, de sectie "Nodig" verdwijnt zonder
  verplichte regel, stap 3 van Inrichten zegt "· buiten de modelvorm" met de reden, en Analyse toont
  "Beperking: …" boven het advies. OpenAPI-typen zijn opnieuw gegenereerd.
- `scripts/verify-financials-buiten-modelvorm-live.sh` maakt NN Group aan en toetst Bevestiging en een
  nieuw snapshot.

**Bewijs.** `backend/tests/test_modelvorm.py` toetst de herkenning (Insurance en Banks buiten, Financial
Services en een ontbrekende `General` binnen). Het toetst ook dat Evidence op dezelfde EODHD-levering
zonder `voorraden` op 2025-12-31 binnen de modelvorm `attention` "geen bruikbare waarde" geeft, en buiten
de modelvorm None. In dat geval draagt het snapshot de reden en heeft het geen verplicht tekort voor
`voorraden`. Met `_obligations_for` teruggezet op de oude verplichting faalt het geval Insurance.
`test_aanbevelingsopdracht.py::test_adviesbeurt_krijgt_de_beperking_uit_het_snapshot` toetst dat de
prompt de reden uit het snapshot bevat, en zonder reden geen `B`. `sh scripts/check.sh main` slaagde
(exit 0, 492 unit-tests). De integratietests die `sh scripts/verify-select.sh main` noemt,
slaagden (112 passed). `verify-invoerbehoud.sh` en het live-script zijn niet gedraaid.

### Herstel R1-F1, R1-F3, R1-F4 en R1-F5

- **R1-F1 (regel: buiten de modelvorm vraagt niets aandacht omdat het ontbreekt).** `row_waits` leidt
  wachtmeldingen af uit `open_requirements`, dus uit de catalogus en niet uit de verplichting. Daardoor bleef
  een ontbrekende waarde buiten de modelvorm een wachtmelding houden (`niet_gezocht`, `geen_waarde`), en de
  frontend toont zulke regels onder Aandacht nodig. `Evidence.row_waits` krijgt nu het overzicht en geeft
  buiten de modelvorm geen wachtmelding (`evidence/api.py`; de aanroep in `use_cases.confirmation` geeft
  `state.overview` door). Binnen de modelvorm blijft het gedrag gelijk. Dit geldt voor alle soorten
  wachtmelding. Het zoeken en lezen van documenten verandert niet. Bewijs: de bestaande test in
  `test_modelvorm.py` toetst nu ook dat de ontbrekende `voorraden` 2025 binnen de modelvorm een
  wachtmelding heeft en erbuiten niet. Met de nieuwe voorwaarde uitgeschakeld faalt het geval Insurance.
- **R1-F5 (regel: de proef importeert ESEF).** Het live-script eist nu minstens één ESEF-jaarverslag zonder
  fout met een niet-mislukte importregel. Het eist ook een ESEF-waarde in Bevestiging, in plaats van alleen
  een leeg `message`.
- **R1-F4 (regel: Erwin analyseert het snapshot en ziet de beperking).** Het live-script draait de stap
  Marktgegevens (`/marktimports`, met Claude, zoals `verify-valuta-live.sh`). Het eist dat het
  proefsnapshot alle marktbegrippen uit `MARKET_CONCEPTS` bevat. Met `--acceptatie` blijft Claude in de API
  aan voor de analyse van de eigenaar; alleen de EODHD-sleutel gaat dicht.
- **R1-F3 (regel: Erwin ziet Inrichten op stap 4).** Het live-script verwijdert het proefsnapshot na de
  toets en controleert dat er geen snapshot over is. Inrichten staat dan op stap 4. Erwin maakt daar zelf het
  snapshot dat hij analyseert; de marktwaarden blijven als waarnemingen staan. De aanwijzingen van het script
  noemen die volgorde. Het script toetst ook dat Bevestiging geen wachtmelding meer heeft.

Het live-script is niet gedraaid; de Python-code erin compileert en `sh -n` slaagt. `sh scripts/check.sh main`
slaagde (exit 0, 492 unit-tests), net als `test_bevestiging_http_integration.py` en
`test_keuze_snapshot_integration.py` (3 passed).

### Herstel R2-F1

- **Regel:** Erwin moet op de proefdata een snapshot van NN Group kunnen analyseren (Acceptatie: "Na analyse
  van dat snapshot ziet hij de beperking boven het advies"); daarvoor moet het snapshot alle vier marktbegrippen
  hebben (`eerste_analyse.py`).
- **Oorzaak:** de proef liet de stap Marktgegevens de marktbegrippen zoeken. Dat is een live AI-zoekbeurt, en
  die leverde in de acceptatieomgeving geen bron voor risicovrije rente, aandelenrisicopremie en sectorbèta
  (status "deels mislukt"). Het rapport vraagt geen marktimport; de beperking buiten de modelvorm raakt de
  marktstap niet.
- **Wijziging:** het live-script legt de vier marktbegrippen vast met het bestaande mechanisme van aangeleverde
  bronnotities: een tekstdocument en een waarneming per begrip, zoals `scripts/marktbegrippen-proef.py` in de
  Ahold-keten. Rente (ECB, 19 november 2026), aandelenrisicopremie (Damodaran, 1 november 2026) en wettelijk
  tarief (Ministerie van Financiën, 17 december 2025) komen uit `backend/tests/fixtures/market-observations.json`.
  Ze passen bij NN: EUR, vestigingsland Nederland, binnen de maximale ouderdom. De sectorbèta komt uit dezelfde
  Damodaran-editie als die in de fixture, maar uit de rij voor een levensverzekeraar. `betaEurope.xls`, blad
  Industry Averages, rij Insurance (Life), kolom Unlevered beta geeft 0,4758; de waarde wordt 0,48 zonder
  kascorrectie (kasgecorrigeerd 0,649). Ter controle geeft de rij Retail (Grocery and Food) in hetzelfde bestand
  0,6999, gelijk aan de 0,70 van de fixture.
- **Gevolg:** de proef toetst daarna, zoals eerder, dat het snapshot alle marktbegrippen bevat, en verwijdert
  het. De Claude-sleutel is alleen nog nodig met `--acceptatie`, voor de analyse van de eigenaar.
- **Bewijs:** `sh -n` slaagt, de Python-code compileert en `sh scripts/check.sh main` slaagt. De vastlegging
  via document en waarneming volgt dezelfde API-aanroepen als `test_market_integration.py`. Het live-script
  is niet gedraaid.

<!-- promptmanager-loop-run-trace run=426 -->
### Runspoor looprun #426

Dit runspoor vat het opgeslagen bewijs van looprun #426 in PromptManager samen. Het detailbewijs staat bij die run in PromptManager, met het runnummer als sleutel, voor zover bewaard en toegankelijk. Het spoor bevat geen controlelogs, prompts of streamuitvoer, bevat geen nieuw AI-oordeel en beoordeelt of wijzigt eerdere tekst in dit verslag niet.

#### Run

- Runnummer: 426
- Keten: `Bugfix`
- Branch: `delivery/run-426-financials-buiten-modelvorm` (bronbranch `main`)
- Gecontroleerde versie van de geaccepteerde release: inhoud `0c26b2b273ac`, spec `3bb423583a15`

#### Release

- Releasecommit: `48ccddb3369c`
- Mergecommit: `cca0b8209ade`
- Gedeployde commit: `cca0b8209ade`
- Back-upverwijzing: `[pad weggelaten] (hostpad van de Docker Engine)`
- Eerdere releases, afwijzingen en terugdraaiingen in deze run: geen

#### Controles

- Testdienst gedraaid: `sh scripts/check.sh`, `sh scripts/verify-release.sh`
- Testdienst hergebruikt van item #7805 (basis `aefdb9d2197f`): `tests/test_aanbevelingsopdracht_integration.py`, `tests/test_activiteit.py`, `tests/test_bevestiging_http_integration.py`, `tests/test_boekjaren_integration.py`, `tests/test_document_delete_integration.py`, `tests/test_document_text_integration.py`, `tests/test_document_url_integration.py`, `tests/test_document_volledig_verwijderen_integration.py`, `tests/test_documentcijfers_integration.py`, `tests/test_documents_integration.py`, `tests/test_eerste_analyse_integration.py`, `tests/test_esef_import_integration.py`, `tests/test_esef_leidend_integration.py`, `tests/test_evidence_integration.py`, `tests/test_herstel.py`, `tests/test_identity_integration.py`, `tests/test_import_http_integration.py`, `tests/test_keuze_snapshot_integration.py`, `tests/test_market_integration.py`, `tests/test_marktgegevens_integration.py`, `tests/test_marktinvoer_integration.py`, `tests/test_nieuwe_analyse_integration.py`, `tests/test_notes_integration.py`, `tests/test_onderbouwing_integration.py`, `tests/test_opening_peildatum.py`, `tests/test_reporting_identity_integration.py`, `tests/test_runopslag_integration.py`, `tests/test_sec_feiten_integration.py`, `tests/test_security_delete_integration.py`, `tests/test_seed_integration.py`, `tests/test_snapshot_analyse_verwijderen_integration.py`, `tests/test_snapshot_http_integration.py`, `tests/test_waarneming_integration.py`, `sh scripts/verify-invoerbehoud.sh`
- Opdracht `sh scripts/check.sh aefdb9d2197f553738ef75206d8c4fa03183bc5d`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `0c26b2b273ac`, spec `3bb423583a15`
- Opdracht `sh scripts/verify-release.sh`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `0c26b2b273ac`, spec `3bb423583a15`
- Eerdere controlerondes: 2

#### Hoofdbranch

- Hoofdbranch `c192893b970a` samengevoegd vóór de review: merge `48ccddb3369c`
- Controles op het samengevoegde resultaat (item #7815): uitkomst green

#### Reviews

- Reviewronde 1: rol `Bugfix: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel FAIL, score 5, gecontroleerde versie inhoud `112f24a1c64c`, spec `3bb423583a15`, bevindingen: 5
  - hoog: Ontbrekende voorraden blijven bij een bank of verzekeraar onder ‘Aandacht nodig’ verschijnen, hoewel het rapport ze alleen als aanvullende gegevens wil tonen, want 'row\_waits' gaf voor boekjaar 2025 na het lezen van het jaarverslag nog 'geen\_waarde' bij 'required=False' en 'attention=None', en de f…
  - middel: Na intrekking van een gekozen documentwaarneming bleef stap 3 bij een verzekeraar met 119 tellende waarden open en bleef de modelbeperking daar verborgen, doordat 'done' ook nul aandachtspunten eist terwijl het rapport stap 3 vanaf de eerste tellende waarde klaar wil hebben.
  - hoog: De acceptatieproef laat voor NN Group al een snapshot achter, waardoor 'dossier-overview.tsx:549' Kerncijfers toont en Erwin stap 4 en de modelbeperking bij stap 3 niet kan controleren in het dossier dat de proef opent.
  - hoog: Het NN Group-snapshot uit de lege acceptatieomgeving mist alle vier marktwaarnemingen, omdat de proef alleen EODHD en ESEF importeert, waardoor 'eerste\_analyse.py:371' de analyse van precies dat snapshot afbreekt voordat Erwin de beperking boven het advies kan controleren.
  - hoog: De proef meldt een geslaagde ESEF-import voor NN Group zodra 'message' leeg is, terwijl 'http.py:1973' die waarde ook teruggeeft als alle geselecteerde jaarverslagen afzonderlijk mislukken, waardoor de proef kan slagen zonder de vereiste ESEF-import.
  - Tegelijk met de controles (item #7798): controles green in 138 s, review in 218 s
- Reviewronde 2: rol `Bugfix: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel FAIL, score 7, gecontroleerde versie inhoud `0b1cd9c77232`, spec `3bb423583a15`, bevindingen: 1
  - hoog: De reparatie moet voor NN Group een analyseerbaar snapshot mogelijk maken, maar de liveproef stopte vóór de snapshottoets doordat Marktgegevens geen bronwaarden leverde voor de risicovrije rente, de aandelenrisicopremie en de ongeleverde sectorbèta (artifacts/acceptatie/verify-financials-buiten-mod…
  - Tegelijk met de controles (item #7805): controles green in 101 s, review in 494 s
- Reviewronde 3: rol `Bugfix: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel PASS, score 9, gecontroleerde versie inhoud `0c26b2b273ac`, spec `3bb423583a15`, bevindingen: geen bevindingen
  - Tegelijk met de controles (item #7815): controles green in 142 s, review in 144 s

#### Acceptatieproeven

- Versie `48ccddb3369c`: ONVOLLEDIG

#### Eigenaarsbesluiten

- 2026-12-10 01:08:04: release geaccepteerd

Onveilig detail, zoals een geheime waarde of een absoluut lokaal pad, is weggelaten.
