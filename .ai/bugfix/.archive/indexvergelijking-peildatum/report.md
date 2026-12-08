# Indexvergelijking met een eerdere peildatum

**Status:** open
**Doel:** de eerste analyse vergelijkt het rendement van het aandeel met dat van de index, als onderdeel van het
prijsoordeel. Nu is die vergelijking bij elk aandeel "niet vergelijkbaar": "De peildata van indexrendement en P0
verschillen." Gezien bij Novo Nordisk. Diageo en Air Liquide gaven dezelfde melding (breedteproef 2, bevinding 7),
maar hun indexpeildatum is niet vastgelegd; of zij onder deze bugfix vallen, is onbekend.
**Vereiste kwaliteit:** de [principes](../../../../CLAUDE.md#principes); KISS en YAGNI. Eén vergelijking in
`vergelijk_index` (`backend/src/aimm/analytics/returns.py`) en één zin in MVP A.8. Geen nieuw begrip, geen nieuw
scherm.
**Vastgelegd:** 8 december 2026, na de Novo-proef (besluit Erwin: "Twee aparte rapporten").

## Symptoom

De eerste analyse van Novo (P0 van 2026-12-07) gaf in alle vier scenario's "niet vergelijkbaar". Het indexrendement
had de peildatum 2026-11-16, de publicatiedag van de risicovrije rente.

## Oorzaak

`vergelijk_index` weigert als `index.peildatum != invoer.peildatum`. Het indexrendement draagt de publicatiedag van
zijn bron: een studie, een rentereeks of de laatste van rf en ERP. P0 draagt de dag van de laatste slotkoers. Die
twee vallen in de praktijk nooit samen. De algemene bronregel van de MVP eist "peildatum uiterlijk op de
analysepeildatum", niet dezelfde dag.

## Gewenst gedrag

1. **Index uiterlijk op de peildatum van P0.** `vergelijk_index` geeft alleen "niet vergelijkbaar" als de peildatum
   van het indexrendement na die van P0 ligt. De reden wordt "Het indexrendement is van na de peildatum van P0."
2. **MVP A.8:** "Vergelijk index en aandeel op dezelfde peildatum" wordt "Vergelijk index en aandeel met een
   indexrendement van uiterlijk de peildatum van P0".
3. **Rekenversie:** `CALCULATION_VERSION` gaat van 13 naar 14, omdat dezelfde invoer een andere uitkomst geeft.
   De tests die de versie letterlijk noemen, gaan mee naar 14.
4. **Wat Erwin daarna ziet:** in een nieuwe eerste analyse staat bij de indexvergelijking het verschil met de index
   ("vergelijkbaar"), of "beperkt vergelijkbaar" met reden als het langetermijnrendement ontbreekt. "Niet
   vergelijkbaar" komt alleen nog bij een indexrendement van na P0.

## Acceptatie

- `test_marge_en_indexvergelijking` in `backend/tests/test_analytics.py`:
  - normaal geval: een indexrendement van een dag vóór P0 geeft "vergelijkbaar";
  - faalgeval: een dag ná P0 geeft "niet vergelijkbaar".
  - Pas de bestaande assertie aan, maak geen nieuwe test.
- `sh scripts/check.sh` slaagt, net als de integratietests die `sh scripts/verify-select.sh main` noemt.

## Beschermde invarianten

- Opgeslagen analyses behouden hun uitkomst en rekenversie.
- "Beperkt vergelijkbaar" bij ontbrekend langetermijnrendement of een indexbeperking blijft zoals het is.

## Buiten deze opdracht

- De actualiteit van de aandelenrisicopremie (eigen bugfix `erp-nieuwste-publicatie`).
- Een marktbegrip dat op de importdag zelf verscheen, ligt na de koersdatum van P0 en blijft "niet vergelijkbaar".
  De structurele route is dat P van de marktimport de koersdatum van de laatste slotkoers wordt; die volgt alleen als
  een proef dit geval laat zien.
- De Novo-analyse na de release: die draait Claude Code daarna los, als waarneming (verwacht "beperkt vergelijkbaar",
  want het beleidspad heeft geen langetermijnrendement).
- Het ontbrekende uitkeringsrendement uit breedteproef 2, bevinding 7 ("Dividend: de bron moet uiterlijk op de
  koersdatum van P0 beschikbaar zijn").

## Reparatie

- De datumcontrole in `vergelijk_index` eiste dat de publicatiedag van het indexrendement samenviel met de koersdatum van P0. Daardoor viel ook een indexrendement van vóór P0 af.
- De controle wijst alleen indexrendement van na P0 af, met de reden “Het indexrendement is van na de peildatum van P0.” MVP A.8 volgt dezelfde regel. Nieuwe analyses krijgen rekenversie 14 en de bijbehorende versieasserties zijn bijgewerkt.
- De bestaande test `test_marge_en_indexvergelijking` verwacht bij één dag vóór P0 “vergelijkbaar” met een verschil van 2 procentpunt. Bij één dag na P0 verwacht de test “niet vergelijkbaar” met de nieuwe reden.

<!-- promptmanager-loop-run-trace run=363 -->
### Runspoor looprun #363

Dit runspoor vat het opgeslagen bewijs van looprun #363 in PromptManager samen. Het detailbewijs staat bij die run in PromptManager, met het runnummer als sleutel, voor zover bewaard en toegankelijk. Het spoor bevat geen controlelogs, prompts of streamuitvoer, bevat geen nieuw AI-oordeel en beoordeelt of wijzigt eerdere tekst in dit verslag niet.

#### Run

- Runnummer: 363
- Keten: `Bugfixlus`
- Branch: `delivery/run-363-indexvergelijking-peildatum` (bronbranch `main`)
- Gecontroleerde versie van de geaccepteerde release: inhoud `65362e8e1b75`, spec `6a8c7faa7be8`

#### Release

- Releasecommit: `621d1bd83b66`
- Mergecommit: `5127ba6c35a2`
- Gedeployde commit: `5127ba6c35a2`
- Back-upverwijzing: `[pad weggelaten] (hostpad van de Docker Engine)`
- Eerdere releases, afwijzingen en terugdraaiingen in deze run: geen

#### Controles

- Testdienst gedraaid: `sh scripts/check.sh`, `tests/test_aanbevelingsopdracht_integration.py`, `tests/test_activiteit.py`, `tests/test_boekjaren_integration.py`, `tests/test_document_delete_integration.py`, `tests/test_document_text_integration.py`, `tests/test_document_url_integration.py`, `tests/test_document_volledig_verwijderen_integration.py`, `tests/test_documentcijfers_integration.py`, `tests/test_documents_integration.py`, `tests/test_eerste_analyse_integration.py`, `tests/test_esef_import_integration.py`, `tests/test_esef_leidend_integration.py`, `tests/test_evidence_integration.py`, `tests/test_identity_integration.py`, `tests/test_import_http_integration.py`, `tests/test_keuze_snapshot_integration.py`, `tests/test_market_integration.py`, `tests/test_marktgegevens_integration.py`, `tests/test_marktinvoer_integration.py`, `tests/test_nieuwe_analyse_integration.py`, `tests/test_reporting_identity_integration.py`, `tests/test_runopslag_integration.py`, `tests/test_sec_feiten_integration.py`, `tests/test_security_delete_integration.py`, `tests/test_seed_integration.py`, `tests/test_sensitivity_integration.py`, `tests/test_snapshot_analyse_verwijderen_integration.py`, `tests/test_snapshot_http_integration.py`, `tests/test_waarneming_integration.py`
- Opdracht `sh scripts/check.sh 170d4789fb31a2695a8510284720aa390f62a248`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `65362e8e1b75`, spec `6a8c7faa7be8`
- Opdracht `docker compose run --build --rm test pytest -m integration -n auto -p no:cacheprovider tests/test_aanbevelingsopdracht_integration.py tests/test_activiteit.py tests/test_boekjaren_integration.py tests/test_document_delete_integration.py tests/test_document_text_integration.py tests/test_document_ur…`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `65362e8e1b75`, spec `6a8c7faa7be8`
- Eerdere controlerondes: 0

#### Hoofdbranch

- Hoofdbranch `ba04aacdcd8e` samengevoegd na de acceptatie: merge `621d1bd83b66`
- Controles op het samengevoegde resultaat (item #6815): uitkomst green; deze controles gaven de geaccepteerde release vrij

#### Reviews

- Reviewronde 1: rol `Bugfix: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel PASS, score 10, gecontroleerde versie inhoud `65362e8e1b75`, spec `6a8c7faa7be8`, bevindingen: geen bevindingen
  - Tegelijk met de controles (item #6803): controles green in 83 s, review in 67 s

#### Acceptatieproeven

- Versie `b792891c93ac`: AKKOORD

#### Eigenaarsbesluiten

- 2026-12-08 14:04:45: release geaccepteerd

Onveilig detail, zoals een geheime waarde of een absoluut lokaal pad, is weggelaten.
