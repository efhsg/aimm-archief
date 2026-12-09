# TTM zonder onmogelijke periodestart-eis

**Status:** open
**Methode met bron:** Trailing Twelve Months (TTM) telt vier opeenvolgende kwartaalstromen op tot de laatste kwartaalbalans en toetst de som van het laatste boekjaar aan het jaarcijfer uit dezelfde levering (CFA Institute, *Financial Statement Analysis*, Interim Reporting & TTM; Aswath Damodaran, *Investment Valuation*, H. 9, *Updating Numbers to Trailing 12 Months*).
**Doel:** TTM werkt weer op echte EODHD-leveringen voor elk aandeel met een kwartaalopening, zodat omzet, EBIT, afschrijvingen, capex, SBC en EV/EBITDA bij P0 niet stil terugvallen op het vorige boekjaar. Alphabet (`GOOGL`) en Ahold Delhaize (`AD`) zijn proefgevallen.
**Vereiste kwaliteit:** de [principes](../../../../CLAUDE.md#principes) en [codestandaard](../../../../.claude/rules/coding-standards.md); geen knellende bewijseis die echte leveringen blokkeert; KISS en YAGNI. Bestaande mechanismen: `_quarter_start` (`evidence/normalization.py:337-351`), `_quarter_chain`, `_ttm_quarters` en `_ttm_year_check` (`evidence/completeness.py:1543-1603`), `NORMALIZATION_VERSION`. Geen nieuw begrip, geen nieuwe bron, geen UI-wijziging.
**Vastgelegd:** 9 december 2026, uit [Audit fundament (AF-05)](../../../../artifacts/audit-fundament/2026-12-09/verslag.md).

## Symptoom

Spec 57 (`57-laatste-twaalf-maanden`) leverde TTM in synthetische tests, maar bij elke echte EODHD-levering valt TTM terug op het afgesloten boekjaar met `"TTM ontbreekt: kwartaalperioden van ... zijn niet bewezen aansluitend."`. In `artifacts/eodhd-validatie/raw/fundamentals-AD.AS.json` bevatten `Income_Statement.quarterly` en `Cash_Flow.quarterly` alleen `date` en `filing_date`, geen begindatumveld.

## Oorzaak

1. **Onmogelijke veldeis.** `_quarter_start` (`evidence/normalization.py:337-351`) zoekt uitsluitend naar `periodStart`/`periodEnd`, `period_start`/`period_end` of `startDate`/`endDate`. EODHD levert deze velden niet in `Financials.*.quarterly`, dus `period_start` is voor elke echte EODHD-kwartaalrij `None`.
2. **Blokkerende ketentoets.** `_quarter_chain` (`evidence/completeness.py:1549-1552`) eist `[r.period_start for r in quarters] == expected`, waardoor elke echte levering altijd op `None != expected` faalt.

## Gewenst gedrag

1. **Aansluitende EODHD-kwartaalsleutels.** In `_quarter_chain` (`evidence/completeness.py:1543-1552`) liggen vier oplopende sleutels t/m `end` telkens 75–110 dagen uiteen, bij TTM ook vanaf `prior`. De begindatum is optioneel. Behoud `_quarter_start` en het opgeslagen `period_start` om expliciete overlap af te wijzen.
2. **Kwartaalgrondslag en jaarsom.** Onderbouw per begrip de gebruikte kwartaalrijen als losse kwartalen met EODHD-documentatie voor die rijen of aansluiting op beschikbare primaire kwartaalcijfers. `_ttm_quarters` behoudt `350 <= (key - prior).days <= 380`. Voor `_ttm_year_check` eindigen vier aansluitende kwartaalrijen op de al gekoppelde EODHD-jaarsleutel van het laatste afgesloten boekjaar (Q4, `EODHD_KEY_DAYS = 7` bij ESEF). Hun som sluit binnen 0,5% aan op de jaarwaarde uit dezelfde levering. [Periodecontrole EODHD](../../../../project/price_quality_analysis/skill/eodhd.md#normaliseren-en-aansluiten).
3. **Boekjaarterugval per begrip met reden.** Een ontbrekende rij, ongeldige keten, onbewezen kwartaalgrondslag, jaarsomafwijking boven 0,5% of onbevestigd nultotaal leidt tot terugval met voorbehoud.
4. **Wat Erwin daarna ziet.** Bij een nieuw snapshot toont **Analyse** voor omzet en EV/EBITDA bij P0 `"twaalf maanden t/m {datum}"` zonder terugvalvoorbehoud zodra per maat aan de voorwaarden is voldaan. [Spec 57, Resultaat 2 en 5](../../../features/.archive/57-laatste-twaalf-maanden/spec.md#resultaat).

## Acceptatie

- In `backend/tests/test_opening_peildatum.py`, per regel één normaal en één faalgeval:
  - Vier bewezen rijen (punt 2) zonder periodevelden geven exact hun TTM-som t/m `2026-09-30`. De 52-wekenproef (`2024-12-30` t/m `2025-12-28`) bevat `2024-12-31`. De jaarsom t/m `2025-12-31` sluit aan zonder die rij.
  - Boekjaarterugval met voorbehoud bij een ontbrekend kwartaal (gat > 110 dagen), expliciete overlap of jaarsomafwijking boven 0,5%. YTD-rijen zonder periodevelden vallen ook bij een exact sluitende jaarsom terug.
- `sh scripts/check.sh` slaagt, net als de integratietests die `sh scripts/verify-select.sh main` noemt.
- `sh scripts/verify-ahold-keten-live.sh --acceptatie` met deze map bij `eersteanalyse` en `apitoon`: toont in het acceptatielog voor Ahold de TTM-uitkomst of de echte terugvalreden (niet langer `"niet bewezen aansluitend"` op ontbrekende `periodStart`).
- Bij één vooraf gevalideerde echte EODHD-levering met geldige multiple-invoer toont **Analyse** op een nieuw snapshot de verwachte TTM-einddatum voor omzet en EV/EBITDA bij P0. Gebruik GOOGL als de levering voldoet.

## Beschermde invarianten

- Bestaande snapshots en runs veranderen niet (`herhaal()` nul verschillen). Boekjaren, bevestiging, rekenvaluta en `projection.py` veranderen niet.

## Buiten deze opdracht

- TTM uit SEC 10-Q/10-K companyfacts; TTM voor belasting, rente, leases of K/W; wijzigingen aan `ev_posten` in `horizonbrug` (eigen bugfix `ev-brug-en-multiples-op-opening`).

## Reparatie

- De keten viel uit op ontbrekende begindatums. Bij een 52-wekenjaar viel ook de jaartoets uit, omdat die de werkelijke laatste dag zocht terwijl de Q4-rij op de gekoppelde EODHD-jaarsleutel staat.
- De ketentoets controleert de afstand tussen kwartaalsleutels en toetst meegeleverde begindatums op aansluiting. De jaartoets gebruikt de vier rijen tot en met de gekoppelde EODHD-jaarsleutel. Zonder begindatum kan een actieve documentwaarneming voor hetzelfde losse kwartaal de rij staven. De bestaande waarnemingsinvoer accepteert daarvoor een afgelopen kwartaal zoals `2026-Q3` voor de vijf TTM-stromen.
- De gerichte proeven in `test_opening_peildatum.py` tonen de exacte TTM-som zonder periodevelden, ook met `2024-12-31` vóór de vier rijen van het 52-wekenboekjaar. Ze tonen terugval bij een gat, opgegeven overlap, een afwijkende jaarsom en cumulatieve omzet bij een sluitende jaarsom. De integratieproef legde het primaire kwartaalbewijs vast via de bestaande waarnemingsinvoer en las de TTM-waarden terug uit de opgeslagen analyse. `herhaal()` gaf nul verschillen.
- De echte Ahold-levering gaf als terugvalredenen ontbrekend kwartaalbewijs voor omzet en EBIT, een afwijkende jaarsom voor afschrijvingen en SBC en een onbevestigde leveranciersnul voor capex. `eersteanalyse` en `apitoon` nemen de TTM-grondslag op in de uitvoer van de ketenproef.
- Met de echte Alphabet-levering en cijfers uit vier kwartaalberichten toonde Chromium op een nieuw snapshot bij omzet en EV/EBITDA bij P0 `twaalf maanden t/m 30 sep 2026`. De omzet was USD 471,098 miljard en EV/EBITDA 17,99× bij P0 USD 278,99. `herhaal()` gaf voor beide Alphabet-runs nul verschillen. [Q1](https://s206.q4cdn.com/479360582/files/doc_news/2026/Apr/29/attachments/2026q1-alphabet-earnings-release.pdf), [Q2](https://s206.q4cdn.com/479360582/files/doc_news/2026/Jul/22/attachments/2026q2-alphabet-earnings-release.pdf), [Q3](https://s206.q4cdn.com/479360582/files/doc_news/2026/Oct/28/attachments/2026q3-alphabet-earnings-release.pdf), [Q4](https://s206.q4cdn.com/479360582/files/doc_news/2026/Feb/04/attachments/2025q4-alphabet-earnings-release.pdf).

- Een snapshot moet het gebruikte kwartaalbewijs herleidbaar bewaren. De TTM-waarde bewaarde alleen de EODHD-optelling, waardoor een kwartaalbericht dat uitsluitend als bewijs diende definitief kon worden verwijderd. Nieuwe snapshots bewaren bij die optelling de gebruikte documentwaarnemingen uit zowel de TTM-periode als de jaartoets. Een waarneming die in beide toetsen meetelt, wordt één keer bewaard.
- De bestaande integratieproef gaf vóór deze wijziging HTTP 204 bij het verwijderen van het kwartaalbericht. Met de wijziging geeft de proef HTTP 200 met het snapshot als tegenhouder en blijft het oorspronkelijke bestand via dat snapshot opvraagbaar. De opgeslagen TTM-omzet en EV/EBITDA sluiten nog aan op de verwachte waarden en `herhaal()` geeft nul verschillen.

<!-- promptmanager-loop-run-trace run=407 -->
### Runspoor looprun #407

Dit runspoor vat het opgeslagen bewijs van looprun #407 in PromptManager samen. Het detailbewijs staat bij die run in PromptManager, met het runnummer als sleutel, voor zover bewaard en toegankelijk. Het spoor bevat geen controlelogs, prompts of streamuitvoer, bevat geen nieuw AI-oordeel en beoordeelt of wijzigt eerdere tekst in dit verslag niet.

#### Run

- Runnummer: 407
- Keten: `Bugfixlus`
- Branch: `delivery/run-407-ttm-zonder-periodestart` (bronbranch `main`)
- Gecontroleerde versie van de geaccepteerde release: inhoud `83a93400b793`, spec `8c60f2ffc73a`

#### Release

- Releasecommit: `5e0b7b1ae750`
- Mergecommit: `b43ba8612b2e`
- Gedeployde commit: `b43ba8612b2e`
- Back-upverwijzing: `[pad weggelaten] (hostpad van de Docker Engine)`
- Eerdere releases, afwijzingen en terugdraaiingen in deze run: geen

#### Controles

- Testdienst gedraaid: `sh scripts/check.sh`, `tests/test_aanbevelingsopdracht_integration.py`, `tests/test_activiteit.py`, `tests/test_boekjaren_integration.py`, `tests/test_document_delete_integration.py`, `tests/test_document_text_integration.py`, `tests/test_document_url_integration.py`, `tests/test_document_volledig_verwijderen_integration.py`, `tests/test_documentcijfers_integration.py`, `tests/test_documents_integration.py`, `tests/test_eerste_analyse_integration.py`, `tests/test_esef_import_integration.py`, `tests/test_esef_leidend_integration.py`, `tests/test_evidence_integration.py`, `tests/test_identity_integration.py`, `tests/test_import_http_integration.py`, `tests/test_keuze_snapshot_integration.py`, `tests/test_market_integration.py`, `tests/test_marktgegevens_integration.py`, `tests/test_marktinvoer_integration.py`, `tests/test_nieuwe_analyse_integration.py`, `tests/test_opening_peildatum.py`, `tests/test_reporting_identity_integration.py`, `tests/test_runopslag_integration.py`, `tests/test_sec_feiten_integration.py`, `tests/test_security_delete_integration.py`, `tests/test_seed_integration.py`, `tests/test_snapshot_analyse_verwijderen_integration.py`, `tests/test_snapshot_http_integration.py`, `tests/test_waarneming_integration.py`
- Testdienst hergebruikt van item #7473 (basis `e896e11fe845`): geen
- Opdracht `sh scripts/check.sh e896e11fe845ccdc532bd5d20f29b2bf3a4a6162`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `83a93400b793`, spec `8c60f2ffc73a`
- Opdracht `docker compose run --build --rm test pytest -m integration -n auto -p no:cacheprovider tests/test_aanbevelingsopdracht_integration.py tests/test_activiteit.py tests/test_boekjaren_integration.py tests/test_document_delete_integration.py tests/test_document_text_integration.py tests/test_document_ur…`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `83a93400b793`, spec `8c60f2ffc73a`
- Eerdere controlerondes: 1

#### Hoofdbranch

- Hoofdbranch `573dcec58769` samengevoegd na de acceptatie: merge `5e0b7b1ae750`
- Controles op het samengevoegde resultaat (item #7491): overgenomen van item #7482, de hoofdbranch bracht alleen Markdown

#### Reviews

- Reviewronde 1: rol `Bugfix: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel FAIL, score 7, gecontroleerde versie inhoud `d8300fec28f5`, spec `8c60f2ffc73a`, bevindingen: 1
  - hoog: De proef met de echte GOOGL-levering geeft USD 471,098 miljard TTM-omzet met kwartaalbewijs en valt zonder de Q3-waarneming terug op het boekjaar, terwijl de snapshotserialisatie nul documentverwijzingen bewaart en 'document\_blockers' daardoor een uitsluitend voor TTM gebruikt kwartaalbericht defin…
  - Tegelijk met de controles (item #7473): controles green in 82 s, review in 240 s
- Reviewronde 2: rol `Bugfix: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel PASS, score 10, gecontroleerde versie inhoud `83a93400b793`, spec `8c60f2ffc73a`, bevindingen: geen bevindingen
  - Tegelijk met de controles (item #7482): controles green in 92 s, review in 93 s

#### Acceptatieproeven

- Versie `2a7426e4fdd7`: AKKOORD

#### Eigenaarsbesluiten

- 2026-12-09 15:46:20: release geaccepteerd

Onveilig detail, zoals een geheime waarde of een absoluut lokaal pad, is weggelaten.
