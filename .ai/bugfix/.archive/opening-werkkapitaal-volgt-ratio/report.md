# Openingswerkkapitaal volgt de ratio

**Status:** open
**Methode met bron:** De investering in werkkapitaal is de werkkapitaalratio maal de omzetverandering: stand en
verhouding gebruiken dezelfde posten op hetzelfde balansmoment, zodat de mutatie alleen de omzetgroei volgt (Aswath
Damodaran, *Investment Valuation*, H. 10; McKinsey *Valuation*, Koller e.a., H. 9).
**Doel:** Geen analyse rekent in jaar 1 een kasstroom die alleen ontstaat doordat het openingswerkkapitaal op het
kwartaal staat en de werkkapitaalratio op het boekjaareinde. Dat geldt voor elk aandeel met een kwartaalopening.
**Vereiste kwaliteit:** de [principes](../../../../CLAUDE.md#principes), [codestandaard](../../../../.claude/rules/coding-standards.md)
en [testing.md](../../../../.claude/rules/testing.md); het bestaande mechanisme hergebruiken (`werkkapitaalratio * opening.omzet`
in `analytics/basislijn.py`); eerst wat weg kan; geen UI-wijziging.
**Vastgelegd:** 11 december 2026, uit de beoordeling van het analysescherm van ASML (analyse nr. 1, `2be2fcae`,
snapshot 11 december 2026, rekenversie 22). Dezelfde dag verbreed van één uitzondering naar elke kwartaalopening
(besluit Erwin).

## Symptoom

De analyse toont **4,17% kasrendement jaar 1**, terwijl de FCFE-referentie van dezelfde analyse €8,4 mrd is (1,85% van
de beurswaarde). De runinvoer verklaart het verschil:

| Post | Waarde | Vindplaats |
|---|---|---|
| `opening.werkkapitaal` | €6.730,4 mln | voorraden + vorderingen per 30-9-2026 (EODHD) − contractverplichtingen per 31-12-2025 (ESEF 23718, €16.006,3 mln) |
| `werkkapitaalratio` Basis, jaar 1–5 | −1,258% | basislijn: (11.429,3 + 4.166,0 − 16.006,3) / 32.667,3, alles per 31-12-2025 |
| `opening.omzet` | €39.473,5 mln | twaalf maanden t/m 30-9-2026 |

De projectie zet het werkkapitaal in jaar 1 op ratio × omzet (`analytics/projection.py:62-63`): −1,258% × €44,2 mrd
= −€0,56 mrd. Tegen de opening van €6,73 mrd is dat een kasinstroom van ongeveer €7,3 mrd in één jaar, zonder
bedrijfseconomische oorzaak. Bij ASML is de sprong gemeten; bij andere aandelen volgt hij uit de code.

## Oorzaak

De werkkapitaalratio rekent altijd met de balans van het laatste boekjaareinde (`analytics/basislijn.py:351-354`). Het
openingswerkkapitaal is bij een kwartaalopening de stand van dat kwartaal (`basislijn.py:400-402`,
`analytics/_run_input.py:497-546`). Stand en ratio lopen daardoor tot negen maanden uiteen: seizoen, groei binnen het
jaar en een post uit een andere bron worden in jaar 1 een kasstroom. Alleen de kwartaalopening met extra aftrek voor
contractverplichtingen volgt de ratio al, en daarop bestaat weer een uitzondering voor schulden aan leveranciers uit de
jaarbalans (`_run_input.py:501-507`). Die uitzondering gaf ASML de sprong.

## Gewenst gedrag

1. **Eén regel voor elke kwartaalopening.** `opening.werkkapitaal` is bij een kwartaalopening altijd
   `werkkapitaalratio * opening.omzet`, met of zonder contractpost en ongeacht waar de werkkapitaalposten vandaan
   komen. De herkomst noemt die regel en het boekjaareinde van de ratio; met extra aftrek blijft het voorbehoud
   "contractverplichtingen alleen per boekjaar". De tak voor de jaarposten vervalt. Een opening op het boekjaareinde
   en een eigen waarde van de agent blijven zoals nu. Een echte kwartaalstand die van de ratio afwijkt telt niet
   meer mee; dat is de prijs van één definitie. Alleen als de ratio onbruikbaar is (een jaarpost ontbreekt of de
   omzet is niet positief) blijft de opening de stand uit de posten van het kwartaal, met die reden in de herkomst.
   *Erwin ziet bij ASML onder Openingswaarden een werkkapitaal van ongeveer −€0,50 mrd en een kasrendement jaar 1
   zonder de eenmalige vrijval.*
2. **Rekenversie.** Verhoog `CALCULATION_VERSION` één stap.

## Acceptatie

- `sh scripts/verify-kwartaalopening-uit-kwartaalbericht-live.sh --acceptatie` opent ASML op 30 september 2026 en logt
  de eerste analyse; `opening.werkkapitaal` is daar `werkkapitaalratio * opening.omzet` uit dezelfde runinvoer
  (tolerantie 0,5%). Verwacht het script nog een stand uit de posten, pas het dan aan.
- `backend/tests/test_basislijn.py` en `backend/tests/test_werkkapitaal_jaarbalans.py`, door bestaande tests aan te
  passen, per regel één normaal en één faalgeval: een kwartaalopening geeft `werkkapitaalratio * opening.omzet` met
  en zonder contractpost, ook met schulden aan leveranciers uit de jaarbalans; een kwartaalopening met een onbruikbare
  ratio en een opening op het boekjaareinde houden de stand uit de posten. Een test die alleen een vervallen tak
  dekt, gaat weg.
- `sh scripts/check.sh` slaagt, net als de integratietests die `sh scripts/verify-select.sh main` noemt.

## Beschermde invarianten

- Bestaande snapshots en analyses veranderen niet; alleen een nieuwe analyse rekent met de nieuwe opening.
- Een opening op het boekjaareinde houdt exact haar werkkapitaal en herkomst.
- Het snapshot opent op het kwartaal zoals nu, met kas en schuld van dat kwartaal.

## Buiten deze opdracht

- Opruimen wat de stand niet meer nodig heeft: de terugval van een werkkapitaalpost op de jaarbalans, de vraag aan de
  lezer om die post in het kwartaalbericht en de eis van vijf posten voor een kwartaalopening. Dat wijzigt welke
  snapshots op een kwartaal openen en is een eigen opdracht.
- Een eigen werkkapitaalratio van de agent in een scenario (Negatief rekent hier met 5–8%).
- Een ratio per kwartaal, of contractverplichtingen uit het kwartaalbericht.

## Reparatie

**Oorzaak.** Twee routes vulden `opening.werkkapitaal` bij een kwartaalopening. `_vul_opening_in`
(`analytics/_run_input.py`) zette de kwartaalstand uit de posten, en met extra aftrek plus schulden aan
leveranciers uit de jaarbalans de stand min de aftrek. Alleen als hij niets zette, vulde de basislijn
`werkkapitaalratio * opening.omzet`. Zonder contractpost en in het ASML-geval won dus de stand.

**Wijziging.**
- `_vul_opening_in` laat het werkkapitaal van een kwartaalopening altijd aan de basislijn; de tak voor de
  jaarposten en de contractdatum per kwartaal vervallen. Bij operationele leases (geen basislijn) blijft de
  stand zoals nu. Een opening op het boekjaareinde en een eigen waarde van de agent blijven ongewijzigd.
- `basislijn` (`analytics/basislijn.py`): een kwartaalopening geeft `werkkapitaalratio * opening.omzet`, met
  of zonder contractpost. Het voorbehoud noemt het boekjaareinde van de ratio, met extra aftrek aangevuld
  met "contractverplichtingen alleen per boekjaar". Is de ratio onbruikbaar (jaarpost ontbreekt, omzet niet
  positief of geen openingsomzet), dan blijft de stand uit de kwartaalposten (min een eventuele aftrek), met
  die reden als voorbehoud. Het boekjaareinde houdt regel en waarde exact.
- `CALCULATION_VERSION` 22 → 23.
- `scripts/verify-kwartaalopening-uit-kwartaalbericht-live.sh` verwacht niet meer het voorbehoud van de
  jaarbalans. Het logt regel, ratio en openingsomzet en eist `werkkapitaalratio * opening.omzet` uit dezelfde
  runinvoer binnen 0,5%.

**Bewijs.**
- `test_werkkapitaal_jaarbalans.py::test_contractaftrek_met_leveranciers_uit_de_jaarbalans` faalt zonder de
  fix: het ASML-geval met contractpost en leveranciers uit de jaarbalans gaf de stand.
- `test_analyse_opent_op_het_kwartaal_en_noemt_de_jaarpost` dekt dat zonder contractpost.
- `test_basislijn.py::test_kwartaalopening_volgt_de_jaarverhouding_op_de_openingsomzet` draait met en
  zonder contractpost.
- Het faalgeval is `test_kwartaalopening_met_onbruikbare_ratio_houdt_de_stand`.
- `test_opening_peildatum.py` volgt de nieuwe regel. Bij operationele leases blijft de kwartaalstand.
- Lokaal: ruff, mypy en lint-imports slagen. `pytest -m "not integration"` geeft 700 passed. Het
  live-script is op syntax gecontroleerd (`sh -n`), niet gedraaid. De integratietests zijn niet gedraaid;
  geen ervan controleert het werkkapitaal.

### Herstel R1-F2

**Geschonden regel.** Bij een onbruikbare ratio blijft de opening de stand uit de kwartaalposten, "met die reden in
de herkomst". De terugval kwam uit de basislijn. Daardoor verdween de herkomst van de stand: balansdatums,
vindplaatsen, het voorbehoud voor jaarposten en de datum van de contractpost. Alleen de reden bleef over.

**Wijziging.**
- `_vul_opening_in` laat een kwartaalopening alleen aan de basislijn over als de ratio bruikbaar is: de
  basislijn van het snapshot heeft een `werkkapitaalratio` met waarde.
- Anders vult `_vul_opening_in` zelf de stand, langs de bestaande route met bronnen per balansmoment.
  Met extra aftrek trekt de stand de contractpost af, en die post houdt de datum van het boekjaareinde.
- Het voorbehoud komt uit `_standvoorbehoud` en noemt drie dingen: eerst de terugval (`RATIO_ONBRUIKBAAR`,
  nu een constante in `basislijn.py`), dan de posten uit de jaarbalans, en met contractregel "contractverplichtingen
  alleen per boekjaar".
- Zonder terugval blijft het voorbehoud bij operationele leases en bij een opening op het boekjaareinde
  letterlijk zoals het was.

**Bewijs.**
- `test_werkkapitaal_jaarbalans.py::test_contractaftrek_met_leveranciers_uit_de_jaarbalans` heeft een nieuw
  geval: de Ahold-proef met leveranciers uit de jaarbalans en een contractpost, zonder voorraden op het
  boekjaareinde.
- De test eist de stand min de contractpost, de `CONTRACTREGEL` in de verwijzing, het volledige voorbehoud en
  bronnen op kwartaal en boekjaareinde, met de contracttag per boekjaareinde.
- Op de vorige versie faalt het geval met `KeyError: 'verwijzing'`.
- Lokaal slagen ruff, mypy en lint-imports. `pytest -m "not integration"` geeft 700 passed.

<!-- promptmanager-loop-run-trace run=471 -->
### Runspoor looprun #471

Dit runspoor vat het opgeslagen bewijs van looprun #471 in PromptManager samen. Het detailbewijs staat bij die run in PromptManager, met het runnummer als sleutel, voor zover bewaard en toegankelijk. Het spoor bevat geen controlelogs, prompts of streamuitvoer, bevat geen nieuw AI-oordeel en beoordeelt of wijzigt eerdere tekst in dit verslag niet.

#### Run

- Runnummer: 471
- Keten: `Bugfix`
- Branch: `delivery/run-471-opening-werkkapitaal-volgt-ratio` (bronbranch `main`)
- Gecontroleerde versie van de geaccepteerde release: inhoud `9d1a8b1b63e0`, spec `cc56844b8594`

#### Release

- Releasecommit: `77e381403e59`
- Mergecommit: `f5396eef5625`
- Gedeployde commit: `f5396eef5625`
- Back-upverwijzing: `[pad weggelaten] (hostpad van de Docker Engine)`
- Eerdere releases, afwijzingen en terugdraaiingen in deze run: geen

#### Controles

- Testdienst gedraaid: `sh scripts/check.sh`, `tests/test_aanbevelingsopdracht_integration.py`, `tests/test_activiteit.py`, `tests/test_boekjaren_integration.py`, `tests/test_document_delete_integration.py`, `tests/test_document_text_integration.py`, `tests/test_document_url_integration.py`, `tests/test_document_volledig_verwijderen_integration.py`, `tests/test_documentcijfers_integration.py`, `tests/test_documents_integration.py`, `tests/test_eerste_analyse_integration.py`, `tests/test_esef_import_integration.py`, `tests/test_esef_leidend_integration.py`, `tests/test_evidence_integration.py`, `tests/test_identity_integration.py`, `tests/test_import_http_integration.py`, `tests/test_keuze_snapshot_integration.py`, `tests/test_kwartaalopening_document.py`, `tests/test_market_integration.py`, `tests/test_marktgegevens_integration.py`, `tests/test_marktinvoer_integration.py`, `tests/test_nieuwe_analyse_integration.py`, `tests/test_opening_peildatum.py`, `tests/test_reporting_identity_integration.py`, `tests/test_runopslag_integration.py`, `tests/test_sec_feiten_integration.py`, `tests/test_security_delete_integration.py`, `tests/test_seed_integration.py`, `tests/test_sensitivity_integration.py`, `tests/test_snapshot_analyse_verwijderen_integration.py`, `tests/test_snapshot_http_integration.py`, `tests/test_tekstbegrippen.py`, `tests/test_waarneming_integration.py`
- Testdienst hergebruikt van item #8432 (basis `e43fc5c36944`): geen
- Opdracht `sh scripts/check.sh e43fc5c369449a4c55f0ce5b8820abe8c8dadc5b`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `9d1a8b1b63e0`, spec `cc56844b8594`
- Opdracht `docker compose run --build --rm test pytest -m integration -n auto -p no:cacheprovider tests/test_aanbevelingsopdracht_integration.py tests/test_activiteit.py tests/test_boekjaren_integration.py tests/test_document_delete_integration.py tests/test_document_text_integration.py tests/test_document_ur…`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `9d1a8b1b63e0`, spec `cc56844b8594`
- Eerdere controlerondes: 1

#### Hoofdbranch

- Hoofdbranch `dd14bf0b8408` samengevoegd vóór de review: merge `e43fc5c36944`
- Controles op het samengevoegde resultaat (item #8432): uitkomst green

#### Reviews

- Reviewronde 1: rol `Bugfix: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel FAIL, score 6, gecontroleerde versie inhoud `4740d8b933c9`, spec `cc56844b8594`, bevindingen: 2
  - hoog: Een nieuwe kwartaalanalyse met operationele leases en een bruikbare jaarratio moet automatisch openen op die ratio maal de openingsomzet, maar met de bestaande Ahold-proefgegevens geeft de oude kwartaalstand van −€1.049 mln tegenover de verwachte −€1.457 mln bij vlakke omzet nog steeds €408 mln kun…
  - hoog: Bij terugval wegens een ontbrekende jaarpost moet de herkomst de gebruikte balansdatums en vindplaatsen behouden en de terugval verklaren, maar in de Ahold-proef met leveranciers uit de jaarbalans vervangt de reparatie de eerder opgeslagen broninformatie door ‘stand uit de posten van het kwartaal’,…
  - Tegelijk met de controles (item #8432): controles green in 81 s, review in 166 s
- Reviewronde 2: rol `Bugfix: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel PASS, score 8, gecontroleerde versie inhoud `9d1a8b1b63e0`, spec `cc56844b8594`, bevindingen: 1
  - middel: Bij een onbruikbare jaarratio met leveranciersschulden uit het kwartaal moet de herkomst ook de jaarpost noemen waarmee de contractaftrek is berekend, maar de opgeslagen runinvoer in de Ahold-proef vermeldt alleen de kwartaalposten en de contractpost, waardoor de getoonde regel −€2.406 mln verklaar…
  - Tegelijk met de controles (item #8439): controles green in 85 s, review in 151 s

#### Acceptatieproeven

- Versie `77e381403e59`: AKKOORD

#### Eigenaarsbesluiten

- 2026-12-11 20:45:54: release geaccepteerd

Onveilig detail, zoals een geheime waarde of een absoluut lokaal pad, is weggelaten.
