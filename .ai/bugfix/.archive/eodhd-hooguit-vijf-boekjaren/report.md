# EODHD vult hooguit vijf boekjaren aan

**Status:** open
**Doel:** een aandeel zonder ESEF krijgt evenveel boekjaren als het ESEF-venster (`_REPORT_YEARS`, vijf), zodat de eerste analyse
een vraag aan het model stelt die past. Nu blokkeert de lange EODHD-historie de eerste analyse van elk aandeel zonder
ESEF, zoals Apple; zonder analyse is er geen prijsoordeel.
**Vereiste kwaliteit:** de [principes](../../../../CLAUDE.md#principes). Hergebruik de bestaande grens van ESEF
(`_REPORT_YEARS` in `backend/src/aimm/evidence/api.py`); geen nieuwe instelling. `derive_fiscal_years` en de teksten
die de regel beschrijven veranderen (canonical-validatie: rij Boekjaren en §Boekjaren en verslagperioden;
`ARCHITECTURE.md`; de docstring); de live-proef van spec 50 krijgt één controle erbij. Specreview 293 review_1
verwerkt.
**Vastgelegd:** 8 december 2026, uit de [tweede breedteproef](../../../../project/evaluaties/breedteproef-2.md),
bevinding 2 (besluit Erwin: "Stap 1 als bugfix").

## Symptoom

De eerste analyse van Apple mislukte: "Input exceeds the maximum length of 1048576 characters". Apple kreeg 42
boekjaren uit EODHD (1985–2026) en een snapshot van 784 waarden (479 kB JSON; Diageo 207 kB, Novo 113 kB). Nestlé
kreeg in de proef van spec 50 de boekjaren 1998–2025.

## Oorzaak

Spec 50 laat EODHD zonder ESEF élk jaareinde als boekjaar aanvullen (`derive_fiscal_years`, de lus over
`eodhd_year_ends`). Met ESEF komen er hooguit zes: de nieuwste vijf filings (`_REPORT_YEARS`) met hun vergelijkende
cijfers. Het snapshot neemt elke EODHD-waarde van elk boekjaar op, en de aannamestap stuurt snapshot en
boekjaarhistorie onbegrensd mee.

## Gewenst gedrag

1. Zonder ESEF-boekjaar telt `derive_fiscal_years` alleen de nieuwste `_REPORT_YEARS` EODHD-jaareinden. Met ESEF
   blijft de regel van nu: alleen EODHD-jaareinden na het nieuwste ESEF-boekjaar.
2. **Wat Erwin daarna ziet:** bij Nestlé noemt Bevestiging "Boekjaren 2021–2025 uit EODHD".

## Acceptatie

- Eén rekenkerntest: zes EODHD-jaareinden zonder ESEF geven de nieuwste vijf boekjaren; met ESEF blijven de
  EODHD-jaren na het nieuwste ESEF-boekjaar gelijk.
- `sh scripts/check.sh` slaagt, net als de integratietests die `sh scripts/verify-select.sh main` noemt.
- `sh scripts/verify-boekjaren-uit-eodhd-live.sh --acceptatie` toetst ook dat Nestlé precies de boekjaren 2021–2025
  heeft (labels uit Bevestiging). Erwin opent in de acceptatieomgeving **Nestlé → Bevestiging** en ziet
  "Boekjaren 2021–2025 uit EODHD".

## Beschermde invarianten

- Een aandeel met ESEF houdt dezelfde boekjaren, rekenvaluta en snapshotwaarden.
- De rekenvaluta komt nog steeds uit het nieuwste boekjaar.

## Buiten deze opdracht

- Begrenzing van snapshot of vraag zelf; met vijf boekjaren past de vraag (Diageo, zeven boekjaren, slaagde).
- De andere bevindingen uit de tweede breedteproef.
- Of de eerste analyse van Apple daarna slaagt: de verwachting is ja (vijf in plaats van 42 boekjaren; Diageo slaagde
  met zeven); dat toont de volgende proef van Apple.

## Reparatie

Zonder ESEF-boekjaar gebruikte `derive_fiscal_years` alle EODHD-jaareinden. De rekenkern selecteert
in dat geval nu de nieuwste `_REPORT_YEARS` unieke jaareinden vóór het afleiden van de perioden.
Met ESEF blijft de bestaande marge van zeven dagen na het nieuwste ESEF-boekjaar gelden. De
docstrings, architectuurbeschrijving en canonical-validatie beschrijven dezelfde bronregel.

De rekenkerntest `test_eodhd_beperkt_de_boekjaren_alleen_zonder_esef` voert zes jaareinden in
omgekeerde volgorde in. Zonder ESEF verwacht hij de nieuwste vijf, waar de oude code alle zes
teruggaf. Met een ouder ESEF-boekjaar verwacht hij dat alle zes EODHD-jaareinden meetellen.
De live-proef controleert voor Nestlé de volledige lijst boekjaarlabels 2021–2025 uit Bevestiging
en verwijst rechtstreeks naar dat tabblad.

De begrensde kalender kon op een oudere peildatum alle afgesloten EODHD-boekjaren missen.
Als die kalender alleen EODHD bevat en er op de peildatum nog geen boekjaar uit meetelt,
leidt de valutabepaling het label en de bron af uit de opgeslagen EODHD-jaareinden tot en
met de peildatum. Ze gebruikt daarvoor dezelfde boekjaarafleiding als de actuele kalender.

De bestaande test `test_rekenvaluta_uit_beide_eodhd_jaarrijen_op_peildatum` gebruikt nu zes
jaareinden. Op 1 december 2021 verwacht hij de valuta en het label van boekjaar 2020, waar
de begrensde kalender een onbekend boekjaar gaf. De test controleert ook een peildatum
binnen het venster, een peildatum precies op een jaareinde met verschillende rijvaluta's
en een peildatum vóór het eerste jaareinde.

De selectie vóór de periodeafleiding verschoof de begindatum van het eerste behouden
boekjaar als het voorafgaande jaareinde afweek. `current_choices` liet een opgeslagen keuze
voor een stroom daardoor vervallen. `derive_fiscal_years` past de vijfjaarsgrens nu toe na
het afleiden van de perioden en labels, zodat het venster alleen bepaalt welke jaren meetellen.
De docstring, architectuurbeschrijving en canonical-validatie vermelden die volgorde.

De bestaande test `test_eodhd_beperkt_de_boekjaren_alleen_zonder_esef` gebruikt nu 30 december
2020 als oudste jaareinde. Hij controleert dat de vijf nieuwste jaren meetellen en dat
boekjaar 2021 op 31 december 2020 begint, de begindatum waarop de opgeslagen keuze berust.

<!-- promptmanager-loop-run-trace run=355 -->
### Runspoor looprun #355

Dit runspoor vat het opgeslagen bewijs van looprun #355 in PromptManager samen. Het detailbewijs staat bij die run in PromptManager, met het runnummer als sleutel, voor zover bewaard en toegankelijk. Het spoor bevat geen controlelogs, prompts of streamuitvoer, bevat geen nieuw AI-oordeel en beoordeelt of wijzigt eerdere tekst in dit verslag niet.

#### Run

- Runnummer: 355
- Keten: `Bugfixlus`
- Branch: `delivery/run-355-eodhd-hooguit-vijf-boekjaren` (bronbranch `main`)
- Gecontroleerde versie van de geaccepteerde release: inhoud `53a6bf20a6be`, spec `1f6ba82ad659`

#### Release

- Releasecommit: `16b82bdafb0d`
- Mergecommit: `6093dd037181`
- Gedeployde commit: `6093dd037181`
- Back-upverwijzing: `[pad weggelaten] (hostpad van de Docker Engine)`
- Eerdere releases, afwijzingen en terugdraaiingen in deze run: geen

#### Controles

- Testdienst gedraaid: `sh scripts/check.sh`, `tests/test_aanbevelingsopdracht_integration.py`, `tests/test_boekjaren_integration.py`, `tests/test_document_delete_integration.py`, `tests/test_document_text_integration.py`, `tests/test_document_url_integration.py`, `tests/test_document_volledig_verwijderen_integration.py`, `tests/test_documentcijfers_integration.py`, `tests/test_documents_integration.py`, `tests/test_eerste_analyse_integration.py`, `tests/test_esef_import_integration.py`, `tests/test_esef_leidend_integration.py`, `tests/test_evidence_integration.py`, `tests/test_identity_integration.py`, `tests/test_import_http_integration.py`, `tests/test_keuze_snapshot_integration.py`, `tests/test_market_integration.py`, `tests/test_marktgegevens_integration.py`, `tests/test_marktinvoer_integration.py`, `tests/test_nieuwe_analyse_integration.py`, `tests/test_reporting_identity_integration.py`, `tests/test_runopslag_integration.py`, `tests/test_security_delete_integration.py`, `tests/test_seed_integration.py`, `tests/test_snapshot_analyse_verwijderen_integration.py`, `tests/test_snapshot_http_integration.py`, `tests/test_waarneming_integration.py`
- Testdienst hergebruikt van item #6572 (basis `f209be369dbc`): geen
- Opdracht `sh scripts/check.sh f209be369dbce38aab207c52e9c6e2096a894a1b`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `53a6bf20a6be`, spec `1f6ba82ad659`
- Opdracht `docker compose run --build --rm test pytest -m integration -n auto -p no:cacheprovider tests/test_aanbevelingsopdracht_integration.py tests/test_boekjaren_integration.py tests/test_document_delete_integration.py tests/test_document_text_integration.py tests/test_document_url_integration.py tests/te…`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `53a6bf20a6be`, spec `1f6ba82ad659`
- Eerdere controlerondes: 2

#### Reviews

- Reviewronde 1: rol `Bugfix: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel FAIL, score 8, gecontroleerde versie inhoud `41bda5e65821`, spec `1f6ba82ad659`, bevindingen: 1
  - hoog: Bij zes EODHD-jaareinden van 2020 tot en met 2025 zonder ESEF hoort een snapshot op 1 december 2021 de rekenvaluta CHF uit boekjaar 2020 te krijgen als beide jaarrijen CHF vermelden, maar de reparatie verwijdert 2020 voordat '\_calculation' op de peildatum filtert, waardoor het snapshot een onbekend…
  - Tegelijk met de controles (item #6558): controles green in 93 s, review in 74 s
- Reviewronde 2: rol `Bugfix: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel FAIL, score 8, gecontroleerde versie inhoud `bce3349e8643`, spec `1f6ba82ad659`, bevindingen: 1
  - hoog: Bij zes EODHD-jaareinden zonder ESEF, met 30 december 2020 gevolgd door 31 december in 2021–2025, hoort een opgeslagen omzetkeuze voor het behouden boekjaar 2021 te blijven gelden, maar doordat de reparatie vóór de periodeafleiding afkapt, verspringt de begindatum van 31 december 2020 naar 1 januar…
  - Tegelijk met de controles (item #6572): controles green in 92 s, review in 153 s
- Reviewronde 3: rol `Bugfix: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel PASS, score 10, gecontroleerde versie inhoud `53a6bf20a6be`, spec `1f6ba82ad659`, bevindingen: geen bevindingen
  - Tegelijk met de controles (item #6589): controles green in 75 s, review in 95 s

#### Acceptatieproeven

- Versie `16b82bdafb0d`: AKKOORD

#### Eigenaarsbesluiten

- 2026-12-08 03:09:31: release geaccepteerd

Onveilig detail, zoals een geheime waarde of een absoluut lokaal pad, is weggelaten.
