# Nieuwste kwartaal uit het kwartaalbericht

**Status:** open
**Methode met bron:** Een waardering rekent met de laatst gepubliceerde cijfers op de peildatum (point-in-time). De
twaalf maanden tot het laatste kwartaal volgen uit het kwartaalbericht zelf: TTM = laatste boekjaar + lopend
boekjaar-tot-nu (YTD) − dezelfde YTD een jaar eerder. Beide YTD-kolommen staan in hetzelfde bericht. Dit is de gangbare
LTM-berekening (Damodaran, *Investment Valuation*; CFA Institute, *Equity Asset Valuation*). Bij verschil beslist de
bronvolgorde ESEF > SEC > document > EODHD (besluit D2).
**Doel:** Een snapshot rekent met het nieuwste gepubliceerde kwartaal, ook zonder bruikbare EODHD-balans.
Het kwartaalbericht is de primaire bron en AIMM leest het al. Dat geldt voor elk EU- en VS-aandeel.
**Vereiste kwaliteit:** de [principes](../../../../CLAUDE.md#principes), [codestandaard](../../../../.claude/rules/coding-standards.md)
en [testing.md](../../../../.claude/rules/testing.md). Bestaande mechanismen hergebruiken:
- de zoekrun met de bronnenketen (`start_report_search`, `run_report_search`; de SEC-bron vindt 10-Q's al);
- de automatische cijferrun na extractie;
- de opening-aanvulling uit het kwartaalbericht (`_opening_questions`, `opening_values` in `evidence/completeness.py`).

Geen nieuwe bron, geen nieuw begrip, geen UI-wijziging.
**Vastgelegd:** 12 december 2026, [controle Lululemon nr. 4, H1](../../../../artifacts/controle/LULU-2026-12-12/verslag-ronde2.md) (lokaal).

## Symptoom

- **Het 10-Q was er al:** Lululemon diende het 10-Q over Q3 (einde 1 november 2026) op 8 december in. Snapshot
  `184fe152` van 12 december opent op 31 juli 2026, met TTM tot juli.
- **Q3 verandert de analyse:** omzet −8,7%, bedrijfsresultaat −39%, $978 mln inkoop YTD.
- **Wat ontbreekt:** het nieuwste document in het dossier is het 10-Q per 2 augustus. De zoekrun van 9 december vroeg
  2026-Q2 als nieuwste periode, niet 2026-Q3.
- **Onbruikbare EODHD-rij:** de rij van 31 oktober heeft geen `currency_symbol`, en een deel staat in duizendtallen
  (`netReceivables` 239.036). AIMM weigert haar terecht, en run 490 opent daarom op juli.
- **Ook het aantal aandelen hangt achter:** het snapshot rekent met 112,9 mln, het verwaterde gemiddelde van Q2 bij
  EODHD. Het 10-Q noemt 104,0 mln gewone aandelen.
- **Gevolg:** de aanbeveling noemt het al verschenen Q3-bericht als volgmoment.

## Oorzaak

- **Ophalen:** "Snapshot maken" importeert alleen `eod`, `fundamentals` en `sec`-feiten (`import_before_snapshot`).
  De zoekrun vraagt Q3 via `search_labels` pas 60 dagen na kwartaaleinde (`due_in_window`).
- **Opening:** AIMM vult alleen EODHD-balansen met één tot vier geldige posten aan uit het bericht.
- **TTM:** telt alleen EODHD-kwartalen.

## Gewenst gedrag

1. **Kwartaalbericht ophalen.** De bestaande zoekrun bepaalt het nieuwste kwartaal (ook halfjaar) waarvan
   een actief dossierbericht of de imports (zoals EODHD-`filing_date`) publicatie uiterlijk op de peildatum
   aantonen. Zonder publicatiesignaal blijft de zoektermijn 60 dagen na periode-einde.
   - Ontbreekt het actieve bericht, dan vraagt de zoekrun die periode. Het snapshot zelf zoekt niet.
   - Vindt of leest AIMM niets, dan volgt het snapshot zoals nu, en de melding noemt waarom. Geen HTTP of LLM binnen
     een open transactie.
2. **Opening uit het bericht.** Ontbreekt de EODHD-balansrij voor dat kwartaal of levert ze nul geldige
   openingsposten, dan vraagt de cijferrun het bericht om alle vijf `OPENING_CONCEPTS`, `kortlopende_beleggingen`
   en `aandelen_uitstaand` op het kwartaaleinde.
   - Zijn alle vijf aanwezig, dan opent het snapshot op dat kwartaaleinde, met bron `document` en citaat.
   - Een gelezen aandelenstand op dat einde gaat vóór de EODHD-kwartaalstand.
3. **TTM uit het bericht.** Bij opening volgens regel 2 gebruikt AIMM per `TTM_CONCEPTS`-stroom de formule
   hierboven met de getelde snapshotwaarde van het laatste afgesloten boekjaar vóór het kwartaaleinde (D2).
   - De bron is `document`, met citaat per YTD-waarde en de bron van de jaarwaarde.
   - Ontbreekt één van beide YTD-waarden, dan ontbreekt die TTM met reden.

*Na de release start Erwin de zoekrun voor Lululemon. Na de cijferrun maakt hij een nieuw snapshot
en een nieuwe analyse. Dan ziet hij:*
- *de opening op 1 november 2026;*
- *TTM-omzet en TTM-bedrijfsresultaat tot en met Q3, met het 10-Q als bron;*
- *het aantal aandelen uit het 10-Q;*
- *als volgmoment het Q4-bericht, niet meer het Q3-bericht.*

## Acceptatie

- Tests per regel, door bestaande tests aan te passen of aan te vullen: één normaal en één faalgeval.
  - **Regel 1:** ook bij publicatie vóór dag 60 vraagt de zoekrun de periode alleen als het actieve bericht ontbreekt.
  - **Regel 2:** zonder EODHD-rij of bij nul geldige posten openen vijf berichtposten op het kwartaaleinde.
    Met vier posten blijft de terugval van run 490.
  - **Regel 3:** de TTM is boekjaar + YTD − vorig YTD. Zonder vorig YTD ontbreekt de TTM met reden.
- `sh scripts/check.sh` slaagt, net als de integratietests die `sh scripts/verify-select.sh main` noemt.

## Beschermde invarianten

- Bestaande snapshots en analyses veranderen niet.
- Een bruikbare EODHD-kwartaalbalans met vier EODHD-kwartalen geeft exact dezelfde opening en TTM als nu.
- De grondslagtoets van run 477 (`_ttm_basis`) geldt ongewijzigd en alleen voor de EODHD-TTM.
- Een EODHD-post zonder rijvaluta of met een ongeldige waarde blijft geweigerd.
- Mislukt ophalen of lezen, dan komt er toch een snapshot (run 490).

## Buiten deze opdracht

- Een onvolledige EODHD-rij alsnog gebruiken.
- SEC-XBRL-feiten uit het 10-Q.
- Kortlopende beleggingen bij een bruikbare EODHD-balans (todo LULU M1).
- Het rapport-PDF (controle LULU ronde 2, M2).

## Reparatie

**Oorzaak.** Drie plekken kenden alleen EODHD of de vaste termijn:
- `search_labels` vroeg een kwartaal pas 60 dagen na het einde (`due_in_window`), ook als publicatie al vaststond.
- `opening_values` vulde uit het bericht alleen een EODHD-balans aan met één tot vier geldige posten. Bij een rij zonder
  geldige post of zonder rij sloeg de opening over naar een ouder kwartaal. `_opening_questions` vroeg in dat geval
  niets.
- `ttm_values` rekende alleen met vier EODHD-kwartalen; zonder EODHD-bron in de opening gaf ze niets.

**Wijziging.**
- Regel 1 (`actualiteit.py`, `normalization.py`, `api.py`):
  - `due_in_window` krijgt `published`. Een kwartaal met een publicatiesignaal is meteen verwacht, binnen hetzelfde
    twaalfmaandenvenster.
  - `search_labels` krijgt de kwartaaldatums met zo'n signaal (marge 31 dagen, zoals `Q4_MARGE`).
  - `Evidence._published_quarters` levert die datums: EODHD-`filing_date` uiterlijk op de peildatum
    (`quarter_filing_dates`, elke `Financials`-kwartaalrij) en actieve documentwaarden per kwartaal.
  - Een gedekt kwartaal wordt niet gevraagd. Het snapshot zoekt niet.
- Regel 2 (`completeness.py`, `api.py`):
  - Bij een EODHD-balans zonder geldige post, of zonder EODHD-rij binnen 31 dagen, opent `_document_balance`. Dat kan
    alleen als het bericht alle vijf posten op één kwartaaleinde geeft. Bron `document`, met het einde van het bericht
    als datum, plus kortlopende beleggingen en aandelenstand als het bericht die geeft.
  - Met minder posten blijft de terugval van run 490, met dezelfde meldingen.
  - `_document_questions` vraagt een kwartaalbericht dat een zoekrun voor het nieuwste kwartaal vond om de vijf posten,
    `kortlopende_beleggingen` en `aandelen_uitstaand` op dat kwartaal (marge 31 dagen). Ook vraagt het per
    `TTM_CONCEPTS`-stroom de YTD van dit en vorig jaar (`year_to_date`, label `<kwartaal>-YTD`, in de leeskalender).
  - `_document_shares` laat de berichtstand vóór de EODHD-kwartaalstand gaan, niet vóór een keuze.
- Regel 3 (`completeness.py`):
  - Zonder EODHD-bron in de opening rekent `_document_ttm`: de getelde snapshotwaarde van het laatste afgesloten
    boekjaar + YTD − vorig YTD.
  - Er zijn twee documentbronnen (met citaat via `_with_quotes`) plus de bronnen van de jaarwaarde, alle op het
    kwartaaleinde.
  - Ontbreekt een van de drie, dan ontbreekt die TTM met reden. `_ttm_basis` blijft alleen op de EODHD-TTM.

**Bewijs** (`backend/tests/test_kwartaalopening_document.py`):
- `test_zoekrun_vraagt_een_gepubliceerd_kwartaal_voor_dag_60_alleen_zonder_bericht`: LULU-kalender op 9 december
  (regel 1, normaal- en faalgeval).
- `test_filing_date_is_het_publicatiesignaal_van_een_kwartaalrij`: dit leest het signaal.
- `test_kwartaalbericht_opent_zonder_bruikbare_eodhd_balans`: zonder rij en bij nul geldige posten; met vier posten de
  terugval op het vorige kwartaal (regel 2).
- `test_ttm_uit_het_kwartaalbericht_is_boekjaar_plus_ytd_min_vorig_ytd`: 100 + 80 − 70 = 110; zonder vorig YTD de reden
  (regel 3).
- Integratie `test_kwartaalbericht_draagt_opening_ttm_en_aandelen_zonder_bruikbare_eodhd_rij`: een EODHD-balansrij
  zonder rijvaluta en een zoekrun die het bericht voor 2026-Q3 vond. De cijferrun vraagt posten, aandelen en beide
  YTD's. Het snapshot opent op 30 september uit het bericht, met TTM-omzet = boekjaar + 100 mln en de berichtstand.

Uitgevoerd:
- `sh scripts/check.sh`: exit 0.
- De integratietests uit `sh scripts/verify-select.sh main`: 121 passed, exit 0.
- Onbekend: of de EODHD-rij van Lululemon van 31 oktober een `filing_date` heeft. Zonder dat signaal en zonder
  dossierbericht vraagt de zoekrun Q3 pas na 60 dagen.

### Herstel R1-F1 en R1-F3

**R1-F1 (regel 2).**
- **Oorzaak:** `_opening_questions` vroeg eerst `opening_gaps`. Zonder Q3-rij en met een Q2-balans met vier geldige
  posten koos dat Q2. Het Q3-bericht kreeg geen enkele vraag.
- **Wijziging:** `_opening_questions` vraagt nu eerst `_document_questions`. Draagt het bericht de opening van zijn
  kwartaal, dan gaat dat vóór de aanvulling van een ouder kwartaal. Anders blijft het pad van run 490 ongewijzigd.

**R1-F3 (regel 3).**
- **Oorzaak:** `_ytd_document` nam elke YTD met de juiste datums, ook uit een ander bericht.
- **Wijziging:** `_document_ttm` neemt alleen YTD's uit het document waarvan de kas van de opening komt. Ontbreekt daar
  de vergelijkingskolom, dan ontbreekt de TTM met reden.

**Bewijs** (`backend/tests/test_kwartaalopening_document.py`):
- `test_ttm_uit_het_kwartaalbericht_is_boekjaar_plus_ytd_min_vorig_ytd`: het faalgeval heeft nu ook een vorig YTD uit
  een ander bericht. Dat geeft de reden, geen TTM van 110.
  - Zonder het documentfilter faalt de test.
  - De berichtwaarden in de unittests delen nu één document-ID.
- De integratietest `test_kwartaalbericht_draagt_opening_ttm_en_aandelen_zonder_bruikbare_eodhd_rij` heeft een
  tweede geval: geen Q3-rij en een Q2-rij zonder `accountsPayable`. De cijferrun vraagt het Q3-bericht, en het snapshot
  opent op 30 september uit het bericht.
  - Met de oude volgorde faalt dit geval.

Uitgevoerd:
- `sh scripts/check.sh`: exit 0.
- De integratietests uit `sh scripts/verify-select.sh main`: 122 passed, exit 0.
- R1-F4 (melding over een ontbrekende Q3-post bij terugval) is in deze stap niet gewijzigd.

<!-- promptmanager-loop-run-trace run=500 -->
### Runspoor looprun #500

Dit runspoor vat het opgeslagen bewijs van looprun #500 in PromptManager samen. Het detailbewijs staat bij die run in PromptManager, met het runnummer als sleutel, voor zover bewaard en toegankelijk. Het spoor bevat geen controlelogs, prompts of streamuitvoer, bevat geen nieuw AI-oordeel en beoordeelt of wijzigt eerdere tekst in dit verslag niet.

#### Run

- Runnummer: 500
- Keten: `Bugfix`
- Branch: `delivery/run-500-nieuwste-kwartaal-uit-kwartaalbericht` (bronbranch `main`)
- Gecontroleerde versie van de geaccepteerde release: inhoud `81af60244673`, spec `da6b48dc89cb`

#### Release

- Releasecommit: `90ed58f7ed95`
- Mergecommit: `6051481500e5`
- Gedeployde commit: `6051481500e5`
- Back-upverwijzing: `[pad weggelaten] (hostpad van de Docker Engine)`
- Eerdere releases, afwijzingen en terugdraaiingen in deze run: geen

#### Controles

- Testdienst gedraaid: `sh scripts/check.sh`, `tests/test_aanbevelingsopdracht_integration.py`, `tests/test_activiteit.py`, `tests/test_boekjaren_integration.py`, `tests/test_document_delete_integration.py`, `tests/test_document_text_integration.py`, `tests/test_document_url_integration.py`, `tests/test_document_volledig_verwijderen_integration.py`, `tests/test_documentcijfers_integration.py`, `tests/test_documents_integration.py`, `tests/test_eerste_analyse_integration.py`, `tests/test_esef_import_integration.py`, `tests/test_esef_leidend_integration.py`, `tests/test_evidence_integration.py`, `tests/test_identity_integration.py`, `tests/test_import_http_integration.py`, `tests/test_keuze_snapshot_integration.py`, `tests/test_kwartaalopening_document.py`, `tests/test_market_integration.py`, `tests/test_marktgegevens_integration.py`, `tests/test_marktinvoer_integration.py`, `tests/test_nieuwe_analyse_integration.py`, `tests/test_opening_peildatum.py`, `tests/test_reporting_identity_integration.py`, `tests/test_runopslag_integration.py`, `tests/test_sec_feiten_integration.py`, `tests/test_security_delete_integration.py`, `tests/test_seed_integration.py`, `tests/test_snapshot_analyse_verwijderen_integration.py`, `tests/test_snapshot_http_integration.py`, `tests/test_tekstbegrippen.py`, `tests/test_waarneming_integration.py`
- Testdienst hergebruikt van item #8785 (basis `ed1968e423d6`): geen
- Opdracht `sh scripts/check.sh ed1968e423d6c16e630ec85196d0c721ee6fd36d`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `81af60244673`, spec `da6b48dc89cb`
- Opdracht `docker compose run --build --rm test pytest -m integration -n auto -p no:cacheprovider tests/test_aanbevelingsopdracht_integration.py tests/test_activiteit.py tests/test_boekjaren_integration.py tests/test_document_delete_integration.py tests/test_document_text_integration.py tests/test_document_ur…`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `81af60244673`, spec `da6b48dc89cb`
- Eerdere controlerondes: 1

#### Reviews

- Reviewronde 1: rol `Bugfix: Review`, provider `codex`, model aangevraagd `gpt-6.3-astra`, uitgevoerd gpt-6.3-astra, oordeel FAIL, score 5, gecontroleerde versie inhoud `720eed90c96c`, spec `da6b48dc89cb`, bevindingen: 4
  - hoog: Als de EODHD-rij voor Q3 ontbreekt en Q2 vier geldige posten heeft, selecteert opening\_gaps Q2 en krijgt het gevonden Q3-bericht geen enkele openingsvraag, zoals lokaal gereproduceerd met de bestaande testgegevens, waardoor de vereiste opening en TTM voor Q3 uitblijven.
  - hoog: Een actief rechtstreeks toegevoegd kwartaalbericht zonder eerdere zoekkoppeling telt niet als dekking en krijgt geen documentvragen omdat beide routes uitsluitend zoekkandidaten herkennen, waardoor de zoekrun het aanwezige bericht opnieuw vraagt en bij de uitkomst ‘al aanwezig’ geen automatische he…
  - hoog: De YTD-selectie controleert geen documentidentiteit, waardoor bij een ontbrekende vergelijkingskolom in het nieuwste bericht een eerder opgeslagen YTD uit een ander bericht alsnog meetelt, lokaal gereproduceerd met een bevestigde TTM van 110 waar regel 3 een ontbrekende TTM met reden vereist.
  - middel: Bij een ontbrekende EODHD-rij en slechts vier gelezen openingsposten verdwijnt het nieuwste kwartaal volledig uit de kandidaatbalansen, waardoor de lokaal gereproduceerde terugval naar Q2 geen melding geeft over de ontbrekende Q3-post terwijl regel 1 een verklaring verlangt.
  - Tegelijk met de controles (item #8785): controles green in 60 s, review in 86 s
- Reviewronde 2: rol `Bugfix: Review`, provider `codex`, model aangevraagd `gpt-6.3-astra`, uitgevoerd gpt-6.3-astra, oordeel PASS, score 8, gecontroleerde versie inhoud `81af60244673`, spec `da6b48dc89cb`, bevindingen: 1
  - middel: Zonder EODHD-rij voor Q3 sluit de reparatie een bericht met vier openingsposten uit voordat de terugval wordt geregistreerd, waardoor de lokaal gereproduceerde opening op 30 juni 2026 voor alle vijf posten een lege melding en geen uitspraak geeft terwijl regel 1 een verklaring verlangt voor de ontb…
  - Tegelijk met de controles (item #8793): controles green in 60 s, review in 30 s

#### Acceptatieproeven

- Versie `90ed58f7ed95`: geen gevraagde controles

#### Eigenaarsbesluiten

- 2026-12-12 13:00:32: release geaccepteerd

Onveilig detail, zoals een geheime waarde of een absoluut lokaal pad, is weggelaten.
