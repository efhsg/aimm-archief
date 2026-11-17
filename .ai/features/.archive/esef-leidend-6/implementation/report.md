# Bouwverslag: jaarsom over gemengde kwartalen (esef-leidend-6)

Datum: 18 november 2026. Scope: uitsluitend `.ai/features/.archive/esef-leidend-6/spec.md` met SHA-256
`1ae1333c6a364435ba2e54c694ab1c12f3e11febf86801a923c3e890a60dce11`.

## Bouw (commit f8d3138)

- `backend/src/aimm/evidence/completeness.py`: bronregel `esef-leidend-6` in
  `with_annual_sum`, na `esef-leidend-5`. Per kwartaal de beste waarde (`bevestigd`, anders één
  documentwaarde, anders één bruikbare EODHD-waarde), minstens één uit een document; het
  jaaranker mag dan ook een `leidend` EODHD-jaar zijn.
- `catalog.py`, `contracts.py`: `SOURCE_RULE` `esef-leidend-6`, `CATALOG_VERSION` 10.
- `backend/tests/test_jaarsom_gemengd.py`: Meetbare acceptatie 1, 2 en 4.
- `project/aimm_mvp.md`: noemt de regel.
- `scripts/verify-rapporten-zoeken-live.sh`: controleert capex en afschrijvingen 2025-Q1 tot en
  met -Q4 (Meetbare acceptatie 5).

## Herstel ronde 1 (commit d552faa)

- R1-F1: de jaarsommelding noemde bij een `bevestigd` kwartaal alleen die status. Nu staan de
  dragende bronsoorten erbij (`_mixed_source`), zoals Resultaat en Beoordeelbare acceptatie
  vragen. Uitvoer met de Ahold-bedragen uit de tests:
  `2025-Q1 eodhd 609000000, 2025-Q2 document 618000000, 2025-Q3 bevestigd (eodhd/document)
  578000000, 2025-Q4 document 759000000` en bij afschrijvingen
  `2025-Q3 bevestigd (eodhd/document) 885000000`. Geen nieuwe test: de meldtekst is
  presentatie (testing.md, letterlijke uitvoertekst).
- R1-F2: de live-proef is uitgevoerd; bewijs hieronder.

## Controles

- `uv run pytest -q tests/test_jaarsom_gemengd.py tests/test_kwartalen_automatisch.py`
  (in `backend/`), exit 0: 29 passed. `ruff format`, `ruff check --fix` en `mypy` op
  `completeness.py`: geen bevindingen.
- `sh scripts/verify-select.sh f8d3138`, exit 0, `artifacts/esef-leidend-6-verify-select.log`:
  selecteert `check.sh` en de integratiesuite; die draait de server in de lus.
- Acceptatietest eigenaar / Meetbare acceptatie 5:
  `DOCKER_HOST=unix:///run/pma-docker/docker.sock sh scripts/verify-rapporten-zoeken-live.sh`
  met `EODHD_API_KEY` en `CLAUDE_CODE_OAUTH_TOKEN` uit de `.env` van de worktree, op bronversie
  `d552faaa349766cdc56872b416d23c3672ebe853` met schone werkboom. Exit 0. Log:
  `artifacts/verify-rapporten-zoeken-live-20261117T231410Z.log` (verdwijnt met de
  runworktree). Duur 8 minuten 23 seconden. Beslissende uitvoer:

```text
REGEL|afschrijvingen_amortisatie|2025-Q1|leidend|ja
REGEL|afschrijvingen_amortisatie|2025-Q2|leidend|ja
REGEL|afschrijvingen_amortisatie|2025-Q3|bevestigd|ja
REGEL|afschrijvingen_amortisatie|2025-Q4|leidend|ja
REGEL|capex_totaal|2025-Q1|leidend|ja
REGEL|capex_totaal|2025-Q2|leidend|ja
REGEL|capex_totaal|2025-Q3|bevestigd|ja
REGEL|capex_totaal|2025-Q4|leidend|ja
Sleutel en token niet gevonden
VERIFICATIE GESLAAGD: rapporten zoeken bij Ahold Delhaize; resultaat_voor_belasting 2025-Q1 tot en met 2025-Q4 uit de gevonden kwartaalberichten
```

Twee figure-runs van toegevoegde documenten eindigden `mislukt` ("het document heeft meer dan
300.000 tekens"); ze dragen geen van de gecontroleerde kwartalen en het script slaagde.

Zelfcontrole: geen.

## Open punten

- `check.sh` en de integratiesuite zijn niet door deze stap gedraaid; dat doet de server.

<!-- promptmanager-loop-run-trace run=168 -->
## Runspoor looprun #168

Dit runspoor vat het opgeslagen bewijs van looprun #168 in PromptManager samen. Het detailbewijs staat bij die run in PromptManager, met het runnummer als sleutel, voor zover bewaard en toegankelijk. Het spoor bevat geen controlelogs, prompts of streamuitvoer, bevat geen nieuw AI-oordeel en beoordeelt of wijzigt eerdere tekst in dit verslag niet.

### Run

- Runnummer: 168
- Keten: `Implementation loop`
- Branch: `delivery/run-168-esef-leidend-6` (bronbranch `main`)
- Gecontroleerde versie van de geaccepteerde release: inhoud `e4837b533c13`, spec `1ae1333c6a36`

### Release

- Releasecommit: `6bc31574c420`
- Mergecommit: `79489bde7a7d`
- Gedeployde commit: `79489bde7a7d`
- Back-upverwijzing: `[pad weggelaten] (hostpad van de Docker Engine)`
- Eerdere releases, afwijzingen en terugdraaiingen in deze run: geen

### Controles

- Opdracht `sh scripts/check.sh`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `e4837b533c13`, spec `1ae1333c6a36`
- Opdracht `docker compose run --build --rm test`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `e4837b533c13`, spec `1ae1333c6a36`
- Eerdere controlerondes: 1

### Reviews

- Reviewronde 1: rol `[Loop] Review`, provider `codex`, model aangevraagd `gpt-6.1-sol`, uitgevoerd gpt-6.1-sol, oordeel FAIL, score 7, gecontroleerde versie inhoud `706255d11f22`, spec `1ae1333c6a36`, bevindingen: 2
  - hoog: De jaarsommelding vermeldt bij bevestigde kwartalen alleen de status ‘bevestigd’ als bron, bijvoorbeeld ‘2025-Q3 bevestigd 578000000’ bij acceptatiegeval 1, waardoor de vereiste bronvermelding per kwartaal uit Resultaat en Beoordeelbare acceptatie ontbreekt; vermeld de dragende bronsoorten.
  - hoog: Voor de verplicht uit te voeren live-proef ontbreekt uitvoeringsbewijs op deze branch: het implementatieverslag bevat geen vermelding van deze feature, het featureverslag ontbreekt en artifacts bevat geen bijbehorend live-log, zodat exit 0 en de acht vereiste bruikbare kwartalen uit acceptatiecrite…
  - Tegelijk met de controles (item #2267): controles green in 210 s, review in 90 s
- Reviewronde 2: rol `[Loop] Review`, provider `codex`, model aangevraagd `gpt-6.1-sol`, uitgevoerd gpt-6.1-sol, oordeel PASS, score 9, gecontroleerde versie inhoud `e4837b533c13`, spec `1ae1333c6a36`, bevindingen: geen bevindingen
  - Tegelijk met de controles (item #2272): controles green in 195 s, review in 99 s

### Acceptatieproeven

- Versie `6bc31574c420`: AKKOORD

### Eigenaarsbesluiten

- 2026-11-18 00:36:36: release geaccepteerd, archiveren gekozen

Onveilig detail, zoals een geheime waarde of een absoluut lokaal pad, is weggelaten.
