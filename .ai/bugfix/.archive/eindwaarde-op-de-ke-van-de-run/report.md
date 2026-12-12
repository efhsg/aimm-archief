# Eindwaarde op de kₑ van de run

**Status:** open
**Methode met bron:** In een waardering met scenario's en kansen staat het risico in de kasstromen en de gewichten; de
disconteringsvoet is voor elk scenario dezelfde en vergoedt alleen marktrisico (CAPM). Een hogere voet per scenario
telt het risico dubbel (Koller e.a., *Valuation*, H. 35, scenario-DCF tegenover een opslag in de disconteringsvoet;
Damodaran, *Strategic Risk Taking*, H. 6, scenarioanalyse). Het eigen contract zegt hetzelfde: uitkeringen en
eindwaarde staan "op hetzelfde economische k_e-pad" ([MVP A.8](../../../../project/aimm_mvp.md)).
**Doel:** De economische waarde (eindwaarde, P[H], V0) rekent in elk scenario met één kₑ: die van de run
(rf + bèta × ERP). V0 en omslag-kₑ staan dan op dezelfde grondslag naast elkaar. Dat geldt voor elk aandeel.
**Vereiste kwaliteit:** de [principes](../../../../CLAUDE.md#principes), [codestandaard](../../../../.claude/rules/coding-standards.md)
en [testing.md](../../../../.claude/rules/testing.md); het bestaande mechanisme hergebruiken (`_omslag_k_e` in
`analytics/api.py` vervangt de terminale kₑ al met `replace(aanname.terminaal, eigenvermogenskosten=k_e)`); een
invoer minder, geen nieuw veld, geen nieuwe bron, geen wijziging in de opbouw van schermen of rapport.
**Vastgelegd:** 12 december 2026, uit bevinding M2 van de controle van ASML (analyse nr. 2, `7e4d29b6`, snapshot
`4d444be8`; [verslag](../../../../artifacts/controle/ASML-2026-12-12/verslag-ronde2.md), lokaal).

## Symptoom

ASML, analyse nr. 2: de kₑ van de run is 9,49% (3,26% + 1,354 × 4,6%). De eindwaarde rekent per scenario met
`terminaal.eigenvermogenskosten`, door de agent gekozen als "prudente analistenkeuze" zonder bron:

| Scenario | Gewicht | kₑ in de eindwaarde | P[H] | V0 |
|---|---|---|---|---|
| Negatief | 15% | 13,0% | €177,20 | €169,68 |
| Bescheiden tegenvaller | 25% | 11,5% | €389,14 | €370,70 |
| Basis | 45% | 10,5% | €632,82 | €560,57 |
| Positief | 15% | 10,0% | €1.153,69 | €946,18 |

Het rapport toont "V0 €512,31 bij kₑ 9,5%" en zet daar de omslag-kₑ van 5,5% naast, die wel met één kₑ rekent. De
aanbeveling gebruikt dat verschil om van modelzone KOPEN af te wijken. Het risico telt drie keer: in de kasstromen,
in het gewicht en in de voet. In de controle kwam V0 met één kₑ bij benadering op €572 (+12%). Het Aannames-scherm
meldt het al ("kₑ in de eindwaarde boven CAPM in elk scenario"), maar de berekening verandert daardoor niet.

## Oorzaak

`fcfe_perpetuiteit` (`analytics/valuation.py`) deelt de terminale FCFE door `terminaal.eigenvermogenskosten − g` en
disconteert daarna met de kₑ van de run. De eerste komt uit het aannamebestand per scenario, de tweede uit
`_kapitaalkosten`. `_omslag_k_e` vervangt de terminale kₑ wel; de gewone waardering (`_waardeer_scenario`) niet.

## Gewenst gedrag

1. **Eén kₑ in de economische waarde.** De eindwaarde van elk scenario rekent met de kₑ van de run. Eindwaarde, P[H],
   V0, de impliciete multiple op H en alles wat daarvan afleidt, volgen daaruit. Is de kₑ van de run niet groter dan
   de terminale groei, dan is de eindwaarde onbeschikbaar met de bestaande reden.
2. **Geen kₑ meer als aanname.** De agent krijgt `terminaal.eigenvermogenskosten` niet meer gevraagd. Een waarde in een
   bestaand aannamebestand of van een ouder telt niet mee en geeft geen fout: een variant van een bestaande run slaagt.
3. **kₑ in de eindwaarde.** De strook toont per scenario de gebruikte kₑ, met de omslag-kₑ zoals nu.

*Erwin ziet bij een nieuwe analyse van ASML een hogere V0 dan €512,31 bij dezelfde overige invoer, in Aannames alle
scenariostippen op de CAPM-lijn en geen waarschuwing over de kₑ.*

## Acceptatie

- `backend/tests/test_analytics.py`, door bestaande tests aan te passen of aan te vullen, per regel één normaal en één
  faalgeval: twee invoeren die alleen in `terminaal.eigenvermogenskosten` verschillen, geven dezelfde eindwaarde, P[H]
  en V0, en de eindwaarde is terminale FCFE / (kₑ van de run − g); een kₑ van de run op of onder g geeft
  "onbeschikbaar" met de bestaande reden.
- `backend/tests/test_aannames_beeld.py`: bij een nieuwe run staan alle stippen op de CAPM-lijn, zonder kₑ-waarschuwing.
- Nieuwe runs krijgen rekenversie 24. [MVP bijlage A](../../../../project/aimm_mvp.md) (A.7 en A.8) en het rekengeval
  met de eindwaarde noemen één kₑ.
- `sh scripts/check.sh` slaagt, net als de integratietests die `sh scripts/verify-select.sh main` noemt.

## Beschermde invarianten

- Bestaande runs, hun opgeslagen uitkomst, hun rapport en hun kₑ-strook blijven gelijk.
- Bij verkoop op H tegen een multiple veranderen koopgrens, gewogen IRR, houdprijs, modelzone en stressverlies van een
  nieuwe run niet: zij rekenen met die verkoop en met q, niet met de eindwaarde.
- De omslag-kₑ rekent zoals nu.
- Terminale groei, rendement op nieuw eigen vermogen en cashbeloningsratio blijven aannames per scenario.

## Buiten deze opdracht

- De hoogte van rf, ERP en bèta, en de keuze van de studie (todo, controle Ahold M2).
- De strook "kₑ in de eindwaarde" weghalen of anders vormgeven.
- Hoe de aanbeveling V0 en omslag-kₑ weegt tegenover de modelzone.

## Reparatie

**Oorzaak.** `fcfe_perpetuiteit` (`analytics/valuation.py`) deelde de terminale FCFE door
`terminaal.eigenvermogenskosten − g`, een aanname per scenario, en disconteerde daarna met de kₑ van de run.

**Wijziging.**
- `valuation.py`: eindwaarde, voorwaarde "k_e terminaal moet groter zijn dan g." (bestaande reden) en de
  A.13-aansluiting "eindwaarde op N" rekenen met de meegegeven kₑ van de run.
- `contracts.py`: `Terminaal.eigenvermogenskosten` vervalt; daardoor vraagt de aannamevorm (afgeleid van `Invoer`) er
  niet meer om. `eerste_analyse_prompt.py` noemt het veld niet meer.
- `_run_input.rekeninvoer`: een `terminaal.eigenvermogenskosten` in een bestaand aannamebestand of van een ouder valt
  weg vóór het inlezen; een variant van een bestaande run slaagt zonder fout.
- `api.py`: `_omslag_k_e` geeft de kₑ alleen nog als argument mee (zelfde rekenwerk); `CALCULATION_VERSION = 24`.
- `aannames_beeld._kestrook`: vanaf rekenversie 24 staat elke scenariostip op de kₑ van de run (reden
  "kₑ van de run (CAPM)"), dus zonder kₑ-waarschuwing; oudere runs tonen hun opgeslagen terminale kₑ zoals nu.
- `project/aimm_mvp.md` A.7, A.8 en voorbeeld 2: één kₑ, die van de run, met bron.
- `scripts/verify-ahold-keten-live.sh`: de rente-variant zet geen terminale kₑ meer (telde niet meer mee).

**Bewijs.**
- `test_a12_voorbeeld_2_eindwaarde`: twee aannamebestanden die alleen in `terminaal.eigenvermogenskosten` (9% en 13%)
  verschillen, geven dezelfde waardering (eindwaarde, P[N], P[H], V0), met eindwaarde 85 / (9% − 2%) = 1.214,29 bij
  kₑ van de run 3% + 1,2 × 5%.
- `test_ongeldige_eindfase_blokkeert_waarde_en_koopgrens`: nieuw geval g = 10% = kₑ van de run geeft "onbeschikbaar"
  met de reden "k_e terminaal moet groter zijn dan g.".
- `test_ke_stippen_op_de_capm_lijn_vanaf_rekenversie_24`: rekenversie 24 met terminale kₑ 12% in het bestand: alle
  stippen op CAPM, geen waarschuwing; rekenversie 23: eigen kₑ en de waarschuwing.
- `test_omslag_k_e_zoekt_boven_g_en_rekent_terug` aangepast: terugrekenen loopt alleen via rf.

### Herstel R1-F1 en R1-F3

**R1-F1, regel: een variant die de vervallen terminale kₑ weglaat, slaagt (gewenst gedrag 2).** Oorzaak:
`_valideer_variant` (`analytics/runs.py`) vergeleek de ontvouwde aannames van ouder en variant vóór het weghalen
van het vervallen veld; het weglaten telde daardoor per scenario als wijziging zonder reden. Wijziging: de helper
`zonder_terminale_k_e` (`_run_input.py`) haalt het veld weg; `rekeninvoer` en `_valideer_variant` gebruiken hem
allebei, naast het bestaande weghalen van de jaarkasbasis. Een echte aannamewijziging vraagt nog steeds een reden.
Bewijs: `test_vervallen_velden_weglaten_vergt_geen_variantreden` (`test_nieuwe_analyse.py`, voorheen
`test_v10_jaarkasbasis_weglaten_vergt_geen_variantreden`): de ouder draagt de terminale kₑ uit het
aannamebestand, de variant laat die weg en slaagt; het bestaande faalgeval (capexratio zonder reden) weigert nog.
Zonder de wijziging in `runs.py` faalt de test met "Gewijzigde variantvelden vereisen een reden:
scenarios[…].terminaal.eigenvermogenskosten" voor alle vier scenario's.

**R1-F3, regel: de kₑ-strook van bestaande runs blijft gelijk (beschermde invariant).** Het gemengde geval
(12%, 10%, 12%, 12%) is terug. `test_ke_strook_per_rekenversie` (`test_aannames_beeld.py`) vervangt
`test_ke_stippen_op_de_capm_lijn_vanaf_rekenversie_24` en dekt beide versies met beide invoeren: rekenversie 24
geeft vier stippen op CAPM zonder waarschuwing, ook bij gemengde oude waarden; rekenversie 23 toont de eigen
waarden, met waarschuwing bij viermaal 12% en zonder bij het gemengde geval.

R1-F2 (niet blokkerend) is in deze stap niet aangepakt.

<!-- promptmanager-loop-run-trace run=487 -->
### Runspoor looprun #487

Dit runspoor vat het opgeslagen bewijs van looprun #487 in PromptManager samen. Het detailbewijs staat bij die run in PromptManager, met het runnummer als sleutel, voor zover bewaard en toegankelijk. Het spoor bevat geen controlelogs, prompts of streamuitvoer, bevat geen nieuw AI-oordeel en beoordeelt of wijzigt eerdere tekst in dit verslag niet.

#### Run

- Runnummer: 487
- Keten: `Bugfix`
- Branch: `delivery/run-487-eindwaarde-op-de-ke-van-de-run` (bronbranch `main`)
- Gecontroleerde versie van de geaccepteerde release: inhoud `d83bd859c0ce`, spec `e3726ece4585`

#### Release

- Releasecommit: `d2decfdfd23b`
- Mergecommit: `02496a9de935`
- Gedeployde commit: `02496a9de935`
- Back-upverwijzing: `[pad weggelaten] (hostpad van de Docker Engine)`
- Eerdere releases, afwijzingen en terugdraaiingen in deze run: geen

#### Controles

- Testdienst gedraaid: `sh scripts/check.sh`, `tests/test_aanbevelingsopdracht_integration.py`, `tests/test_activiteit.py`, `tests/test_bevestiging_http_integration.py`, `tests/test_boekjaren_integration.py`, `tests/test_document_delete_integration.py`, `tests/test_document_text_integration.py`, `tests/test_document_url_integration.py`, `tests/test_document_volledig_verwijderen_integration.py`, `tests/test_documentcijfers_integration.py`, `tests/test_documents_integration.py`, `tests/test_eerste_analyse_integration.py`, `tests/test_esef_import_integration.py`, `tests/test_esef_leidend_integration.py`, `tests/test_evidence_integration.py`, `tests/test_herstel.py`, `tests/test_identity_integration.py`, `tests/test_import_http_integration.py`, `tests/test_keuze_snapshot_integration.py`, `tests/test_kwartaalopening_document.py`, `tests/test_market_integration.py`, `tests/test_marktgegevens_integration.py`, `tests/test_marktinvoer_integration.py`, `tests/test_migrations.py`, `tests/test_nieuwe_analyse_integration.py`, `tests/test_notes_integration.py`, `tests/test_onderbouwing_integration.py`, `tests/test_opening_peildatum.py`, `tests/test_reporting_identity_integration.py`, `tests/test_runopslag_integration.py`, `tests/test_sec_feiten_integration.py`, `tests/test_security_delete_integration.py`, `tests/test_seed_integration.py`, `tests/test_sensitivity_integration.py`, `tests/test_snapshot_analyse_verwijderen_integration.py`, `tests/test_snapshot_http_integration.py`, `tests/test_tekstbegrippen.py`, `tests/test_waarneming_integration.py`, `sh scripts/verify-f2.6.sh`
- Testdienst hergebruikt van item #8659 (basis `ef4b4964f032`): geen
- Opdracht `sh scripts/check.sh ef4b4964f032955c2a0f15ccf2153c921fb6cb25`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `d83bd859c0ce`, spec `e3726ece4585`
- Opdracht `docker compose run --build --rm test pytest -m integration -n auto -p no:cacheprovider tests/test_aanbevelingsopdracht_integration.py tests/test_activiteit.py tests/test_bevestiging_http_integration.py tests/test_boekjaren_integration.py tests/test_document_delete_integration.py tests/test_document…`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `d83bd859c0ce`, spec `e3726ece4585`
- Opdracht `sh scripts/verify-f2.6.sh`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `d83bd859c0ce`, spec `e3726ece4585`
- Eerdere controlerondes: 1

#### Hoofdbranch

- Hoofdbranch `da779defdb3e` samengevoegd vóór de review: merge `d2decfdfd23b`
- Controles op het samengevoegde resultaat (item #8671): uitkomst green

#### Reviews

- Reviewronde 1: rol `Bugfix: Review`, provider `codex`, model aangevraagd `gpt-6.3-astra`, uitgevoerd gpt-6.3-astra, oordeel FAIL, score 6, gecontroleerde versie inhoud `3457db801d09`, spec `e3726ece4585`, bevindingen: 3
  - hoog: Een variant van een bestaande run die het vervallen veld volgens de nieuwe aannamevorm weglaat, moet slagen, maar met tests/fixtures/ahold-aannames.json reproduceerde ik dat de variantvalidatie voor alle vier scenario’s een reden voor het verwijderen van terminaal.eigenvermogenskosten eist en de op…
  - middel: Bij herziening van een bestaande Ahold-analyse bevat het aan de agent meegegeven vertrekpunt nog steeds terminaal.eigenvermogenskosten en verlangt de prompt letterlijk behoud van elke ongewijzigde aanname, waardoor de agent het vervallen veld opnieuw moet aanleveren ondanks de nieuwe aannamevorm.
  - hoog: De reparatie verwijdert het bestaande faalgeval met terminale kosten van 12%, 10%, 12% en 12% en test bij rekenversie 23 uitsluitend viermaal 12%, waardoor een onterechte waarschuwing bij gemengde historische scenario’s voortaan onopgemerkt blijft terwijl de bestaande kₑ-strook beschermd is.
  - Tegelijk met de controles (item #8659): controles green in 99 s, review in 64 s
- Reviewronde 2: rol `Bugfix: Review`, provider `codex`, model aangevraagd `gpt-6.3-astra`, uitgevoerd gpt-6.3-astra, oordeel PASS, score 8, gecontroleerde versie inhoud `d83bd859c0ce`, spec `e3726ece4585`, bevindingen: 1
  - middel: Bij herziening van de bestaande Ahold-analyse blijven alle vier terminale kₑ-waarden uit tests/fixtures/ahold-aannames.json in het vertrekpunt dat aan de agent wordt verzonden en verlangt de prompt letterlijk behoud ervan, doordat de reparatie het vervallen veld pas bij variantvalidatie en berekeni…
  - Tegelijk met de controles (item #8671): controles green in 104 s, review in 20 s

#### Acceptatieproeven

- Versie `d2decfdfd23b`: ONVOLLEDIG

#### Eigenaarsbesluiten

- 2026-12-12 03:39:50: release geaccepteerd

Onveilig detail, zoals een geheime waarde of een absoluut lokaal pad, is weggelaten.
