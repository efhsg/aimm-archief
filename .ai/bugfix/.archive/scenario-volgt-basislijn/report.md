# Scenario volgt de basislijn: de agent geeft alleen op waar hij afwijkt

**Status:** open
**Doel:** een eerste analyse mislukt niet omdat de agent een basislijnwaarde niet herhaalt of er geen reden bij geeft.
Elk scenarioveld is herkenbaar als bewuste aanname van de agent of als aanname "volgt de basislijn" met de feiten als
bron; nooit een getal zonder herkomst.
**Vereiste kwaliteit:** de [principes](../../../../CLAUDE.md#principes), de
[codestandaard](../../../../.claude/rules/coding-standards.md) en [testing.md](../../../../.claude/rules/testing.md).
Hergebruik `basislijn` ([basislijn.py](../../../../backend/src/aimm/analytics/basislijn.py)), de herkomst per invoerpost in
[_run_input.py](../../../../backend/src/aimm/analytics/_run_input.py), de herstelronde van de eerste analyse
([eerste_analyse.py](../../../../backend/src/aimm/application/eerste_analyse.py) rond regel 587) en de weergave
"volgt de basislijn" ([aannames_beeld.py](../../../../backend/src/aimm/application/aannames_beeld.py)). Geen migratie,
geen nieuwe bron.
**Methode met bron:** geen nieuw rekenwerk; de basislijn blijft teller / netto_omzet over het laatste boekjaar of TTM.
**Vastgelegd:** 14 december 2026, Ahold Delhaize op aimm-dev.

## Symptoom

Eerste analyse `119b1080` van Ahold Delhaize (13 december) mislukte met
`scenarios[bescheiden tegenvaller].jaren[1].sbc_ratio vereist een waarde met een reden`.

- Poging 1: de agent liet `sbc_ratio` weg in elk scenariojaar; de controle meldde alle velden als "ontbreekt".
- Poging 2: de agent vulde ze in zonder reden; de controle meldde alleen `scenarios[negatief].jaren[1]`.
- Poging 3: de agent herstelde dat ene veld; de controle meldde het volgende. Geen pogingen meer.

De data was goed: het snapshot heeft `aandelengebaseerde_beloning` voor 2020–2025 en de basislijn gaf `sbc_ratio`
0,076% (2025: €70 mln / €92.352 mln), nagerekend met `basislijn` op het snapshot.

## Oorzaak

1. Een scenariojaar moet elk veld zelf opgeven, ook als het de basislijn volgt; een weggelaten veld valt niet terug op
   de basislijn.
2. `_aanname` in `_run_input.py` (regel 312) stopt bij het eerste veld zonder reden; de agent ziet per poging één
   fout, terwijl "ontbreekt" alle velden tegelijk meldt.

## Gewenst gedrag

1. **Weggelaten volgt de basislijn.** Laat de agent een scenarioveld weg en heeft de basislijn een waarde, dan krijgt
   het die waarde als aanname met vaste reden "volgt de basislijn: <regel>, <periode>" en de gebruikte feiten als
   bron. Zonder basislijnwaarde blijft het veld verplicht.
2. **Alle fouten tegelijk.** De controle verzamelt elk veld zonder waarde of reden en geeft ze in één melding terug.
3. **Doel van de agent.** De prompt zegt: scenario's verschillen op de drivers die het oordeel bepalen; geef die met
   reden op en laat de rest de basislijn volgen. Geen nieuwe regel.
4. **Rapport.** Toon per scenarioveld de herkomst (agentaanname of "volgt de basislijn"), ook bij gelijke waarden.

## Meetbare acceptatie

- `sh scripts/verify-select.sh` groen.
- Per regel één normaal en één faalgeval: een weggelaten veld met basislijnwaarde krijgt die waarde en reden; zonder
  basislijnwaarde volgt een fout. Twee velden zonder reden geven één melding met beide paden.

## Beschermde invarianten

- Een getal zonder feitverwijzing, berekening of reden komt nooit in de run.
- Een bewust opgegeven waarde van de agent gaat vóór de basislijn.
- Rekenversie en bestaande runs blijven gelijk.

## Acceptatie

`sh scripts/verify-proefset-live.sh --acceptatie --alleen AD.AS`

De eigenaar ziet een eerste analyse van Ahold Delhaize met advies of **geen oordeel** met reden, en in het rapport
`sbc_ratio` als "volgt de basislijn". Draai deze lus na [proef-door-de-proefagent](../../proef-door-de-proefagent/report.md),
anders negeert de hook `--alleen` en draait de volle proefset.

## Reparatie

De basislijn berekende `sbc_ratio`, `ebitmarge` en `capexratio` al. Ze ontbraken in de gedeelde lijst voor het
invoerschema en het aanvullen van scenariojaren. De controle stopte bij de eerste onvolledige aanname. Het
rapport leidde de herkomst af uit gelijke getallen.

De drie velden volgen nu bij weglaten de bestaande basislijn. De run bewaart per ingevuld jaarveld de regel
en periode als reden en bij de omzetverhoudingen de gebruikte teller en omzet met hun snapshotbronnen.
De herstelronde krijgt ontbrekende scenariovelden en onvolledige aannames samen. De prompt benoemt de
bepalende drivers. De scenariotabel gebruikt de opgeslagen herkomst en houdt gelijke waarden met verschillende
bronnen apart.

De regressietest in `test_basislijn.py` kreeg vóór de wijziging één van drie foutpaden en nu alle drie.
`test_eerste_analyse.py` bewijst met €70 mln en €92.352 mln dat een eigen SBC-raming en dezelfde basislijnwaarde
elk hun herkomst houden. `test_opening_peildatum.py` controleert de TTM-periode in de reden.

<!-- promptmanager-loop-run-trace run=548 -->
### Runspoor looprun #548

Dit runspoor vat het opgeslagen bewijs van looprun #548 in PromptManager samen. Het detailbewijs staat bij die run in PromptManager, met het runnummer als sleutel, voor zover bewaard en toegankelijk. Het spoor bevat geen controlelogs, prompts of streamuitvoer, bevat geen nieuw AI-oordeel en beoordeelt of wijzigt eerdere tekst in dit verslag niet.

#### Run

- Runnummer: 548
- Keten: `Bugfix`
- Branch: `delivery/run-548-scenario-volgt-basislijn` (bronbranch `main`)
- Gecontroleerde versie van de geaccepteerde release: inhoud `854ccaa3e852`, spec `38516d5e34d7`

#### Release

- Releasecommit: `42c44f2408ce`
- Mergecommit: `18b9bad3362d`
- Gedeployde commit: `18b9bad3362d`
- Back-upverwijzing: `[pad weggelaten] (hostpad van de Docker Engine)`
- Eerdere releases, afwijzingen en terugdraaiingen in deze run: geen

#### Controles

- Testdienst gedraaid: `sh scripts/check.sh`, `tests/test_aanbevelingsopdracht_integration.py`, `tests/test_activiteit.py`, `tests/test_boekjaren_integration.py`, `tests/test_document_delete_integration.py`, `tests/test_document_text_integration.py`, `tests/test_document_url_integration.py`, `tests/test_document_volledig_verwijderen_integration.py`, `tests/test_documentcijfers_integration.py`, `tests/test_documents_integration.py`, `tests/test_eerste_analyse_integration.py`, `tests/test_esef_import_integration.py`, `tests/test_esef_leidend_integration.py`, `tests/test_evidence_integration.py`, `tests/test_identity_integration.py`, `tests/test_import_http_integration.py`, `tests/test_keuze_snapshot_integration.py`, `tests/test_kwartaalopening_document.py`, `tests/test_market_integration.py`, `tests/test_marktgegevens_integration.py`, `tests/test_marktinvoer_integration.py`, `tests/test_nieuwe_analyse_integration.py`, `tests/test_opening_peildatum.py`, `tests/test_reporting_identity_integration.py`, `tests/test_runopslag_integration.py`, `tests/test_sec_feiten_integration.py`, `tests/test_security_delete_integration.py`, `tests/test_seed_integration.py`, `tests/test_sensitivity_integration.py`, `tests/test_snapshot_analyse_verwijderen_integration.py`, `tests/test_snapshot_http_integration.py`, `tests/test_tekstbegrippen.py`, `tests/test_waarneming_integration.py`
- Opdracht `sh scripts/check.sh c139418b2f91d216f1f819c4227c63ab8879f5ab`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `854ccaa3e852`, spec `38516d5e34d7`
- Opdracht `docker compose run --build --rm test pytest -m integration -n auto -p no:cacheprovider tests/test_aanbevelingsopdracht_integration.py tests/test_activiteit.py tests/test_boekjaren_integration.py tests/test_document_delete_integration.py tests/test_document_text_integration.py tests/test_document_ur…`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `854ccaa3e852`, spec `38516d5e34d7`
- Eerdere controlerondes: 0

#### Reviews

- Reviewronde 1: rol `Bugfix: Review`, provider `codex`, model aangevraagd `gpt-6.3-astra`, uitgevoerd gpt-6.3-astra, oordeel PASS, score 7, gecontroleerde versie inhoud `854ccaa3e852`, spec `38516d5e34d7`, bevindingen: 2
  - middel: Bij een ontbrekende dividendvloer en twee scenarioaannames zonder reden bevat de eerste herstelprompt uitsluitend de dividendfout, doordat '\_aannames' vóór 'los\_op' stopt, terwijl alle drie de fouten tegelijk moeten worden gemeld om geen herstelpoging te verspillen.
  - middel: Bij een weggelaten 'overige\_nietkas' met ontbrekend resultaat vóór belasting in 2025 vermeldt de opgeslagen reden uitsluitend boekjaar 2025, terwijl de nagerekende basislijn als bronjaren 2021–2024 bewaart, waardoor de eigenaar een onjuiste herkomstperiode krijgt.
  - Tegelijk met de controles (item #9367): controles green in 85 s, review in 88 s

#### Acceptatieproeven

- Versie `42c44f2408ce`: AFKEUREN

#### Eigenaarsbesluiten

- 2026-12-14 11:51:45: release geaccepteerd

Onveilig detail, zoals een geheime waarde of een absoluut lokaal pad, is weggelaten.
