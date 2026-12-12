# Bruto schuld uit het 10-Q en elke bronafwijking gemeld

**Status:** open
**Methode met bron:** Een waardering rekent met de laatst gepubliceerde balans op de peildatum (point-in-time).
Bruto schuld is leningen plus leases (AF-14). Bij verschil beslist de bronvolgorde ESEF > SEC > document > EODHD
(besluit D2); een verschil boven 0,5% is een melding.
**Doel:** Een VS-filer opent op het nieuwste gepubliceerde 10-Q, ook als dat 10-Q geen langlopende lening tagt.
Elke bron telt als kandidaat voor de opening, met of zonder EODHD-rij. Een gekozen hogere bron noemt elke lagere bron
die meer dan 0,5% afwijkt.
**Vereiste kwaliteit:** de [principes](../../../../CLAUDE.md#principes), [codestandaard](../../../../.claude/rules/coding-standards.md)
en [testing.md](../../../../.claude/rules/testing.md). Hergebruik `_sec_debt_total`, `_filled`, `_by_source_order` en het
bestaande script `scripts/verify-kwartaal-uit-sec-10q-live.sh`. Geen nieuwe bron, geen nieuw begrip, geen UI-wijziging.
**Vastgelegd:** 12 december 2026. Vervolg op [kwartaal-uit-sec-10q](../kwartaal-uit-sec-10q/report.md)
(run 505): de acceptatieproef faalde, de reviewbevindingen R1-F6 en R1-F7 bleven open en Erwin accepteerde de release.

## Symptoom

- De proef van run 505 (`artifacts/acceptatie/verify-kwartaal-uit-sec-10q-live.log`, bronversie `bf137a9d`) eindigt met
  VERIFICATIE MISLUKT.
- Lululemon opent op 2 augustus 2026 (10-Q `0001397187-26-000127`), met 106.566.000 aandelen en TTM-omzet 11.094,0 mln
  tot Q2. De melding is "kwartaalbalans 2026-10-31 niet bruikbaar (bruto_schuld_totaal ontbreekt)".
- Het 10-Q `0001397187-26-000150` staat volledig in `sec_quarters`. Per 1 november: leases 345,3 + 1.832,2 mln,
  `ShortTermBorrowings` 0, geen langlopende-leningtag.
- Ook bij de opening op Q2 komt de bruto schuld uit EODHD (2.141,1 mln), niet uit het 10-Q.
- Review run 505, R1-F6: zonder EODHD-rij slaat de opening een documentbalans over die via de jaarbalans compleet
  wordt. De bestaande proef opent dan op 30 juni in plaats van 27 september.
- Review run 505, R1-F7: de hogere bron telt zonder melding. Voorbeelden: SEC-kas 3.559 tegenover documentkas 3.630,18,
  SEC-TTM 115 tegenover document-TTM 110, SEC-aandelen 104.013.000 tegenover EODHD 112.900.000.

## Oorzaak

- `_sec_debt_total` (`evidence/normalization.py:1121`) telt de leningen alleen als nul als het 10-Q géén lening- of
  kortlopende-schuldtag heeft. Lululemon tagt `ShortTermBorrowings` = 0. Daardoor gaat `_sec_loans` zoeken naar
  `LongTermDebt*`, vindt niets en geeft de reden "leningen niet aantoonbaar inclusief kortlopend deel". Het 10-Q levert
  dan geen bruto schuld.
- `opening_values` (`evidence/completeness.py:1323`) neemt een documenteinde alleen als kandidaat als het bericht alle
  vijf posten geeft (`_document_balance`), en een 10-Q-einde alleen via de kas.
- `_by_source_order` (`completeness.py:1459`) vergelijkt alleen met EODHD. Het document en de losse EODHD-aandelenstand
  blijven buiten de vergelijking. De TTM-keuze in `ttm_values` vergelijkt de YTD-route niet met een documentroute.

## Gewenst gedrag

1. **Leningen (10-K en 10-Q).** Bij een exacte us-gaap-tag uit `_SEC_LOAN_TAGS` of
   `LongTermNotesPayable`, `ConvertibleNotesPayable`, `SeniorNotes`, `LongTermLineOfCredit` of
   `OtherLongTermDebtNoncurrent` in het bericht beslist `_sec_loans` zoals nu. Anders telt alleen de getagde kortlopende
   schuld (`_SEC_SHORT_DEBT`), zonder tag nul. Het bronpad meldt dan "geen tag voor langlopende leningen in <bericht>".
2. **Elke bron is kandidaat.** Elk 10-Q- en documenteinde na het laatste boekjaareinde t/m de peildatum is een
   kandidaat-kwartaal, ook zonder EODHD-rij. Dezelfde aanvulling geldt als met een EODHD-rij: per post de bronvolgorde,
   dan een werkkapitaalpost uit de jaarbalans als kas en bruto schuld er zijn. Een kwartaal opent als na aanvulling
   alle vijf `OPENING_CONCEPTS` er zijn; anders volgt de bestaande melding per overgeslagen kwartaal.
3. **Elke afwijking is een melding.** Voor elke openingspost, de aandelenstand en elke TTM-stroom geldt: de hoogste
   bron telt, en elke lagere bron die meer dan 0,5% afwijkt staat in de melding, met waarde en vindplaats. Niets wordt
   overschreven of weggegooid.
4. **Wat Erwin daarna ziet:** na "Snapshot maken" en een nieuwe analyse voor Lululemon:
   - opening op 1 november 2026 uit het 10-Q, met bruto schuld 2.177,5 mln en de melding over de leningen;
   - 104,0 mln aandelen, met een melding dat EODHD afwijkt;
   - TTM-omzet en TTM-bedrijfsresultaat tot en met Q3.

## Acceptatie

- `sh scripts/verify-kwartaal-uit-sec-10q-live.sh --acceptatie`
- Het bestaande script controleert ook bruto schuld 2.177.518.000 uit `sec` op 2026-11-01 (vindplaats 10-Q
  `0001397187-26-000150`, ±0,5%). Verder ongewijzigd: opening 2026-11-01 met bron `sec`, aandelen 104.013.000,
  TTM-omzet 10.871,4 mln (±0,5%), en ASML.AS opent op 2026-09-30 uit EODHD.
- Tests in `backend/tests/test_kwartaal_uit_sec_10q.py`:
  - **Regel 1:** een 10-Q met `ShortTermBorrowings` 0 en leases geeft bruto schuld = leases met de melding. Een 10-Q met
    `LongTermDebt` en positieve `DebtCurrent` zonder kortlopend deel geeft de bestaande reden.
  - **Regel 2:** de proef van R1-F6 (vier documentposten, leveranciersschulden uit de jaarbalans, geen EODHD-rij) opent
    op 27 september. Zonder kas valt dat kwartaal terug met de bestaande melding.
  - **Regel 3:** Elk verschil uit R1-F7 geeft een melding met beide waarden. Binnen 0,5% geen melding.
- `sh scripts/check.sh` slaagt, net als de integratietests die `sh scripts/verify-select.sh main` noemt.

## Beschermde invarianten

- Bestaande snapshots en analyses veranderen niet.
- Een 10-K of 10-Q met een leningtag uit regel 1 geeft dezelfde bruto schuld als nu.
- Zonder SEC-kwartaalfeiten (EU, buitenlandse filers) geeft een bruikbare EODHD-balans dezelfde opening en TTM als nu.
- De tests van run 490, 500 en 505 (`test_opening_peildatum.py`, `test_kwartaalopening_document.py`,
  `test_kwartaal_uit_sec_10q.py`) slagen, op verwachte nieuwe meldingen na.
- Mislukt ophalen of lezen, dan komt er toch een snapshot (run 490).

## Buiten deze opdracht

- **Leningen onder een bedrijfseigen tag** (extensie-taxonomie): eerst een controle die laat zien dat het oordeel
  ervan afhangt.
- **De aandelenstand van het voorblad (`dei`)** en **exchangeable shares van Lulu Canadian Holding**: zoals in
  kwartaal-uit-sec-10q.

## Reparatie

**Oorzaak.** Drie plekken: (1) `_sec_debt_total` ging naar `_sec_loans` zodra het bericht een lening- óf
kortlopende-schuldtag had; met alleen `ShortTermBorrowings` 0 (Lululemon) zocht `_sec_loans` vergeefs naar
`LongTermDebt*` en gaf het bericht geen bruto schuld. (2) `opening_values` nam een documenteinde alleen als
kandidaat als `_document_balance` alle vijf posten vond, en een 10-Q-einde alleen via de kas. (3) `_by_source_order`
vergeleek één waarde met alleen EODHD; `_filled` las de documentwaarde niet als er een 10-Q-stand was,
`ttm_values` vergeleek de YTD-route niet met de documentroute en `_document_shares` liet de EODHD-aandelenstand
zonder melding vallen.

**Wijziging.**
- `normalization.py`: `_sec_debt_total` roept `_sec_loans` alleen aan bij een tag uit `_SEC_LOAN_TAGS` of de nieuwe
  `_SEC_LONG_DEBT` (`LongTermNotesPayable`, `ConvertibleNotesPayable`, `SeniorNotes`, `LongTermLineOfCredit`,
  `OtherLongTermDebtNoncurrent`). Anders telt `_sec_short_debt` (afgesplitst uit `_sec_loans`, zelfde regel voor
  twee ongelijke bedragen), met de post "geen tag voor langlopende leningen in de 10-K/het 10-Q 0". Dit geldt voor
  10-K en 10-Q; een 10-K zonder enige lening- of leasetag geeft nu bruto schuld 0 met die melding in het bronpad.
- `completeness.py`: elk actief document-einde en elk 10-Q-einde met een `OPENING_CONCEPTS`-stand is kandidaat in
  `_opening_balances`; `_document_balance` is weg. `_filled` legt per post 10-Q, document en EODHD naast elkaar.
  `_by_source_order(value, *lower)` laat de hoogste bron tellen en noemt elke lagere bron boven 0,5% met bron,
  waarde en vindplaats. `ttm_values` geeft alle YTD-routes en de EODHD-route mee.
- `api.py`: `_document_shares` haalt de opening-aandelenstand door `_by_source_order` met de vervangen
  EODHD-stand.
- `scripts/verify-kwartaal-uit-sec-10q-live.sh` controleert ook bruto schuld 2.177.518.000 uit `sec` op 2026-11-01
  uit 10-Q `0001397187-26-000150` (±0,5%).

**Bewijs.** Nieuwe tests in `backend/tests/test_kwartaal_uit_sec_10q.py`: regel 1
(`ShortTermBorrowings` 0 + leases; `LongTermDebt` met positieve `DebtCurrent`), regel 2 (R1-F6: vier documentposten,
leveranciers uit de jaarbalans, geen EODHD-rij opent op 27 september; zonder kas terugval met melding) en regel 3
(documentkas, document-TTM en EODHD-aandelen naast de 10-Q-waarde, elk met en zonder afwijking boven 0,5%). Zonder
de broncodewijziging falen de zeven faalgevallen; met de wijziging slagen alle 14. Verwachte nieuwe meldingen:
"geen tag voor langlopende leningen" in twee bestaande asserts van dezelfde file, en bruto schuld 0 of 5 in
`test_sec_feiten.py::test_ongemapt_bewijs_van_aanwezigheid_blokkeert_een_nul`. Waargenomen: alle unittests zonder
integratie slagen (762), `sh scripts/check.sh` exit 0, en de integratietests van `test_kwartaalopening_document.py`,
`test_opening_peildatum.py`, `test_sec_feiten_integration.py`, `test_evidence_integration.py` en
`test_esef_leidend_integration.py` slagen (20). De live-proef is niet gedraaid.

<!-- promptmanager-loop-run-trace run=509 -->
### Runspoor looprun #509

Dit runspoor vat het opgeslagen bewijs van looprun #509 in PromptManager samen. Het detailbewijs staat bij die run in PromptManager, met het runnummer als sleutel, voor zover bewaard en toegankelijk. Het spoor bevat geen controlelogs, prompts of streamuitvoer, bevat geen nieuw AI-oordeel en beoordeelt of wijzigt eerdere tekst in dit verslag niet.

#### Run

- Runnummer: 509
- Keten: `Bugfix`
- Branch: `delivery/run-509-kwartaalschuld-uit-sec-10q` (bronbranch `main`)
- Gecontroleerde versie van de geaccepteerde release: inhoud `f328254fba76`, spec `ae86d7ef3adb`

#### Release

- Releasecommit: `7e3ec05eea3e`
- Mergecommit: `d0783f53e742`
- Gedeployde commit: `d0783f53e742`
- Back-upverwijzing: `[pad weggelaten] (hostpad van de Docker Engine)`
- Eerdere releases, afwijzingen en terugdraaiingen in deze run: geen

#### Controles

- Testdienst gedraaid: `sh scripts/check.sh`, `tests/test_aanbevelingsopdracht_integration.py`, `tests/test_activiteit.py`, `tests/test_boekjaren_integration.py`, `tests/test_document_delete_integration.py`, `tests/test_document_text_integration.py`, `tests/test_document_url_integration.py`, `tests/test_document_volledig_verwijderen_integration.py`, `tests/test_documentcijfers_integration.py`, `tests/test_documents_integration.py`, `tests/test_eerste_analyse_integration.py`, `tests/test_esef_import_integration.py`, `tests/test_esef_leidend_integration.py`, `tests/test_evidence_integration.py`, `tests/test_identity_integration.py`, `tests/test_import_http_integration.py`, `tests/test_keuze_snapshot_integration.py`, `tests/test_kwartaalopening_document.py`, `tests/test_market_integration.py`, `tests/test_marktgegevens_integration.py`, `tests/test_marktinvoer_integration.py`, `tests/test_nieuwe_analyse_integration.py`, `tests/test_opening_peildatum.py`, `tests/test_reporting_identity_integration.py`, `tests/test_runopslag_integration.py`, `tests/test_sec_feiten_integration.py`, `tests/test_security_delete_integration.py`, `tests/test_seed_integration.py`, `tests/test_snapshot_analyse_verwijderen_integration.py`, `tests/test_snapshot_http_integration.py`, `tests/test_tekstbegrippen.py`, `tests/test_waarneming_integration.py`
- Opdracht `sh scripts/check.sh d4010d92d079c7629ce5a3b780eec446fd239b58`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `f328254fba76`, spec `ae86d7ef3adb`
- Opdracht `docker compose run --build --rm test pytest -m integration -n auto -p no:cacheprovider tests/test_aanbevelingsopdracht_integration.py tests/test_activiteit.py tests/test_boekjaren_integration.py tests/test_document_delete_integration.py tests/test_document_text_integration.py tests/test_document_ur…`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `f328254fba76`, spec `ae86d7ef3adb`
- Eerdere controlerondes: 0

#### Reviews

- Reviewronde 1: rol `Bugfix: Review`, provider `codex`, model aangevraagd `gpt-6.3-astra`, uitgevoerd gpt-6.3-astra, oordeel PASS, score 8, gecontroleerde versie inhoud `f328254fba76`, spec `ae86d7ef3adb`, bevindingen: 2
  - middel: Regel 2 blijft onvolledig doordat alleen de vijf verplichte balansposten een kwartaal kandidaat maken, waardoor een document met uitsluitend de bestaande omzet-YTD van 27 september en zonder EODHD-rij bij mijn controle stil terugviel op 30 juni met notice=None, terwijl het overgeslagen kwartaal gem…
  - middel: De afwijkingsmelding bevat alleen de lagere waarde en het bronpad van de gekozen waarde, waardoor bij de gecontroleerde R1-F7-gevallen de SEC-kas van 3.559.000.000 en de SEC-TTM van 115 in de melding ontbreken, terwijl de acceptatie expliciet beide waarden vereist en de nieuwe tests alleen de lager…
  - Tegelijk met de controles (item #8910): controles green in 56 s, review in 58 s

#### Acceptatieproeven

- Versie `7e3ec05eea3e`: AKKOORD

#### Eigenaarsbesluiten

- 2026-12-12 21:24:09: release geaccepteerd

Onveilig detail, zoals een geheime waarde of een absoluut lokaal pad, is weggelaten.
