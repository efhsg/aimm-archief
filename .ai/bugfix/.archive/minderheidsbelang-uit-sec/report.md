# Minderheidsbelang uit SEC zonder balansregel

**Status:** open
**Doel:** een Amerikaans aandeel komt zonder document en zonder AI-leesbeurt tot een bruikbaar minderheidsbelang als
SEC het bedrag levert, ook als het bedrijf geen aparte balansregel voor minderheidsbelangen heeft. GOOGL is proefgeval.
**Vereiste kwaliteit:** de [principes](../../../../CLAUDE.md#principes); permanent, generiek en robuust, en
[automatisch tot analyse](../../../../project/aimm_mvp.md#lokale-bedrijfsdata-als-analysebron): gestructureerde data gaat
vóór documenten. Bestaand mechanisme: `_SEC_MAPPINGS` en `_SEC_ZEROS` in `evidence/normalization.py`, met de
tagvolgorde van `TaxonomyMapping` (eerste tag met een feit wint). Geen nieuwe bron, geen extra aanroep, geen
UI-wijziging.
**Vastgelegd:** 9 december 2026, na de beoordeling van de GOOGL-import (besluit Erwin: "Altijd een permanente,
generieke en robuuste oplossing; geen documenten als het zonder kan").

## Symptoom

GOOGL, Bevestiging → Aandacht nodig: "Minderheidsbelangen op 31 dec 2025 · Jaarverslag 2025 nog niet gezocht ·
ontbrekend · telt niet". Het is het enige van de 19 nodige begrippen dat niet telt; Inrichten blijft op stap 3.
De SEC-levering van dezelfde import bevat het bedrag wel: 10-K `0001652044-26-000018` (ingediend 5 februari 2026),
`us-gaap:NoncontrollingInterestInVariableInterestEntity` = 3.400.000.000 USD op 31 december 2025 (4.200.000.000 op
31 december 2024).

## Oorzaak

De SEC-koppeling van `minderheidsbelangen` kent alleen `MinorityInterest` (`normalization.py:552`). Alphabet toont
geen aparte regel: de balans bestaat uit aandelen en agio, overige resultaten en winstreserves, samen 415.265 mln, en
het minderheidsbelang zit in het agio ("Sale of interest in consolidated entities" in die kolom). Het bedrag staat
alleen in de VIE-tag. De nulregel (`_SEC_ZEROS`) ziet die tag terecht als bewijs dat er een belang is, dus komt er
geen nul; maar de koppeling neemt het bedrag niet over. Het begrip blijft open en wacht op een document.

## Gewenst gedrag

1. **Voorwaardelijke terugval.** `MinorityInterest` gaat voor. Gebruik `NoncontrollingInterestInVariableInterestEntity`
   met de bestaande selectie en vindplaats alleen als Company Facts voor dezelfde 10-K, balansdatum en valuta
   `LiabilitiesAndStockholdersEquity` = `Liabilities` + `StockholdersEquity` levert. Anders houdt de VIE-tag de post open.
2. **Nulregel ongewijzigd.** Een andere tag met `MinorityInterest` of `NoncontrollingInterest` op balansdatum en zonder
   gekoppeld bedrag blijft een nul tegenhouden.
3. **Wat Erwin daarna ziet:** na **Bedrijfsdata importeren** bij GOOGL telt in Bevestiging "Minderheidsbelangen op
   31 dec 2025" met 3.400 mln USD uit SEC; "Aandacht nodig" heeft geen nodig begrip meer en Inrichten gaat naar
   Snapshot maken, zonder Documenten ophalen.

## Acceptatie

- In `backend/tests/test_sec_feiten.py`, binnen `test_ongemapt_bewijs_van_aanwezigheid_blokkeert_een_nul` (net-zero):
  VIE-waarde 34 geeft bij sluitende balans `minderheidsbelangen` 34 met de VIE-tag in de vindplaats. Bij ontbrekende
  of afwijkende balanstotalen blijft de post open. Met `MinorityInterest` 17 telt 17.
- `sh scripts/check.sh` slaagt, net als de integratietests die `sh scripts/verify-select.sh main` noemt.
- `sh scripts/verify-sec-feiten-live.sh --acceptatie`. Zet GOOGL (XNAS, US02079K3059) op stap 4, zonder snapshot.
  Toets via Bevestiging `minderheidsbelangen` op 2025-12-31 = 3.400.000.000 USD (exact, vindplaats
  10-K `0001652044-26-000018`, `us-gaap:NoncontrollingInterestInVariableInterestEntity`) en dat alle nodige begrippen
  van 2025 tellen. Erwin ziet **Snapshot maken** als huidige stap en in **Bevestiging** geen nodig begrip bij **Aandacht nodig**.

## Beschermde invarianten

- Fiserv blijft 17 mln (`MinorityInterest`); een aandeel zonder tag voor minderheidsbelangen blijft een SEC-nul geven.
- Opgeslagen leveringen, snapshots en runs veranderen niet.

## Buiten deze opdracht

- Redeemable minderheidsbelangen (`RedeemableNoncontrollingInterestEquityCarryingAmount`) optellen bij
  `MinorityInterest`: eerst zien bij welk aandeel het voorkomt.
- Dat Alphabets eigen vermogen (415.265 mln) het minderheidsbelang in het agio al bevat; in de rendementsnoemer telt
  het dan twee keer (0,8%).
- Documenten ophalen automatisch starten bij Inrichten.

## Reparatie

De nulregel herkende de VIE-tag als bewijs van aanwezigheid, terwijl de SEC-koppeling het bedrag
alleen uit `MinorityInterest` kon halen. De koppeling probeert nu daarna
`NoncontrollingInterestInVariableInterestEntity`. De gevonden waarde telt als de drie balanstotalen
op dezelfde datum en in dezelfde valuta binnen de geselecteerde 10-K exact sluiten. Anders houdt de
VIE-tag de post open via de bestaande nulregel.

De uitgebreide regressietest `test_ongemapt_bewijs_van_aanwezigheid_blokkeert_een_nul` toetst 34 met
de VIE-vindplaats, een open post bij ontbrekende of afwijkende totalen en voorrang voor 17 uit
`MinorityInterest`. Vóór de wijziging ontbrak 34. Met de wijziging slaagden alle 18 tests in
`test_sec_feiten.py`.

De live-proef kan nu GOOGL importeren en via Bevestiging het exacte SEC-bedrag, de vindplaats en de
bruikbaarheid van alle nodige begrippen van 2025 toetsen. Het script laat GOOGL zonder snapshot
staan en geeft een link naar het dossier.

<!-- promptmanager-loop-run-trace run=393 -->
### Runspoor looprun #393

Dit runspoor vat het opgeslagen bewijs van looprun #393 in PromptManager samen. Het detailbewijs staat bij die run in PromptManager, met het runnummer als sleutel, voor zover bewaard en toegankelijk. Het spoor bevat geen controlelogs, prompts of streamuitvoer, bevat geen nieuw AI-oordeel en beoordeelt of wijzigt eerdere tekst in dit verslag niet.

#### Run

- Runnummer: 393
- Keten: `Bugfixlus`
- Branch: `delivery/run-393-minderheidsbelang-uit-sec` (bronbranch `main`)
- Gecontroleerde versie van de geaccepteerde release: inhoud `c545e19ce005`, spec `29ccb6ba23c1`

#### Release

- Releasecommit: `d78a2f7d184f`
- Mergecommit: `d11e4849456b`
- Gedeployde commit: `d11e4849456b`
- Back-upverwijzing: `[pad weggelaten] (hostpad van de Docker Engine)`
- Eerdere releases, afwijzingen en terugdraaiingen in deze run: geen

#### Controles

- Testdienst gedraaid: `sh scripts/check.sh`, `tests/test_aanbevelingsopdracht_integration.py`, `tests/test_activiteit.py`, `tests/test_bevestiging_http_integration.py`, `tests/test_boekjaren_integration.py`, `tests/test_document_delete_integration.py`, `tests/test_document_text_integration.py`, `tests/test_document_url_integration.py`, `tests/test_document_volledig_verwijderen_integration.py`, `tests/test_documentcijfers_integration.py`, `tests/test_documents_integration.py`, `tests/test_eerste_analyse_integration.py`, `tests/test_esef_import_integration.py`, `tests/test_esef_leidend_integration.py`, `tests/test_evidence_integration.py`, `tests/test_herstel.py`, `tests/test_identity_integration.py`, `tests/test_import_http_integration.py`, `tests/test_keuze_snapshot_integration.py`, `tests/test_market_integration.py`, `tests/test_marktgegevens_integration.py`, `tests/test_marktinvoer_integration.py`, `tests/test_nieuwe_analyse_integration.py`, `tests/test_notes_integration.py`, `tests/test_onderbouwing_integration.py`, `tests/test_reporting_identity_integration.py`, `tests/test_runopslag_integration.py`, `tests/test_sec_feiten_integration.py`, `tests/test_security_delete_integration.py`, `tests/test_seed_integration.py`, `tests/test_sensitivity_integration.py`, `tests/test_snapshot_analyse_verwijderen_integration.py`, `tests/test_snapshot_http_integration.py`, `tests/test_waarneming_integration.py`
- Opdracht `sh scripts/check.sh 34f12c5d4fa38581280264bf7f4baba01d3c73be`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `c545e19ce005`, spec `29ccb6ba23c1`
- Opdracht `docker compose run --build --rm test pytest -m integration -n auto -p no:cacheprovider tests/test_aanbevelingsopdracht_integration.py tests/test_activiteit.py tests/test_bevestiging_http_integration.py tests/test_boekjaren_integration.py tests/test_document_delete_integration.py tests/test_document…`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `c545e19ce005`, spec `29ccb6ba23c1`
- Eerdere controlerondes: 0

#### Hoofdbranch

- Hoofdbranch `bacf5c0c9a16` samengevoegd vóór de review: merge `d78a2f7d184f`
- Controles op het samengevoegde resultaat (item #7290): uitkomst green

#### Reviews

- Reviewronde 1: rol `Bugfix: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel PASS, score 9, gecontroleerde versie inhoud `c545e19ce005`, spec `29ccb6ba23c1`, bevindingen: geen bevindingen
  - Tegelijk met de controles (item #7290): controles green in 101 s, review in 138 s

#### Acceptatieproeven

- Versie `d78a2f7d184f`: ONVOLLEDIG

#### Eigenaarsbesluiten

- 2026-12-09 04:22:37: release geaccepteerd

Onveilig detail, zoals een geheime waarde of een absoluut lokaal pad, is weggelaten.
