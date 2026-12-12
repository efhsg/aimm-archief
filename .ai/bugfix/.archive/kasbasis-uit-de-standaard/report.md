# Kasbasis uit de verslaggevingsstandaard

**Status:** open
**Methode met bron:** Onder IFRS staat de aflossing van leaseverplichtingen altijd in de financieringskasstroom
(IFRS 16.50(a); IAS 7.17(e)). Onder US GAAP staan betalingen voor operationele leases in de operationele kasstroom
(ASC 842-20-45-5(c)); alleen de aflossing van financieringsleases staat in de financieringskasstroom (ASC
842-20-45-5(a)). Kasconversie is vrije kasstroom gedeeld door nettowinst (McKinsey *Valuation*, Koller e.a.).
**Doel:** Elk boekjaar met tijdig bewijs uit de verslaggevingsstandaard krijgt een kasbasis. Dan rekent AIMM
voor elk EU- en VS-aandeel de gerealiseerde vrije kasstroom, de kasconversie en de kasbrugtoets uit het snapshot.
Nu blijven ze leeg, tenzij de leasepost zelf een financieringstag draagt.
**Vereiste kwaliteit:** de [principes](../../../../CLAUDE.md#principes), [codestandaard](../../../../.claude/rules/coding-standards.md)
en [testing.md](../../../../.claude/rules/testing.md); het bestaande mechanisme hergebruiken (`kasbasis` in
`analytics/rapportinvoer.py`, `gerealiseerd` in `analytics/kasbrug.py`, de vindplaats van een
ESEF- of SEC-bron); geen nieuw begrip, geen nieuwe bron, geen UI-wijziging.
**Vastgelegd:** 12 december 2026, uit bevinding M3 van de controle van ASML (analyse `2be2fcae`, snapshot `dc5b8083`,
11 december; [verslag](../../../../artifacts/controle/ASML-2026-12-11/verslag.md), lokaal).

## Symptoom

In de run van ASML is de kasconversie in alle zeven boekjaren "niet van toepassing", met de reden "Kasbasis van het
boekjaar is onbewezen". De aanbeveling schrijft daarom "gerealiseerde kasconversie ontbreekt" en weegt een
"ontbrekende kasbrug" mee in HOUDEN. Het snapshot heeft de posten wel. Voor 2025: operationele kasstroom 13.826,5
(ESEF, `ifrs-full:CashFlowsFromUsedInOperatingActivities`), capex 2.710,4 (ESEF), betaalde rente buiten CFO 114,5
(ESEF), leasebetalingen 88,7 (document, jaarverslag p. 292) en nettowinst 10.213,0 (ESEF). Het rendement op kapitaal
rekent al (92,8% in 2025).

## Oorzaak

`kasbasis` bewijst `leasebetalingen_buiten_cfo` alleen als de bron van `leasebetalingen` een van de tags in
`FINANCIERINGSTAGS` draagt. ASML tagt die post niet in ESEF; de waarde komt uit het jaarverslag. Zonder kasbasis
geeft `gerealiseerd` geen vrije kasstroom, en dus geen kasconversie en geen kasbrugtoets.

## Gewenst gedrag

1. **Kasbasis uit de standaard.** Per boekjaar telt bewijs dat uiterlijk op de koersdatum van P0 beschikbaar was.
   Een ESEF-bron van `operationele_kasstroom` met `ifrs-full:` geeft `leasebetalingen_buiten_cfo` waar, met als
   vindplaats "IFRS 16.50(a)" en die bron. De SEC-nulpost voor `leasebetalingen` met "geen tag voor financiële
   leases in de 10-K" geeft onwaar, met als vindplaats "ASC 842-20-45-5" en die bron.
   Een getagde leasepost (`FINANCIERINGSTAGS`) blijft bewijs zoals nu en gaat voor. De waarde van `leasebetalingen`
   mag uit elke bron komen. Ontbreekt die waarde terwijl de leases buiten CFO staan, dan noemt `gerealiseerd` dat
   als reden (bestaand gedrag).
2. **Geen bewijs zonder standaard.** Zonder tijdig bewijs uit regel 1 blijft het boekjaar open zoals nu.

*Erwin ziet bij ASML in Aanbevelingen een kwaliteitstekst met kasconversie in plaats van "kasconversie ontbreekt",
en een kasbrugtoets met uitkomst in plaats van "kasbasis onbewezen".*

## Acceptatie

- `sh scripts/verify-kwartaalopening-uit-kwartaalbericht-live.sh --acceptatie` logt uit de eerste analyse voor het
  laatste boekjaar de kasbasis (waarde en vindplaats), de gerealiseerde vrije kasstroom, de kasconversie en de status
  van de kasbrugtoets. Voor ASML 2025 geldt binnen 0,5%: kasbasis waar met "IFRS 16.50(a)", vrije kasstroom
  13.826,5 − 2.710,4 − 114,5 − 88,7 = 10.912,9 en kasconversie 10.912,9 / 10.213,0 = 1,069 (vindplaats: de posten
  onder Symptoom, uit snapshot `dc5b8083`; het nieuwe snapshot moet dezelfde jaarposten hebben).
- `backend/tests/test_rapportinvoer.py`, door bestaande tests aan te passen of aan te vullen, per regel één normaal
  en één faalgeval: `ifrs-full` geeft waar, de SEC-nulpost geeft onwaar bij een operationele kasstroom uit EODHD,
  een getagde leasepost gaat voor. Alleen EODHD of bewijs na de koersdatum laat het jaar open.
- `sh scripts/check.sh` slaagt, net als de integratietests die `sh scripts/verify-select.sh main` noemt.

## Beschermde invarianten

- Bestaande snapshots en analyses veranderen niet; alleen een nieuwe analyse vult de kasbasis zo.
- Een expliciete `historische_kasbasis` van de agent, ook een lege, blijft staan.
- De kasdefinitie blijft "CFO − kascapex − rente en leases buiten CFO" (`kasbrug.DEFINITIE`).

## Buiten deze opdracht

- Kasconversie en rendement op kapitaal als vaste rij in Analyse of in het rapport; nu gaan ze alleen naar de
  aanbeveling.
- Of `leasebetalingen` uit een document alleen de aflossing of ook leaserente bevat.

## Reparatie

**Oorzaak.** `kasbasis` in `analytics/rapportinvoer.py` las alleen de bron van `leasebetalingen` en zocht daar
een tag uit `FINANCIERINGSTAGS`. Bewijs uit de verslaggevingsstandaard (een ESEF-CFO onder `ifrs-full:`, of de
SEC-nulpost "geen tag voor financiële leases in de 10-K") telde niet, dus bij ASML bleef elk boekjaar open.

**Wijziging.** `kasbasis` loopt nu een vaste rij regels af; per boekjaar wint de eerste met tijdig bewijs
(beschikbaar uiterlijk op de koersdatum van P0, zoals eerst):
1. een getagde leasepost (`FINANCIERINGSTAGS`) → waar, vindplaats als voorheen;
2. `STANDAARDBEWIJS`: een ESEF-bron van `operationele_kasstroom` met `ifrs-full:` → waar, vindplaats
   "IFRS 16.50(a) · esef: …"; de SEC-nulpost van `leasebetalingen` → onwaar, vindplaats "ASC 842-20-45-5 · sec: …".
`snapshotwaarden` verwijst naar de post van het bewijs. De waarde van `leasebetalingen` mag uit elke bron komen;
ontbreekt ze, dan noemt `gerealiseerd` dat (ongewijzigd). Een expliciete `historische_kasbasis` van de agent
blijft staan (`aanvulling` ongewijzigd); `kasbrug.DEFINITIE` is niet aangeraakt.

De live-proef `scripts/verify-kwartaalopening-uit-kwartaalbericht-live.sh` logt in de analysestap een regel
`KASBASIS <jaar> <waarde> · <vindplaats> · FCF … · KASCONVERSIE … · KASBRUG <status> …` en eist voor ASML 2025
kasbasis waar met "IFRS 16.50(a)", FCF 10.912,9 mln en kasconversie 10.912,9 / 10.213,0, elk binnen 0,5%.

**Bewijs.** `backend/tests/test_rapportinvoer.py::test_kasbasis_uit_de_verslaggevingsstandaard`, zes gevallen:
`ifrs-full`-CFO met lease uit EODHD geeft waar; SEC-nulpost met CFO uit EODHD geeft onwaar; getagde leasepost
gaat voor; alleen EODHD, een ESEF-CFO na de koersdatum en een SEC-nulpost na de koersdatum laten het jaar open.
Met de oude `rapportinvoer.py` falen de gevallen IFRS en SEC (2 failed, 13 passed); met de fix slaagt het
bestand (15 passed). `sh scripts/check.sh` gaf exit 0 (LAAG 1 GESLAAGD). De integratietests en de live-proef
heeft deze stap niet gedraaid.

### Herstel R1-F1

**Geschonden regel.** Een kasbasis die AIMM uit het eigen snapshot vult, is snapshotinvoer en vraagt geen reden
van de agent (`_valideer_variant`: "alleen wat AIMM nu uit het eigen snapshot vult … is automatisch verklaard").

**Oorzaak.** `_KasbrugContext.voorbereiden` in `application/eerste_analyse.py` zette de aanvulling met
`aannames.update(aanvulling(...))` in de aannames zelf, vóór `Runs.maak`. Daar gaf `aanvulling` dan niets meer
terug, dus herkende `_valideer_variant` de kasbasis niet als AIMM-aanvulling. Een vertrekpunt zonder kasbasis op
hetzelfde snapshot gaf zo bij elke poging "Gewijzigde variantvelden vereisen een reden: historische_kasbasis…".
Vóór deze fix gaf `kasbasis` bij ASML niets, dus trad het daar niet op.

**Wijziging.** `voorbereiden` toetst de kasbrug op een gevulde kopie (`{**aannames, **aanvulling(...)}`) en laat
de aannames zelf ongemoeid; `Runs.maak` vult en verklaart de aanvulling zoals bij elke run. Dit geldt ook voor
dividend en indexrij, die dezelfde route volgen. Geen ander pad zet de aanvulling vóór `Runs.maak`.

**Bewijs.** `backend/tests/test_eerste_analyse.py::test_herziening_bewaart_de_kasbasis_uit_het_eigen_snapshot`:
vertrekpunt zonder kasbasis, daarna een herziening op hetzelfde snapshot met een ESEF-CFO onder `ifrs-full:`. Zonder
de wijziging mislukt de opdracht na drie pogingen op de variantvelden van `historische_kasbasis`; met de wijziging is
ze gereed en draagt de nieuwe run de kasbasis met "IFRS 16.50(a)". `test_eerste_analyse.py`, `test_rapportinvoer.py`
en `test_kasbrug.py`: 89 passed. `sh scripts/check.sh`: exit 0 (LAAG 1 GESLAAGD). Integratietests en live-proef heeft
deze stap niet gedraaid.

<!-- promptmanager-loop-run-trace run=480 -->
### Runspoor looprun #480

Dit runspoor vat het opgeslagen bewijs van looprun #480 in PromptManager samen. Het detailbewijs staat bij die run in PromptManager, met het runnummer als sleutel, voor zover bewaard en toegankelijk. Het spoor bevat geen controlelogs, prompts of streamuitvoer, bevat geen nieuw AI-oordeel en beoordeelt of wijzigt eerdere tekst in dit verslag niet.

#### Run

- Runnummer: 480
- Keten: `Bugfix`
- Branch: `delivery/run-480-kasbasis-uit-de-standaard` (bronbranch `main`)
- Gecontroleerde versie van de geaccepteerde release: inhoud `3e73762617d0`, spec `785a1107a17e`

#### Release

- Releasecommit: `18dd2167b49a`
- Mergecommit: `1bf694457f51`
- Gedeployde commit: `1bf694457f51`
- Back-upverwijzing: `[pad weggelaten] (hostpad van de Docker Engine)`
- Eerdere releases, afwijzingen en terugdraaiingen in deze run: geen

#### Controles

- Testdienst gedraaid: `sh scripts/check.sh`, `tests/test_eerste_analyse_integration.py`, `tests/test_market_integration.py`, `tests/test_marktgegevens_integration.py`, `tests/test_opening_peildatum.py`
- Testdienst hergebruikt van item #8584 (basis `801c9ce6ddb9`): `tests/test_aanbevelingsopdracht_integration.py`, `tests/test_activiteit.py`, `tests/test_boekjaren_integration.py`, `tests/test_document_delete_integration.py`, `tests/test_document_text_integration.py`, `tests/test_document_url_integration.py`, `tests/test_document_volledig_verwijderen_integration.py`, `tests/test_documentcijfers_integration.py`, `tests/test_documents_integration.py`, `tests/test_esef_import_integration.py`, `tests/test_esef_leidend_integration.py`, `tests/test_evidence_integration.py`, `tests/test_identity_integration.py`, `tests/test_import_http_integration.py`, `tests/test_keuze_snapshot_integration.py`, `tests/test_kwartaalopening_document.py`, `tests/test_marktinvoer_integration.py`, `tests/test_nieuwe_analyse_integration.py`, `tests/test_reporting_identity_integration.py`, `tests/test_runopslag_integration.py`, `tests/test_sec_feiten_integration.py`, `tests/test_security_delete_integration.py`, `tests/test_seed_integration.py`, `tests/test_sensitivity_integration.py`, `tests/test_snapshot_analyse_verwijderen_integration.py`, `tests/test_snapshot_http_integration.py`, `tests/test_tekstbegrippen.py`, `tests/test_waarneming_integration.py`
- Opdracht `sh scripts/check.sh 801c9ce6ddb9ff002b62e1003f0936257ac6ad59`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `3e73762617d0`, spec `785a1107a17e`
- Opdracht `docker compose run --build --rm test pytest -m integration -n auto -p no:cacheprovider tests/test_eerste_analyse_integration.py tests/test_market_integration.py tests/test_marktgegevens_integration.py tests/test_opening_peildatum.py`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `3e73762617d0`, spec `785a1107a17e`
- Eerdere controlerondes: 1

#### Hoofdbranch

- Hoofdbranch `f23008c305df` samengevoegd vóór de review: merge `801c9ce6ddb9`
- Controles op het samengevoegde resultaat (item #8584): uitkomst green

#### Reviews

- Reviewronde 1: rol `Bugfix: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel FAIL, score 6, gecontroleerde versie inhoud `c8bd102a97b9`, spec `785a1107a17e`, bevindingen: 2
  - hoog: Een herziening op hetzelfde snapshot moet de automatisch afgeleide kasbasis als snapshotinvoer kunnen opslaan, maar met de vijf ASML-jaarposten uit het rapport slaagde dezelfde herziening vóór de reparatie en mislukten daarna alle drie pogingen op ‘Gewijzigde variantvelden vereisen een reden’ voor …
  - laag: De live-proef toetst voor ASML 2025 alleen de kasbasis, vrije kasstroom en kasconversie, waardoor ‘ok’ geen bevestiging geeft dat de vijf afzonderlijke jaarposten overeenkomen met snapshot dc5b8083 zoals de acceptatie vereist.
  - Tegelijk met de controles (item #8584): controles green in 79 s, review in 261 s
- Reviewronde 2: rol `Bugfix: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel PASS, score 10, gecontroleerde versie inhoud `3e73762617d0`, spec `785a1107a17e`, bevindingen: geen bevindingen
  - Tegelijk met de controles (item #8591): controles green in 59 s, review in 163 s

#### Acceptatieproeven

- Versie `18dd2167b49a`: AKKOORD

#### Eigenaarsbesluiten

- 2026-12-12 01:55:54: release geaccepteerd

Onveilig detail, zoals een geheime waarde of een absoluut lokaal pad, is weggelaten.
