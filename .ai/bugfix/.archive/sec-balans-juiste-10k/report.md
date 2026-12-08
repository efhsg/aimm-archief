# SEC-balansposten uit de juiste 10-K

**Status:** open
**Doel:** de SEC-aanvulling vult per boekjaar de verplichte posten die EODHD mist, zodat elk Amerikaans aandeel
zonder handwerk de analysestap haalt (opdracht 51). Een balanspost hoort uit een 10-K te komen die die balans bevat.
Nu komt zij uit een latere 10-K zonder die balans. Gezien bij Fiserv: minderheidsbelangen ontbreken voor 2021–2023,
terwijl de SEC ze heeft. Daardoor heeft de EV/EBITDA-band maar twee jaren. Voorraden en kortlopende beleggingen van
2022 en 2023 zijn "bewezen 0" op grond van de 10-K over 2025, die geen balans van 2022 of 2023 bevat.
**Vereiste kwaliteit:** de [principes](../../../../CLAUDE.md#principes); KISS en YAGNI. Eén selectieregel in
`sec_financials` (`backend/src/aimm/evidence/normalization.py`). Geen nieuwe bron, geen nieuw begrip, geen nieuw
scherm. Geldt voor elk aandeel met SEC-feiten.
**Vastgelegd:** 8 december 2026, na de Apple- en Fiserv-proef (besluit Erwin: "Beide").

## Symptoom

Bevestigingsoverzicht van Fiserv:
- `minderheidsbelangen` 2021–2023 staat op "ontbrekend";
- `voorraden` en `kortlopende_beleggingen` 2022 en 2023 hebben bronpad "10-K 0000798354-26-000009 · geen … op
  balansdatum". Dat is de 10-K over 2025.

## Oorzaak

`_sec_filing` kiest de nieuwste 10-K met een jaarfeit rond het boekjaareinde. Een 10-K bevat balansen van twee
jaren, maar stromen over drie jaren en een mutatieoverzicht van het eigen vermogen met standen tot vier jaar terug
(beginsaldo van `StockholdersEquity`). Voor boekjaar X wint dus een 10-K van X+2 of later, zonder balans van X: bij
Fiserv 2022 de 10-K over 2025, via het beginsaldo op 2022-12-31. `sec_financials` vindt in die 10-K geen balanspost.
De nulregel (`_SEC_ZEROS`) ziet geen tag op balansdatum en neemt 0 op.

## Gewenst gedrag

1. **Standen uit een 10-K met die balans.** Voor een stand kiest `sec_financials` de nieuwste 10-K waarvan de eigen
   balansdatum (het laatste `end` van haar standfeiten) hooguit één boekjaar na de balansdatum ligt en die een
   standfeit op de balansdatum heeft: de 10-K over X of X+1. De datummarge is die van `_SEC_END_DAYS`. De nulregel
   voor standen kijkt naar dezelfde 10-K. Is er geen zo'n 10-K, dan neemt AIMM voor die stand niets op, ook geen 0.
2. **Stromen blijven zoals ze zijn:** de nieuwste 10-K met een jaarfeit rond het einde, dus de laatste presentatie.
3. Het bronpad noemt de 10-K waaruit de stand komt.
4. **Wat Erwin daarna ziet:** na de release toont het bevestigingsoverzicht van Fiserv minderheidsbelangen voor
   2021–2023 met een SEC-bronpad. Voorraden en kortlopende beleggingen noemen de 10-K van dat jaar of het jaar erna.
   In een nieuwe eerste analyse telt de EV/EBITDA-band meer dan twee jaren.

## Acceptatie

- Eén test in `backend/tests/test_sec_feiten.py`, naast `test_ongemapt_bewijs_van_aanwezigheid_blokkeert_een_nul`:
  - normaal geval: boekjaar 2023. De 10-K over 2024 heeft `MinorityInterest` op 31 december 2023. De 10-K over
    2025 heeft een stroom over 2023 en een `StockholdersEquity`-stand op 31 december 2023. Minderheidsbelangen komen
    uit de 10-K over 2024;
  - faalgeval: met alleen de 10-K over 2025 komt er geen nul voor voorraden.
- `sh scripts/verify-sec-feiten-live.sh --acceptatie` controleert daarnaast in het bevestigingsoverzicht van Fiserv
  minderheidsbelangen op 2023-12-31: gelijk aan `us-gaap:MinorityInterest` op 2023-12-31 in 10-K 0000798354-25-000047
  (SEC companyfacts, tolerantie 0), met die 10-K in het bronpad. De bestaande controles voor 2025 blijven.
- `sh scripts/check.sh` slaagt, net als de integratietests die `sh scripts/verify-select.sh main` noemt.

## Beschermde invarianten

- Resultaat vóór belasting en andere stromen komen uit dezelfde 10-K als nu.
- Leaseafleiding uit het plan van de vorige 10-K blijft zoals zij is.
- Een EODHD- of ESEF-waarde gaat nog steeds voor; SEC vult alleen aan.
- Bestaande snapshots en analyses veranderen niet.

## Buiten deze opdracht

- De aandelenstand bij een gebroken boekjaar (eigen bugfix `aandelenstand-gebroken-boekjaar`).
- De live-proef SEC en haar filter op `ontbreekt` (todo, trigger: de volgende wijziging aan dat script).
- De trage marktimport van Fiserv (17,4 min) en de 503 van het register (waarnemingen in de todo).

## Reparatie

- Een oud beginsaldo van `StockholdersEquity` liet een 10-K zonder de gevraagde balans winnen. De nulregel gebruikte vervolgens de tags uit diezelfde 10-K.
- `sec_financials` selecteert voor balansposten en hun nulwaarden de nieuwste 10-K met een stand binnen `_SEC_END_DAYS` van de doeldatum en een eigen balansdatum hooguit één boekjaar plus die marge later. Zonder zo'n 10-K vervalt de balansaanvulling. Het bronpad vermeldt de geselecteerde 10-K. Stroomfeiten en leaseafleiding volgen hun bestaande selectie.
- `test_standen_komen_uit_een_10k_met_de_balans` legt voor 2023 vast dat minderheidsbelangen en de voorraadnul uit de 10-K over 2024 komen, dat het resultaat vóór belasting uit de 10-K over 2025 komt en dat die laatste 10-K alleen geen voorraadnul oplevert.
- De live-proef controleert in het bevestigingsoverzicht van Fiserv het SEC-bedrag van 651.000.000 USD op 31 december 2023, met bronpad `10-K 0000798354-25-000047 · us-gaap:MinorityInterest · 2023-12-31`.

<!-- promptmanager-loop-run-trace run=367 -->
### Runspoor looprun #367

Dit runspoor vat het opgeslagen bewijs van looprun #367 in PromptManager samen. Het detailbewijs staat bij die run in PromptManager, met het runnummer als sleutel, voor zover bewaard en toegankelijk. Het spoor bevat geen controlelogs, prompts of streamuitvoer, bevat geen nieuw AI-oordeel en beoordeelt of wijzigt eerdere tekst in dit verslag niet.

#### Run

- Runnummer: 367
- Keten: `Bugfixlus`
- Branch: `delivery/run-367-sec-balans-juiste-10k` (bronbranch `main`)
- Gecontroleerde versie van de geaccepteerde release: inhoud `ec575140f2a8`, spec `f68cf25b623f`

#### Release

- Releasecommit: `fabfc9aa01ef`
- Mergecommit: `4adbfbb79b30`
- Gedeployde commit: `4adbfbb79b30`
- Back-upverwijzing: `[pad weggelaten] (hostpad van de Docker Engine)`
- Eerdere releases, afwijzingen en terugdraaiingen in deze run: geen

#### Controles

- Testdienst gedraaid: `sh scripts/check.sh`, `tests/test_aanbevelingsopdracht_integration.py`, `tests/test_activiteit.py`, `tests/test_boekjaren_integration.py`, `tests/test_document_delete_integration.py`, `tests/test_document_text_integration.py`, `tests/test_document_url_integration.py`, `tests/test_document_volledig_verwijderen_integration.py`, `tests/test_documentcijfers_integration.py`, `tests/test_documents_integration.py`, `tests/test_eerste_analyse_integration.py`, `tests/test_esef_import_integration.py`, `tests/test_esef_leidend_integration.py`, `tests/test_evidence_integration.py`, `tests/test_identity_integration.py`, `tests/test_import_http_integration.py`, `tests/test_keuze_snapshot_integration.py`, `tests/test_market_integration.py`, `tests/test_marktgegevens_integration.py`, `tests/test_marktinvoer_integration.py`, `tests/test_nieuwe_analyse_integration.py`, `tests/test_reporting_identity_integration.py`, `tests/test_runopslag_integration.py`, `tests/test_sec_feiten_integration.py`, `tests/test_security_delete_integration.py`, `tests/test_seed_integration.py`, `tests/test_snapshot_analyse_verwijderen_integration.py`, `tests/test_snapshot_http_integration.py`, `tests/test_waarneming_integration.py`
- Opdracht `sh scripts/check.sh 7721ae2e1ee43d80c031f9def138e72f467c8983`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `ec575140f2a8`, spec `f68cf25b623f`
- Opdracht `docker compose run --build --rm test pytest -m integration -n auto -p no:cacheprovider tests/test_aanbevelingsopdracht_integration.py tests/test_activiteit.py tests/test_boekjaren_integration.py tests/test_document_delete_integration.py tests/test_document_text_integration.py tests/test_document_ur…`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `ec575140f2a8`, spec `f68cf25b623f`
- Eerdere controlerondes: 0

#### Reviews

- Reviewronde 1: rol `Bugfix: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel PASS, score 9, gecontroleerde versie inhoud `ec575140f2a8`, spec `f68cf25b623f`, bevindingen: 1
  - laag: Voor de SEC-aanvulling van Starbucks op 29 september 2024 kiest AIMM de 10-K over 2024 met dezelfde bedragen, omdat de voorgeschreven laatste standdatum door een \[SEC-raming voor 27 september 2026\](https://data.sec.gov/api/xbrl/companyconcept/CIK0000829224/us-gaap/RestructuringAndRelatedCostExpecte…
  - Tegelijk met de controles (item #6864): controles green in 97 s, review in 234 s

#### Acceptatieproeven

- Versie `fabfc9aa01ef`: ONVOLLEDIG

#### Eigenaarsbesluiten

- 2026-12-08 16:44:46: release geaccepteerd

Onveilig detail, zoals een geheime waarde of een absoluut lokaal pad, is weggelaten.
