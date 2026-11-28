# Verslag bouw — rapport-voorpagina

Basis: `23ce665`. Spec: [spec.md](../spec.md). Design: [design.md](../design.md).

## Wat er gebouwd is

### Resultaat 1 — rekenvelden (rekenversie 6)

- `CALCULATION_VERSION` is 6. `run_output._jaarmaatstaven` bewaart per boekjaar naast de
  bestaande maatstaven `underlying_marge`, `omzetgroei` en `nettoschuld_ebitda`.
  `bereken_run` bewaart per run `kasrendement_j1`.
- Omzetgroei vergelijkt alleen met een boekjaar dat direct voorafgaat (einde + 1 dag = begin).
  Ontbrekende invoer, geen voorgaand jaar, EBITDA ≤ 0 of een niet-positieve noemer geeft status
  ‘niet van toepassing’ met reden.
- `aimm analyse herhaal` gebruikt het bestaande versiecontract: 0 verschillen op v6, weigering
  van v5 met beide rekenversies. Het rapport accepteert v5 nog; daar tonen de vier velden
  ‘niet in deze versie’.
- `project/aimm_mvp.md` noemt de vier regels onder de v5-tabel.

### Resultaat 2 — p. 1 volgens design

- `cover.py` is herschreven volgens elementen #1–#21. `rapport_schema._pagina1` levert de
  invoer en rekent niets na. Kerncijfers tonen alleen kasrendement en nettoschuld/EBITDA.
- Stresspad: verlies bij een positieve `stress.verlies_p0`, winst bij een negatieve en 0% bij
  nul; een onbruikbare maat toont haar status.
- Een status die niet in een smal vak past (omslag-kₑ, positielimiet, rekenvelden), valt terug
  van ‘status: reden’ naar alleen de status. Past ook dat niet, dan volgt de weigering.

### Resultaat 3 — advies en oordelen

- O-advies uit de nieuwste onderbouwde aanbeveling (ook AFBOUWEN en ONVOLDOENDE BASIS), anders
  de modelzone (M) of ‘geen advies’ met zonestatus. De adviesdatum staat bij elk O-advies naast
  de koersdatum.
- Koppen: tekst vóór de eerste ‘: ’ met 1–40 tekens, anders `[ontbreekt: kop]`; zonder
  O-advies `[ontbreekt: <veld>]`.
- De duiding (#6b) toont bij een afwijkend O-advies, of een O-advies zonder zonelabel, de
  modelzone of haar status met reden en de these.
- Grenslabel uit de ongeronde opgeslagen `grensafstanden` (status bruikbaar, |afstand| ≤ 1%).

### Resultaat 4 — omslagmultiples

- P. 1 (#19b) toont de drie opgeslagen curveankers alleen bij passende grondslag, in de
  verkoopmaatstaf van Basis. Anders toont p. 1 dezelfde curvelacune als p. 3.
- P. 3 noemt de maatstaf bij nu, historie, model en ankers en laat de gewogen omslagmultiple weg.
- De voetnoten van p. 2 en p. 3 tonen de rekenversie van de run.

### Palet en leesbaarheid

- `canvas.SCENARIO_COLORS` en `SCENARIO_TEXT` zijn het enige scenariopalet, met Negatief
  `#5c2f0e`. P. 1, p. 2 en p. 4 gebruiken het.
- `cover.Pen.text` weigert tekst onder 11,5 eenheden (7,6 pt). Overloop geeft een
  `ValueError` met ‘Voorpagina’ en daarmee HTTP 409.

## Afwijkingen van het design

- De koersas (#11) omvat ook V0, zodat de stip van #9 nooit buiten de as valt.
- Naam en koers (#1, #2) staan 5 eenheden lager in hun vak. Zo blijven de letters binnen de
  bovenmarge van 25 pt die de bestaande afdrukgebiedtest eist.
- De scenario-as (#18a) loopt vanaf min(0, laagste IRR) − 2 pp, zodat staven vanaf nul zichtbaar
  blijven.
- Het slotbereik (#15) houdt de handelsdatums in ‘laag’ en ‘hoog’, zoals rapport-lacunes vraagt.
- Labels die niet naast elkaar passen, schuiven op dezelfde regel uit elkaar. Staaflabels van
  #17a en #17b die elkaar of een staaf raken, schuiven een rij hoger. Is daar geen ruimte, dan
  worden de staven 14 eenheden korter.
- Een ontbrekende netto-omzet staat als `[ontbreekt: omzet]` in de kolom van het boekjaar. Een
  aparte noot past niet in de twee regels van #17b.

## Tests

- `tests/test_rekenregels_v6.py`: per rekenregel een normaal geval en een faalgeval met vaste
  uitkomst binnen de A.13-tolerantie.
- `tests/test_rapport.py`: advieslabels en koppen, zonelacune met en zonder O-advies,
  grenslabels (0,04%, exact 1%, beide binnen 1%, ±12%), stresspad (verlies, nul, winst, status),
  v6-velden op p. 1, v5-PDF, naam van 200 tekens, minimale lettergrootte, curvegrondslag op p. 1
  en p. 3, en Negatief in de paginastromen. Bestaande tests lezen de nieuwe p. 1-velden.
- `tests/test_runopslag_integration.py`: `herhaal` weigert een v5-run met beide rekenversies.
- `tests/test_rapport_integration.py`: de p. 1-controles volgen het nieuwe ontwerp.
- `scripts/verify-ahold-keten-live.sh`: nieuwe stap `voorpagina` voor de map
  `rapport-voorpagina`. Die maakt een advies met vier koppen en toetst p. 1 tegen de opgeslagen
  v6-run: alle elementen op weergaveprecisie, underlying marge 2025 4,0% ± 0,1 pp,
  omslagmultiples gelijk aan p. 3 of dezelfde lacune, kleinste letter ≥ 7,5 pt,
  Negatief `#5c2f0e` op p. 1 en p. 2, en de voetnoten van p. 2 en p. 3. De stappen `r2rapport`,
  `koersbereik` en `tekstruimte` toetsen de nieuwe p. 1 en noemen de map ook.

## Waargenomen controles

- `uv run --locked pytest -q tests/test_rapport.py`: 67 geslaagd.
- `uv run --locked pytest -q tests/test_rekenregels_v6.py`: 5 geslaagd.
- `docker compose run --build --rm test pytest -q tests/test_rapport_integration.py
  tests/test_runopslag_integration.py tests/test_nieuwe_analyse_integration.py`: 25 geslaagd en
  1 mislukt (overlappende omzetlabels op p. 1, log `artifacts/integratie-voorpagina.log`).
  Na de reparatie: `tests/test_rapport_integration.py` 1 geslaagd
  (`artifacts/integratie-voorpagina-2.log`).
- `sh scripts/check.sh` na de laatste codewijziging: `LAAG 1 GESLAAGD`, exitstatus 0
  (`artifacts/check-voorpagina.log`).
- `sh -n scripts/verify-ahold-keten-live.sh` slaagde. De nieuwe controle draaide droog tegen een
  lokaal gerenderde PDF met v6-velden en vier koppen. Uitkomst: VOORPAGINA GETOETST, kleinste
  letter 7,61 pt.
- De live-proef zelf (`--acceptatie`) is niet gedraaid: onbekend.

## Herstel review ronde 1 (R1-F1 t/m R1-F7)

Basis: checkpoint `fe3a925`.

| Bevinding | Wijziging | Gerichte controle en resultaat |
|---|---|---|
| R1-F1 | `verify-ahold-keten-live.sh`: elke nieuw aangemaakte run verwacht rekenversie 6: `uitkering` (r. 1027), ook `profiel` (r. 962) en de `/analyses`-run in `na` (r. 884). De herstelde basisrun blijft v4. | `sh -n` geslaagd. Live niet gedraaid: onbekend. |
| R1-F2 | De R2-proef verwacht `RISICO · O Proef` en weigert `RISICO · O [ontbreekt: kop]`. | Schema 8 met dit risico geeft `('RISICO · O', 'Proef')`. |
| R1-F3 | De voorpagina-proef leest de netto-omzet van het runsnapshot. Per getoond boekjaar toetst ze het bedrag op weergaveprecisie in de gemeenschappelijke eenheid. Het aantal markeringen moet gelijk zijn aan de herkomsten, en elke herkomst moet zijn bronregel op p. 5 hebben (`[n] ESEF · …`, `EODHD · …`). Een ontbrekend jaar vraagt `[ontbreekt: omzet]`. | Droge proef (`artifacts/droog-voorpagina/harnas.log`): de blokken uit het script draaien tegen een lokaal gerenderde PDF met 2022–2025 zonder omzet 2024. Uitkomst: `OMZET 2023 88,6 ['6','7']`, `2024 lacune`, `2025 92,0 ['7','8']`. Faalgevallen: een opgeslagen bedrag van 88,7 mrd en een verkeerde ESEF-oorsprong geven elk een AssertionError. |
| R1-F4 | `rapport_schema._omzet` volgt de laatste drie afgesloten boekjaren van de run. Elk jaar zoekt zijn netto-omzet in het snapshot. Zonder omzet toont de kolom `[ontbreekt: omzet]` zonder staaf en bronnummer. De groei komt uit de run. | `test_rekenvelden_van_rekenversie_6_op_p1`: 2023 en 2024 zijn lacunes, 2025 is `1000,0` met bron. Faalt op `fe3a925`. |
| R1-F5 | Een v5-run zonder afgesloten boekjaar toont bij #17a `underlying: niet in deze versie`, bij #17b `groei: niet in deze versie` en bij beide kerncijfers ‘niet in deze versie’. | `test_v5_run_blijft_rapporteerbaar_met_niet_in_deze_versie`, tweede geval: vier keer op p. 1. Faalt op `fe3a925`. |
| R1-F6 | `_omslag` leest de opgeslagen curveankers zelf (alleen bij passende grondslag). Een anker dat niet bruikbaar is, krijgt geen waarde en geen tick. Het onderschrift toont dan bijvoorbeeld `Kopen vanaf: conditioneel: <reden>`. De gedeelde curvelacune bij afwijkende grondslag is ongewijzigd. P. 3 is ongewijzigd. De Ahold-proef verwacht bij zo’n anker de status op p. 1. | `test_onbruikbaar_curveanker_toont_status_zonder_tick_op_p1`: één tick in #19b en de status op p. 1. Faalt op `fe3a925`. `test_omslagmultiples_op_p1_en_p3_volgen_de_curvegrondslag` blijft geslaagd. |
| R1-F7 | `cover._bars` plaatst elk waardelabel (11,5 eenheden = 7,6 pt). Raakt een label een ander label of een staaf, dan schuift het een rij hoger, tot de legenda (#17a) of de titel (#17b). Past dat niet, dan worden de staven 14 eenheden korter. Blijft er overlap, dan volgt `ValueError` met ‘Voorpagina’: HTTP 409 zonder PDF via het bestaande downloadcontract. | `test_margelabels_overlappen_niet_en_weigeren_bij_overloop`: zes labels `12,0` zonder overlap. Te brede labels geven de weigering. Faalt op `fe3a925`. |

### Palet in de Ahold-proef

- P. 1 (scenariostaaf en -label) en p. 2 (stippen en labels) moeten `#5c2f0e` tonen.
- Op p. 1–4 mag geen vroegere Negatief-kleur (`#a3470d`, `#a44e0d`, `#b4561a`) als markering voorkomen.
- Twee van die kleuren hebben een eigen rol: `#a3470d` is de normlijn op p. 2 en `#a44e0d` is
  STRESS (verplichtingen, tekort) op p. 4. Daarom toetst de proef op p. 4 de markering zelf en
  niet de kleur alleen. P. 4 toont in schema 8 alleen het Basispad en heeft dus geen Negatief-markering.
- Droge proef: `PALET GETOETST`, kleinste letter op p. 1 7,61 pt.
- De live-controle op de underlying marge 2025 (4,0% ± 0,1 pp) blijft ongewijzigd.

### Waargenomen controles

- `sh scripts/check.sh`: `LAAG 1 GESLAAGD`, exitstatus 0, 659 geslaagd
  (`artifacts/check-voorpagina-r1.log`).
- `docker compose run --build --rm test pytest -q tests/test_rapport_integration.py`: 1 geslaagd
  (`artifacts/integratie-voorpagina-r1.log`).
- Met de rapportcode van `fe3a925` falen de vier nieuwe of aangepaste tests. Met de herstelde code
  slagen ze, 69 geslaagd in `tests/test_rapport.py`.
- `sh -n scripts/verify-ahold-keten-live.sh` geslaagd.
- De live-proef (`--acceptatie`) is niet gedraaid: onbekend. Die blijft voor de geplande acceptatie.

## Herstel review ronde 2 (R2-F1 t/m R2-F3)

Basis: checkpoint `85d75e2`.

| Bevinding | Wijziging | Gerichte controle, uitkomst en bewijs |
|---|---|---|
| R2-F1 | De voorpagina-proef leest p. 1 ook met `pdftotext -bbox`. Elk woord van #17b (x 660–844) hoort bij de kolom van het dichtstbijzijnde jaarlabel. Per boekjaar moet de kolom precies `{bedrag} [n] …` tonen, of `[ontbreekt: omzet]`. De bronmarkeringen in die kolom moeten passen bij de herkomsten van dat jaar. De jaarlabels moeten in de volgorde van de run staan. | Droge proef met de blokken uit het script (`artifacts/droog-voorpagina/harnas-r2.log`). Normaal: `OMZET 2023 88,6 ['6', '7']`, `2024 lacune`, `2025 92,0 ['7', '8']`. Met de bedragen en bronmarkeringen van 2023 en 2025 omgewisseld: `AssertionError: ('omzetlabel in kolom', '2023', '88,6', '92,0 [7] [8]')`. De oude controle accepteerde dezelfde omgewisselde PDF (`harnas-r2-oud.log`). |
| R2-F2 | `cover._switch_card`: zonder één aswaarde (model, ankers, nu en band ontbreken) tekent #19b geen spoor en geen ticks. Het onderschrift toont wel de opgeslagen ankerstatussen en lacunes. Het onderschrift staat nu in `_switch_caption`. | `test_omslag_zonder_aswaarden_toont_ankerstatussen_zonder_as`: passende EV/EBITDA-curve met drie conditionele ankers, zonder huidige of historische multiple. P. 1 toont `model: conditioneel: Buffertekort in Negatief.` en hetzelfde voor `Kopen vanaf` en `Verkopen onder`. Er staat geen spoor op y 876 en de uitvoer is een PDF. Op `85d75e2`: `ReportError: min() iterable argument is empty`. |
| R2-F3 | `cover._bars` krijgt de modellijn als `lines`. Die waarde telt mee in de schaal en geldt als obstakel van 4 eenheden hoog over de volle breedte. Een label dat de lijn raakt, schuift een rij hoger. Past dat niet, dan worden de staven korter. Blijft er overlap, dan volgt `ValueError` met ‘Voorpagina’, dus HTTP 409 zonder PDF. | `test_modellijn_kruist_geen_margelabel`: marges van 12,0% in 2023 en 4,0% in 2024 en 2025, met Basis 10,0%. Uitkomst: zes labels van 11,5 eenheden (7,6 pt). Geen label raakt de modellijn of een ander label. Een staaf van 12,0% is drie keer zo hoog als een staaf van 4,0%. Faalgeval: drie labels `4,0` met een lijn op 5% geven de weigering met ‘Voorpagina’. Zonder lijn passen ze. Op `85d75e2`: `AssertionError: ('modellijn door label', 545.0, 551.0)`. |

### Palet per element

- `test_elke_negatief_markering_afzonderlijk` neemt alle tekenaanroepen van p. 1 en p. 2 op.
  Elk Negatief-element wordt herkend uit de data, niet uit de kleur. Gecontroleerd worden het
  label en de staaf van de Negatief-rij (#18a), het legendalabel op p. 2, en per waaiergrafiek de
  eindstip met het waardelabel. Op de verkoopladder gaat het om de stip met het label `Neg …`.
  Elk van deze elementen moet `#5c2f0e` zijn; de andere paden mogen die kleur niet hebben.
- `test_p4_toont_het_basispad_en_stress_alleen_bij_het_tekort`: p. 4 heeft de scenariosoort
  `basis`, tekent de Basiskleur en noemt het Basispad. Negatief, Tegenvaller en Positief staan er
  niet in kleur. `#a44e0d` (STRESS) staat alleen op de tekstregels van het tekort
  (`Financieringstekort 5,0`). Dit dossier heeft geen ratio-reeks en geen verplichtingen.
  Die STRESS-elementen worden hier dus niet getoetst.
- Mutatieproeven: elke wijziging hieronder liet precies één test falen. De bron is daarna
  hersteld.
  - De Negatief-staaf op p. 1 in `#a44e0d`.
  - De Negatief-stippen op p. 2 in `#a44e0d`.
  - STRESS op elke bufferregel van p. 4.
- De margecontrole in de live-proef (underlying marge 2025 4,0% ± 0,1 pp) is ongewijzigd.

### Waargenomen controles

- `uv run --locked pytest -q tests/test_rapport.py`: 73 geslaagd.
- `sh scripts/check.sh`: `LAAG 1 GESLAAGD`, exitstatus 0, 663 geslaagd
  (`artifacts/check-voorpagina-r2.log`).
- `docker compose run --build --rm test pytest -q tests/test_rapport_integration.py`: 1 geslaagd
  (`artifacts/integratie-voorpagina-r2.log`).
- `sh -n scripts/verify-ahold-keten-live.sh` is geslaagd.
- De live-proef (`--acceptatie`) is niet gedraaid, dus de uitkomst is onbekend. Die proef blijft
  voor de geplande acceptatie.

## Herstel acceptatie p. 1 (P1-F1 t/m P1-F3)

Basis: checkpoint `1d85de6`. Bewijs van de melding: acceptatieverslag #3664 en
`artifacts/acceptatie/verify-ahold-keten-live.log` (stap 19; Ahold-run met P0 €34,58,
K(q) €34,75, houdprijs €36,49, gewogen IRR 3,79%, eis 3,6%, koers/FCFE zonder eigen historie).

| Bevinding | Oorzaak en wijziging | Gerichte controle en uitkomst |
|---|---|---|
| P1-F1 | Het label HOUDEN verscheen alleen als het met 12 eenheden speling in zijn vlak paste. Bij Ahold is het vlak 49–62 eenheden breed en het label 51. Nu staat HOUDEN dan in de grenslabelrij (#12, y 318), gecentreerd boven het vlak, tussen K(q) en de houdprijs (`cover._boundary_labels`). De labels mogen elkaar niet raken; past de rij niet, dan volgt de weigering met ‘Voorpagina’. Het vlak zelf, de koersgrenzen en de twee zones bij gelijke normen zijn ongewijzigd. | `test_ahold_p1_houden_gewogen_label_en_historie_een_keer` met slotbereik vanaf €30,60 en vanaf €24,00: HOUDEN staat één keer, met het midden binnen het vlak; de rij op y 318 overlapt niet. `test_gelijke_normen_geven_een_grens_met_twee_zones` blijft geslaagd. Log: `artifacts/herstel-voorpagina-p1.log`, bijvoorbeeld vlak x 245,1–306,9 en HOUDEN x 250,6–301,4 op y 318. |
| P1-F2 | Het label stond links van de ruit zodra rechts geen ruimte was, zonder de lijnen te ontwijken. Nu kiest `cover._weighted_left` de plek die het dichtst bij de ruit ligt: rechts of links van de ruit, of direct naast de nullijn of de eislijn. Het label moet binnen x 164–426 liggen, vrij van de ruit en met 4 eenheden afstand tot beide lijnen. Zonder vrije plek volgt de weigering met ‘Voorpagina’ (HTTP 409 zonder PDF). | Dezelfde test: het label raakt geen verticale lijn op zijn hoogte en blijft binnen de kaart. Log: ruit x 356,3, nullijn x 332,2, eislijn x 355,1; ‘gewogen 3,8%’ x 244,6–328,2. Faalgeval: `test_gewogen_label_zonder_vrije_plek_weigert_met_voorpagina`. |
| P1-F3 | Het onderschrift noemt een ontbrekende historie zelf (‘eigen historie [ontbreekt: historie]’). De curvelacunes in `omslag.reason` herhaalden dezelfde lacune. `rapport_schema._omslag` laat alleen die lacune weg uit de reden; ankerstatussen en de overige curvelacunes blijven. De curvelacune bij afwijkende grondslag en p. 3 zijn ongewijzigd. | Dezelfde test: het onderschrift is precies ‘eigen historie [ontbreekt: historie] · [ontbreekt: nu]’. `test_omslag_zonder_aswaarden_toont_ankerstatussen_zonder_as` (ankerstatussen) en `test_omslagmultiples_op_p1_en_p3_volgen_de_curvegrondslag` blijven geslaagd. |

### Waargenomen controles

- `uv run --locked pytest -q tests/test_rapport.py`: 76 geslaagd.
- Met de broncode van `1d85de6` en de nieuwe tests: 3 mislukt (HOUDEN ontbreekt; geen
  `_weighted_left`). Het proefscript op de oude code liet ‘gewogen 3,8%’ zien op x 262,6–346,3,
  door de nullijn op x 332,2. Het onderschrift was ‘eigen historie [ontbreekt: historie] ·
  [ontbreekt: historie]’.
- Lettergrootte op de gerenderde Ahold-p. 1: kleinste tekst 11,5 eenheden = 7,61 pt
  (`artifacts/herstel-voorpagina-p1.log`). `Pen.text` weigert kleinere tekst.
- `ruff check` en `mypy` op de gewijzigde bestanden: geslaagd.
- De render gebruikt de Ahold-waarden uit het acceptatielog op de rapportfixture. Het
  slotbereik van de live-run staat niet in het log; daarom zijn er twee varianten (€30,60 en €24,00).
- Laag 1, de integratiesuite en de live-proef (`--acceptatie`) zijn niet zelf gedraaid: onbekend.
  Die draaien in de lus.

## Herstel review ronde 4 (R4-F1, R4-F2)

Basis: checkpoint `85e23ba`. Positiemeting: `artifacts/herstel-voorpagina-r4.log`. De meting
neemt de tekenaanroepen van p. 1 op; elk geval levert een PDF.

| Bevinding | Oorzaak en wijziging | Gerichte controle en uitkomst |
|---|---|---|
| R4-F1 | Een zonelabel stond alleen in zijn vlak met 12 eenheden speling. HOUDEN (50,8 incl. 1 speling) in een vlak van 61,8 ging daardoor naar de grenslabelrij. Nu staat elk zonelabel gecentreerd in zijn vlak zodra de gemeten breedte past (`width(label) <= w`, `cover._ladder`). Alleen als HOUDEN niet past, blijft de terugval boven het vlak (#12). De koersgrenzen en de twee zones bij gelijke normen zijn ongewijzigd. | `test_ahold_p1_houden_gewogen_label_en_historie_een_keer[30.6]`: vlak x 245,1–306,9, HOUDEN op y 348, x 250,6–301,4, gecentreerd en geheel in het vlak. Bij `[24.0]` is het vlak 49,0 breed: HOUDEN staat dan op y 318 boven het vlak (x 371,4–422,2). `test_gelijke_normen_geven_een_grens_met_twee_zones` blijft geslaagd. Op `85e23ba` faalt `[30.6]` (y 318). |
| R4-F2 | `_weighted_left` probeerde alleen vaste plekken: ±10 naast de ruit en 4 naast een lijnmidden. Bij gewogen 0% valt de ruit op de nullijn en paste geen van die plekken. Nu berekent de functie de vrije stukken van de rij. Die stukken liggen tussen het einde van de titel ‘Gewogen’ (+4) en x 426. Afgetrokken worden de ruit (12 breed, 4 speling) en elke lijn met haar dikte (nullijn 1, eislijn 2) plus 2 speling. In elk vrij stuk waar het label past, telt de plek die het dichtst bij de ruit ligt. De dichtstbijzijnde wint. Zonder vrij stuk volgt de weigering met ‘Voorpagina’ (HTTP 409, geen PDF). | `test_gewogen_nul_op_de_nullijn_krijgt_een_vrije_plek`: `run_document(q=".02", houdgrens=".01", verkoop="100")`, P0 €100, gewogen IRR 0. Uitkomst: PDF. Ruit en nullijn liggen op x 251,3, de eislijn op x 338,7. ‘gewogen 0,0%’ staat op x 157,6–241,3, direct links van de ruit. Ahold (`[30.6]` en `[24.0]`): ruit x 356,3, nullijn 332,2, eislijn 355,1. ‘gewogen 3,8%’ staat op x 246,1–329,7 en levert een PDF. Beide tests controleren dat het label binnen de kaart staat, na de titel, en vrij van de ruit en van elke lijn op zijn hoogte. Faalgeval: `test_gewogen_label_zonder_vrije_plek_weigert_met_voorpagina`. Op `85e23ba` gaf de v6-run `Voorpagina: … gewogen rendement`. |

### Historielacune

Bij Ahold staat `[ontbreekt: historie]` één keer per element. In #16a staat ‘[ontbreekt: nu]
[ontbreekt: historie]’ op y 510. In het onderschrift van #19b staat ‘eigen historie
[ontbreekt: historie] · [ontbreekt: nu]’. Beide elementen tonen de lacune volgens spec 4 en het
ontwerp (Toestanden: ‘#16a en #19b tonen de lacune’). Binnen #19b is er geen herhaling meer (P1-F3).

### Waargenomen controles

- `uv run --locked pytest -q tests/test_rapport.py`: 77 geslaagd.
- Met `cover.py` van `85e23ba` en de nieuwe tests falen er drie: `[30.6]` (HOUDEN op y 318), de
  v6-run met 0% (weigering) en het faalgeval. Dat laatste faalt alleen door de nieuwe signatuur
  met lijndikte.
- `ruff check`, `ruff format` en `mypy` op `cover.py` en `test_rapport.py`: geslaagd.
- `sh scripts/verify-select.sh 85e23ba` selecteert `sh scripts/check.sh` en de integratiesuite.
  Die draaien in de lus en zijn niet zelf gedraaid, dus hun uitkomst is onbekend. Ook de
  live-proef (`--acceptatie`) is niet gedraaid: onbekend.

## Herstel review ronde 5 (R5-F1, R5-F2)

Basis: checkpoint `86214ee`. Positiemeting: `artifacts/herstel-voorpagina-r5.log`. De meting
neemt de tekenaanroepen van p. 1 op (teksten, de koersstreep als vak op y 334, verticale lijnen
en de ruit). Breedtes zijn tekstvakken uit `cover.width`.

Beide plaatsingen gebruiken nu één functie, `cover._free_left`. Die zoekt de linkerrand die het
dichtst bij de gewenste plek ligt, binnen de randen en vrij van elk merkteken met zijn werkelijke
breedte. Eerst probeert de functie dat met 2 eenheden speling rond elk merkteken en binnen de
randen. Past het label nergens, dan probeert ze het zonder speling. Zonder plek geeft ze `None`.
De aanroeper kiest dan de terugval uit het ontwerp of de weigering met ‘Voorpagina’
(`ReportError`, in de use-case HTTP 409 zonder PDF).

| Bevinding | Oorzaak en wijziging | Gerichte controle en uitkomst |
|---|---|---|
| R5-F1 | Een zonelabel stond gecentreerd in zijn vlak zodra de breedte paste. De koersstreep (#14, 4 breed, y 334–378) werd daarbij niet meegeteld. Nu plaatst `_ladder` elk zonelabel binnen zijn vlak, zo centraal als de streep toelaat. Is er in het vlak geen plek, dan gaat HOUDEN naar de grenslabelrij (#12, y 318), gecentreerd boven het vlak. KOPEN of VERKOPEN zonder plek naast de streep geeft de weigering ‘Voorpagina … zone KOPEN/VERKOPEN’. De koersgrenzen, de vlakken en de twee zones bij gelijke normen blijven ongewijzigd. | `test_zonelabel_wijkt_voor_de_koersstreep[.063-.053-318]`: P0 €100, verkoopprijs €106, eis 6,3%, houdgrens 5,3%. Het Houden-vlak loopt van x 667,8 tot 723,2 en de streep staat op x 682,3–686,3. Links is 14,5 vrij en rechts 36,9; HOUDEN is 50,8 breed. HOUDEN staat daarom op y 318, x 670,1–720,9, tussen €99,72 (627,9–664,1) en €100,66 (726,9–769,5). Uitkomst: PDF. Krappe ruimte, `[.07-.05-348]` (eis 7%, houdgrens 5%): HOUDEN staat in het vlak op x 686,3–737,1, direct rechts van de streep, zonder speling. Echte overloop, `test_zonelabel_zonder_plek_naast_de_koersstreep_weigert_met_voorpagina`: bij K(q) €110 en V0 €300 is het KOPEN-vlak 47,3 breed. Naast de streep is hooguit 37,4 vrij, dus volgt de weigering. Bij K(q) €112 staat KOPEN op x 49,9, rechts van de streep, en volgt een PDF. |
| R5-F2 | `_weighted_left` rekende altijd met speling: 4 na de titel, 4 rond de ruit en 2 rond elke lijn. Was er geen plek, dan volgde de weigering, ook als het label zonder speling paste. Nu meet de functie eerst met 2 eenheden speling en daarna met de werkelijke afmetingen. Die afmetingen zijn: het einde van het titelvak ‘Gewogen’, de ruit (12 breed), de nullijn (1) en de eislijn (2). Bij elke stap wint de plek die het dichtst bij de ruit ligt. | `test_gewogen_label_past_krap_tussen_titel_en_nullijn`: P0 €100, eis 16,5% en vier scenario’s van 25% met IRR −1,3%, 5,5%, 10,0% en 21,0%. Ruit op x 284,5, nullijn op 196,9 (rand 196,4), eislijn op 361,2. ‘gewogen 8,8%’ staat op x 112,7–196,4, na de titel (vak tot 108,0) en direct links van de nullijn. Uitkomst: PDF. Echte overloop: met een label van vier keer ‘gewogen 8,8% ’ volgt `ReportError` ‘Voorpagina … gewogen rendement’ (`test_gewogen_label_zonder_vrije_plek_weigert_met_voorpagina`). |

### Herhaalde proeven

| Geval | Gewogen label | Zonelabels en streep |
|---|---|---|
| Ahold, slotbereik vanaf €30,60 | ‘gewogen 3,8%’ x 246,1–329,8; nullijn 332,2, ruit 356,3, eislijn 355,1 | streep 236,9–240,9; HOUDEN 250,6–301,4 op y 348, gecentreerd in het vlak |
| Ahold, slotbereik vanaf €24,00 | gelijk | streep 365,4–369,4; vlak 49,0 breed: HOUDEN 371,4–422,2 op y 318 |
| v6, gewogen IRR 0% (eis 2%, houdgrens 1%) | ‘gewogen 0,0%’ x 159,6–243,3; ruit en nullijn op 251,3 | streep 731,8–735,8; VERKOPEN 737,8–803,3, 2 eenheden rechts van de streep |

Alle drie leveren een PDF. `test_ahold_p1_houden_gewogen_label_en_historie_een_keer` en
`test_gewogen_nul_op_de_nullijn_krijgt_een_vrije_plek` blijven geslaagd.

### Waargenomen controles

- `uv run --locked pytest -q tests/test_rapport.py`: 81 geslaagd.
- Met `cover.py` van `86214ee` en de nieuwe tests falen er vijf: beide F1-varianten, het
  F1-faalgeval, het krappe F2-geval en het F2-faalgeval. Het F2-faalgeval faalt omdat
  `_free_left` nog niet bestaat.
- Mutatieproeven, daarna hersteld:
  - Alleen de pas met speling: het krappe F2-geval faalt, net als de krappe F1-variant en het
    KOPEN-geval.
  - De streep niet meegeteld: beide F1-varianten en het KOPEN-geval falen.
- `ruff check`, `ruff format` en `mypy` op `cover.py` en `test_rapport.py`: geslaagd.
- `sh scripts/verify-select.sh 86214ee` selecteert `sh scripts/check.sh` en de integratiesuite.
  Die draaien in de lus en zijn niet zelf gedraaid, dus hun uitkomst is onbekend. Ook de
  live-proef (`--acceptatie`) is niet gedraaid: onbekend.
- Restpunt, al aanwezig vóór deze ronde: past KOPEN of VERKOPEN ook zonder streep niet in een
  smal eindvlak, dan wordt het label niet getekend. Dat gedrag is ongewijzigd.

## Herstel review ronde 6 (R6-F1, R6-F2)

Basis: checkpoint `a06f149`.

### Verwachte uitkomst, vastgelegd vóór de wijziging

| Geval uit Review #3684 | Verwacht |
|---|---|
| R6-F1: v6-run, P0 €100, verkoopprijs €106, eis 6,3%, houdgrens 5,3% | HTTP 409 (`ReportError`) met ‘Voorpagina’ en zonder PDF. HOUDEN past naast de volledige koersstreep (x 682,3–686,3) niet in het Houden-vlak (x 667,8–723,2); een plek boven het vlak (y 318) telt niet meer. |
| R6-F2: v6-run, P0 €100, eis 16,5%, vier gelijkgewogen scenario-IRR’s −1,0%, 4,2%, 10,0%, 21,0% | PDF. ‘gewogen 8,6%’ staat op één regel bij de ruit, na de rijtitel en vrij van nullijn, eislijn en ruit (review: x 110,50–193,19 is vrij). |

### Wijziging

| Bevinding | Oorzaak en wijziging | Gerichte controle en uitkomst |
|---|---|---|
| R6-F1 | Paste HOUDEN niet in zijn vlak naast de koersstreep, dan zette `_ladder` het boven het vlak (y 318). Dat botst met #13: het label hoort in het vlak. Een te smal KOPEN- of VERKOPEN-eindvlak bleef zonder label. Nu zoekt `_ladder` voor elk zichtbaar vlak (breedte > 0) met `_free_left` de plek die het dichtst bij het midden ligt. Die plek ligt binnen het eigen vlak en vrij van de volledige streep (4 breed, y 334–378 dekt het hele vlak). Is er geen plek, dan volgt `overflow("zone …")`: `ReportError` ‘Voorpagina’, in de use-case HTTP 409 zonder PDF. De plaatsing gebruikt de werkelijke tekstbreedte (`cover.ink`, zonder de extra eenheid uit `width()`). De terugval boven het vlak is weg; `_boundary_labels` toont alleen K(q) en de houdprijs. Vlakgrenzen en de twee zones bij gelijke normen zijn ongewijzigd. | `test_zonelabel_zonder_plek_in_eigen_vlak_weigert_met_voorpagina`: het reviewgeval (6,3%/5,3%) geeft ‘Voorpagina … zone HOUDEN’. Ook getoetst: de streep in een 47,3 breed KOPEN-vlak (weigering), dat vlak bij K(q) €112 (PDF), een KOPEN-eindvlak van 13,7 en een VERKOPEN-eindvlak van 26,7 breed (beide weigering). `test_zonelabel_in_eigen_vlak_naast_de_koersstreep` (7%/5%) levert een PDF. Elk label staat één keer op y 348, in het eigen vlak, op één regel en vrij van de streep (`_zonelabels_in_eigen_vlak`). `test_gelijke_normen_geven_een_grens_met_twee_zones` blijft geslaagd. |
| R6-F2 | `_weighted_left` mat met `width()`: titel en label waren elk 1 eenheid te breed. Bij 8,6% bleef daardoor geen plek over. Nu meet `_scenario_card` de titel ‘Gewogen’ en het label met `cover.ink`. De ruit telt 12 breed (x ± 6), de nullijn 1 en de eislijn 2, en de rechtergrens is de kaart-binnenrand x 426. Het label wordt op zijn werkelijke breedte getekend; `Pen.text` met `maxh=16` weigert dan een tweede regel. | `test_gewogen_label_past_krap_tussen_titel_en_nullijn[gewogen 8,6%]` en `[gewogen 8,8%]` leveren een PDF. `_gewogen_label_vrij` toetst ook afzonderlijk de regelhoogte (14,4 = één regel bij 12). Echte overloop: `test_gewogen_label_zonder_vrije_plek_weigert_met_voorpagina` geeft ‘Voorpagina … gewogen rendement’. |

### Uitkomst per geval

Uit `artifacts/herstel-voorpagina-r6.log` (positiemeting van de tekenaanroepen op p. 1; x in pagina-eenheden):

| Geval | Uitkomst | Meting |
|---|---|---|
| R6-F1: eis 6,3%, houdgrens 5,3%, verkoop €106 | HTTP 409, ‘Voorpagina … zone HOUDEN’ | Houden-vlak 667,8–723,2, streep 682,3–686,3: links 14,5 en rechts 36,9 vrij; HOUDEN is 49,84 |
| Krap: eis 7%, houdgrens 5% | PDF | HOUDEN 686,29–736,12 in vlak 629,5–740,1, direct rechts van de streep (686,3) |
| R6-F2: IRR −1,0/4,2/10,0/21,0, eis 16,5% | PDF | titel tot 110,01; ‘gewogen 8,6%’ 111,04–193,73, één regel; nullijn 194,23, ruit 274,39–286,39, eislijn 360,50 |
| Gewogen 8,8% | PDF | ‘gewogen 8,8%’ 113,69–196,37; nullijn 196,87 |
| Echte overloop gewogen | HTTP 409, ‘Voorpagina … gewogen rendement’ | label viermaal ‘gewogen 8,8% ’ |
| Ahold, slotbereik vanaf €30,60 | PDF | HOUDEN 251,07–300,90 in vlak 245,1–306,9 (gecentreerd); streep 236,9–240,9 in KOPEN; ‘gewogen 3,8%’ 247,05–329,74, nullijn 332,24 |
| Ahold, slotbereik vanaf €24,00 | HTTP 409, ‘Voorpagina … zone HOUDEN’ | Houden-vlak 49,0 breed, HOUDEN 49,84: past ook zonder streep niet |
| v6, gewogen IRR 0% (eis 2%, houdgrens 1%) | PDF | ‘gewogen 0,0%’ 160,65–243,33; ruit en nullijn op 251,33; VERKOPEN 737,85–802,39, rechts van de streep (731,8–735,8) |

### Aangepaste proeven buiten de koersladder

Negen bestaande proeven gaan over andere elementen. Ze gebruiken fixtures met een te smal
zonevlak (bijvoorbeeld P0 = K(q) = €100 met een Houden-vlak van 46–51 of KOPEN van 10–30
breed) en krijgen nu terecht de weigering. Daarom tekenen ze de koersladder niet
(`_koersladder_buiten_proef`); hun eigen controles zijn ongewijzigd. De koersbereikproef tekent
de ladder wel, met de Ahold-koers en -grenzen (`_ahold_koersladder`).

### Waargenomen controles

- `uv run --locked pytest -q tests/test_rapport.py`: 81 geslaagd.
- Met `cover.py` van `a06f149` en de nieuwe tests falen er 7. Inhoudelijk: het R6-F1-geval gaf
  een PDF in plaats van de weigering, en 8,6% gaf de weigering in plaats van een PDF. De
  overige falen ook doordat `cover.ink` nog niet bestaat.
- `ruff check`, `ruff format --check` en `mypy` op `cover.py` en `test_rapport.py`: geslaagd.
- `sh scripts/verify-select.sh a06f149` selecteert `sh scripts/check.sh` en de integratiesuite.
  Die draaien in de lus en zijn niet zelf gedraaid: hun uitkomst is onbekend. De live-proef
  (`--acceptatie`) is ook niet gedraaid: onbekend.

### Risico

- De echte Ahold-run levert alleen een PDF als het Houden-vlak minstens 49,84 breed is en
  HOUDEN naast de streep past. Het slotbereik van de live-run staat niet in het log. Bij een
  slotbereik vanaf €24,00 volgt HTTP 409.
- Een smal KOPEN- of VERKOPEN-eindvlak geeft nu HTTP 409. Dat gebeurt bijvoorbeeld als K(q) ver
  onder P0 en V0 ligt: het KOPEN-vlak is dan soms maar 2% van K(q) op de as breed. Dit volgt de
  regie en spec 5, maar zulke runs krijgen geen voorpagina. Een ruimere as of een andere
  labelplek vraagt een spec- of ontwerpwijziging.

## Herstel review ronde 7 (R7-F1, R7-F2, terugvalproef)

Basis: werkboom na Build #3688 (op `a06f149`).

### Wijziging

| Bevinding | Oorzaak en wijziging | Gerichte controle |
|---|---|---|
| R7-F1 | `_axis` nam V0 mee in de onder- en bovengrens. Dat wijkt af van design #11: daar telt alleen min(laag, K(q), P0) × 0,98 en max(hoog, houdprijs, P0) × 1,02. V0 telt nu niet meer mee. K(q) blijft in de bovengrens staan voor gelijke normen, waar K(q) de houdprijs is. Prijstegel #9 gebruikt dezelfde as (‘geldt ook voor #9’) en klemt een stip buiten de as op de asrand, net als de koersladder. | `test_zonelabel_in_eigen_vlak_naast_de_koersstreep[.05-.0412-…]` (reviewgeval): as €90–€104, alle drie labels staan in hun eigen vlak, vrij van de streep, en de #9-stippen liggen op dezelfde as. Er zijn ook varianten voor R5-F1 en R6-F1, plus `test_ahold_slotbereik_vanaf_24_op_de_koersas_van_11`. |
| Overloop blijft 409 | De weigering is ongewijzigd. De faalgevallen zijn opnieuw gekozen op de #11-as, omdat de oude gevallen hun smalle vlak dankzij V0 hadden. | `test_zonelabel_zonder_plek_in_eigen_vlak_weigert_met_voorpagina`: HOUDEN naast de streep (68,3 breed; 25,3 en 39,0 vrij), KOPEN met streep (62,1; 22,8 en 35,3 vrij), smal KOPEN-eindvlak (11,1) en smal VERKOPEN-eindvlak (39,7) geven elk ‘Voorpagina … zone …’. KOPEN met 60,1 vrij rechts van de streep levert een PDF. |

Gegenproef: met de oude as (V0 op de as) en de nieuwe proeven falen er 4 proeven. Met de nieuwe as slagen alle 83.

### Uitkomst per geval

Metingen staan in `artifacts/herstel-voorpagina-r7.log` (tekenaanroepen op p. 1) en
`artifacts/herstel-voorpagina-r7-terugval.log` (integratieproef in de testcontainer). Alle x-waarden zijn pagina-eenheden. Labelbreedte bij 11,5 bold: KOPEN 40,90, HOUDEN 49,84, VERKOPEN 64,54.

| Geval | As | Uitkomst | Meting |
|---|---|---|---|
| R7-F1: P0 €100, verkoop €106, eis 5%, houdgrens 4,12%, slot €92,50–€100 | €90–€104 | **PDF** (`artifacts/herstel-voorpagina-r7-f1.pdf`) | Houden-vlak 681,5–731,5 (50,0); HOUDEN 681,57–731,40 op y 348, op één regel. De streep (623,7–627,7) ligt in KOPEN, dus het Houden-vlak is vrij van de streep. KOPEN staat op 340,30–381,20 en VERKOPEN op 763,46–828,01. #9: V0 €90,91 ligt binnen de as; labels ‘V0 €90,91’ 680,0–733,4 en ‘P0 €100,00’ 769,5–829,3. |
| Curveproef, passende grondslag, ladder actief | €49–€102 | **HTTP 409** ‘Voorpagina … zone KOPEN’ | P0 €100, K(q) €50,93, houdprijs €52,38, geen slotbereik. KOPEN-vlak 40–69,8 (29,8 < 40,90), zonder streep. Houden-vlak 22,5 (< 49,84). Streep 827,1–831,1 in VERKOPEN: links 734,7 en rechts 28,9 vrij. |
| Curveproef, afwijkende grondslag, ladder actief | €49–€102 | **HTTP 409** ‘Voorpagina … zone KOPEN’ | Zelfde maten: de grondslag verandert de ladder niet. Zonder PDF is de curvelacune op p. 1 en p. 3 niet te tonen. |
| Terugvalproef (`test_rapport_toegang_weigeringen_en_pdf`, eerste `terugval()`) | €49–€89 | **HTTP 409** ‘Voorpagina … zone VERKOPEN’ in plaats van 200 | P0 €50, K(q) €75,13, houdprijs €86,38, geen slotbereik. VERKOPEN-vlak 806,4–860 (53,6 < 64,54), zonder streep. Streep 58,5–62,5 in KOPEN. |

### Open: botsende eisen (voor de Director)

In beide curveproeven en in de terugvalproef heeft de voorgeschreven as geen leesbare plek
voor een zonelabel. Dat volgt uit de as zelf. Zonder slotbereik ligt K(q) of de houdprijs op
de asrand. Het eindvlak is dan ongeveer 2% van die grens, gemeten op een as die tot P0 loopt.
Bij K(q) ≈ ½ × P0 is dat 29,8 eenheden; bij houdprijs ≈ 1,7 × P0 is het 53,6.

Deze eisen botsen:
- design #11: de as loopt tot 2% buiten de uiterste grens;
- design #13: het label staat in het eigen vlak, gecentreerd, 11,5 bold;
- spec 5: overloop geeft HTTP 409 zonder PDF;
- spec ‘Curvegrondslag’ en spec 3 (terugval): beide proeven verwachten een PDF.

Nog niet gewijzigd, omdat het een spec- of ontwerpkeuze is:
- `test_omslagmultiples_op_p1_en_p3_volgen_de_curvegrondslag` en
  `test_onbruikbaar_curveanker_toont_status_zonder_tick_op_p1` tekenen de ladder nog niet;
- de integratieproef faalt nog op de eerste `terugval()`.

Mogelijke keuzes:
- een eindvlakmarge die groot genoeg is voor het label (designwijziging #11);
- een ander label of een plek buiten het vlak voor een smal eindvlak (designwijziging #13);
- proefruns waarvan de zones op de as passen (fixturekeuze, met akkoord dat de verplichte proef een andere run gebruikt).

### Waargenomen controles

- `uv run --locked pytest -q tests/test_rapport.py`: 83 geslaagd.
- `docker compose run --rm test pytest -n0 tests/test_rapport_integration.py -k test_rapport_toegang_weigeringen_en_pdf`, met tijdelijke meetplugin: 1 gefaald (409 ‘zone VERKOPEN’, zie log). De plugin is daarna verwijderd.
- `ruff check`, `ruff format --check` en `mypy` op `cover.py` en `test_rapport.py`: geslaagd.
- `sh scripts/verify-select.sh a06f149` selecteert `sh scripts/check.sh` en `docker compose run --build --rm test`. Die heb ik niet zelf gedraaid; ze draaien in de lus. Door de open terugvalproef is de integratiesuite naar verwachting rood. De live-proef (`--acceptatie`) heb ik niet gedraaid: de uitkomst is onbekend.

## Herstel review ronde 8 (R8-F1, R8-F2, R8-F3; #9 en #13)

Basis: werkboom op `142777f`, na Build ronde 7. De geaccepteerde spec legt nu vast wat in
ronde 7 open stond: een zonelabel mag buiten zijn vlak staan (spec 2, #13), en V0 buiten de
as staat op de spoorrand (spec 2, #9). De botsing uit ronde 7 is daarmee opgelost.

### Wijziging

| Eis | Wijziging in `cover.py` en `design.md` | Proef |
|---|---|---|
| Spec 2, #13 (R8-F1, R8-F3) | `_ladder` zet een zonelabel gecentreerd in zijn vlak als het past en vrij is van de streep. Anders gaat het naar `_zone_and_boundary_labels`. Die probeert twee rijen: boven de balk (y 318, samen met de grenslabels van #12) en onder de balk (y 380, links of rechts van ‘nu {P0}’). Gekozen wordt de rij met de kleinste totale verschuiving ten opzichte van het zonemidden. Een korte lijn in de zonekleur verbindt het label met het dichtstbijzijnde punt van zijn vlak. Past geen van beide rijen, dan volgt `overflow("zone …")`: HTTP 409 ‘Voorpagina’, zonder PDF (spec 5). Design #13 beschrijft dit nu. | `test_zonelabel_zonder_plek_in_vlak_staat_boven_of_onder_de_balk` (6 gevallen: de oude 409-gevallen uit R6/R7, de curveverhouding K(q) €50,93/houdprijs €52,38 en de terugvalverhouding). Helper `_zonelabels`: label één keer op één regel; in het vlak alleen als het past; buiten het vlak alleen als het niet past, zonder overlap in de rij en met precies één verbindingslijn van label naar vlak. Overloop: `test_zonelabel_zonder_leesbare_plek_weigert_met_voorpagina`. |
| Spec 2, #9 met #11 (R8-F2) | De koersas #11 blijft ongewijzigd. Ligt V0 buiten de as, dan staat de V0-stip op de spoorrand (x 688 of 844), met een pijlpunt naar buiten (`Pen.arrow`, 6 × 8, binnen de kaart). Het label is `v0_label`, met het werkelijke bedrag. Aan die kant wijkt de as 14 eenheden in, zodat P0 lineair op de #11-as staat en de stippen (diameter 12) elkaar niet raken. Labels schuiven met `spread` uit elkaar binnen de kaart. Design #9 beschrijft dit nu. | `test_v0_buiten_de_koersas_staat_op_de_spoorrand_met_pijl`: het reviewgeval (P0 €100, V0 €90,91, slotbereik €100–€130, as €98–€133). V0-stip op 688, P0 op 710,1 (afstand 22,1 > 12), pijl links; labels ‘V0 €90,91’ en ‘P0 €100,00’ zonder overlap. Ook V0 boven de as: stip op 844, pijl rechts. `test_zonelabel_in_eigen_vlak_naast_de_koersstreep` toetst de stipposities op de as. |
| Curvegrondslag (R8-F1) | Geen codewijziging nodig buiten #13. De hulpfunctie `_koersladder_buiten_proef` is verwijderd uit alle proeven (curveproeven en de negen andere): ze tekenen nu de volledige ladder en slagen. | `test_omslagmultiples_op_p1_en_p3_volgen_de_curvegrondslag` rendert beide volledige curve-PDF’s met actieve ladder. KOPEN en HOUDEN staan buiten hun vlak, met lijn. Bij afwijkende grondslag tonen p. 1 en p. 3 ‘[ontbreekt: curve]’, zonder ankers (p. 1 zonder ‘Kopen vanaf’, p. 3 zonder ‘modelzone KOPEN ≥’). |
| Terugval (R8-F3) | Als #13. | `test_rapport_toegang_weigeringen_en_pdf` in de integratiesuite: beide `terugval()`-aanroepen geven HTTP 200 met een PDF met ‘ADVIES · M {zone}’. |

### Bewijs

- R8-F2-uitsnede van prijstegel #9: `artifacts/herstel-voorpagina-r8-f2-uitsnede.png`, met de volledige PDF `artifacts/herstel-voorpagina-r8-f2.pdf`. Bekeken: de V0-stip (merk) staat links op de spoorrand met een pijl naar buiten. De P0-stip (Verkopen-kleur) staat los daarvan. De labels ‘V0 €90,91’ en ‘P0 €100,00’ staan naast elkaar.
- Koersladder bij de curveverhouding: `artifacts/herstel-voorpagina-r8-f1-ladder-uitsnede.png` en `artifacts/herstel-voorpagina-r8-f1.pdf`. Bekeken: KOPEN en HOUDEN staan onder de balk, elk met een korte verbindingslijn. ‘nu €100,00’ staat rechts, VERKOPEN gecentreerd in zijn vlak en de grenslabels staan boven de balk.
- Volledig log van `docker compose run --build --rm test`: `artifacts/herstel-voorpagina-r8-integratie.log`, exit 0, ‘206 passed, 8 warnings’.

### Waargenomen controles

- `uv run --locked pytest -q tests/test_rapport.py`: 90 geslaagd.
- `ruff check`, `ruff format --check` en `mypy` op `cover.py` en `test_rapport.py`: geslaagd.
- `sh scripts/verify-select.sh 142777f` selecteert `sh scripts/check.sh` en `docker compose run --build --rm test`. Uitkomst van `sh scripts/check.sh`: exit 0, ‘LAAG 1 GESLAAGD’ (`artifacts/herstel-voorpagina-r8-check.log`). Uitkomst van de integratiesuite: exit 0, 206 geslaagd (zie boven).
- Na de integratierun zijn alleen docstrings en een vergelijking in `test_rapport.py` (ruff) en `design.md` gewijzigd. `cover.py` bleef ongewijzigd.
- De live-proef `sh scripts/verify-ahold-keten-live.sh --acceptatie` is niet gedraaid: uitkomst onbekend.

### Risico

- Onder de balk deelt een zonelabel de rij met ‘nu {P0}’. Staat P0 vlak bij een smal eindvlak aan dezelfde kant, dan wijkt het label uit naar boven. Is ook boven geen plek (alleen bij extreem lange grenslabels), dan volgt HTTP 409.
- Bij V0 buiten de as beslaat de #11-as in #9 14 eenheden minder spoor dan zonder V0 daarbuiten. De verhouding op de as blijft lineair.

## Herstel review ronde 9 (R9-F1; #13)

Basis: werkboom op `1493401`.

### Wijziging

| Eis | Wijziging | Proef |
|---|---|---|
| Spec 2, #13 (R9-F1): een zonelabel buiten zijn vlak staat zo dicht mogelijk bij het midden van zijn zone | `_zone_and_boundary_labels` in `cover.py` zette alle uitgeweken labels samen boven óf samen onder de balk. Nu kiest elk label zelf boven (rij van #12) of onder (naast ‘nu’). Alle verdelingen worden geprobeerd (hooguit 2³). Gekozen wordt de passende verdeling met de kleinste totale verschuiving. Past geen verdeling, dan volgt nog steeds `overflow("zone …")` (spec 5). Design #13 beschrijft dit nu. | `test_zonelabels_kiezen_elk_hun_eigen_rij`: het reviewgeval (P0 €100, verkoopprijs €104, eis 8,4%, houdgrens 8,3%, slotbereik €100 tot €130). KOPEN staat boven en HOUDEN onder, gecentreerd op zijn zone (x 56,3–107,2), elk met één verbindingslijn. Deze proef faalt op de vorige `cover.py` en slaagt op de nieuwe. De bestaande proeven `test_zonelabel_zonder_plek_in_vlak_staat_boven_of_onder_de_balk` (6 gevallen) en `test_zonelabel_zonder_leesbare_plek_weigert_met_voorpagina` slagen ongewijzigd. |

### Waargenomen controles

- `uv run --locked pytest -q tests/test_rapport.py`: 91 geslaagd.
- `ruff check`, `ruff format --check` en `mypy` op `cover.py` en `test_rapport.py`: geslaagd.
- `sh scripts/verify-select.sh HEAD` selecteert `sh scripts/check.sh` en `docker compose run --build --rm test`.
- `sh scripts/check.sh`: exit 0, ‘LAAG 1 GESLAAGD’ (`artifacts/herstel-voorpagina-r9-check.log`).
- De integratiesuite heb ik niet zelf gedraaid; die draait in de lus. Uitkomst: onbekend.
- De live-proef `--acceptatie` is niet gedraaid. Uitkomst: onbekend.

## Herstel ronde 10 (#9 compacte weergave; tekst #13)

Basis: `5502ed8`.

### Wijziging

| Eis | Wijziging | Proef |
|---|---|---|
| Spec 2 (#9): ligt V0 buiten de as, dan toont het label het werkelijke bedrag | `_price_tile` in `cover.py` probeert eerst de volle labels en daarna de compacte weergave. Die compacte weergave verkortte ook V0 buiten de as, bijvoorbeeld tot ‘V0 €1,2mln’. Nu verkort ze daar alleen P0. V0 buiten de as houdt altijd `v0_label`, met het werkelijke bedrag. Past ook de compacte weergave niet, dan volgt nog steeds `overflow("prijs")`: ‘Voorpagina’, HTTP 409 zonder PDF (spec 5). | `test_v0_buiten_de_as_houdt_het_werkelijke_bedrag_in_de_compacte_weergave` (zie hieronder). |
| Design #13 volgens de geaccepteerde spec | De eis ‘zo dicht mogelijk bij het midden’ en de keuze voor de verdeling met de kleinste totale verschuiving zijn geschrapt. Wat blijft: het label staat leesbaar direct boven of onder de balk en is met een korte verbindingslijn in de zonekleur aan de eigen zone gekoppeld. Daarna volgt de overloop volgens spec 5. | Alleen tekst. `cover.py` is voor #13 niet gewijzigd. |

### PDF-proef met de compacte weergave

`test_v0_buiten_de_as_houdt_het_werkelijke_bedrag_in_de_compacte_weergave` rendert p. 1 tot een
PDF en legt de tekenaanroepen vast.

- Invoer: P0 €12.345,67, K(q) €12.000 en houdprijs €13.000, slotbereik €11.000 tot €14.000
  (as €10.780 tot €14.280). V0 is €1.234.567,89 en ligt boven de as.
- De volle labels passen niet: 91,8 + 75,8 + 6 > 172 (x 680–852). De proef toetst dat en dwingt
  daarmee de compacte weergave af.
- Uitkomst: PDF. De labels op y 206 zijn ‘P0 €12,3k’ en ‘V0 €1.234.567,89’, op één regel,
  zonder overlap (≥ 6 tussenruimte) en binnen x 680–852. De pijl staat op (852, rechts).
- Overloop: met V0 €123.456.789.012,34 past ook de compacte weergave niet. Uitkomst:
  `ReportError` ‘Voorpagina … prijs’, zonder PDF.
- Gegenproef: met `cover.py` van `5502ed8` faalt de proef, want het label is dan ‘V0 €1,2mln’.
- PDF van het normale geval: `artifacts/herstel-voorpagina-r10-compact.pdf`.

### Aangepaste bestaande proef

`test_kasblokken_tonen_een_grote_beginkas_in_hun_eigen_eenheid[beginkas0]` gaat over p. 4. De
fixture geeft daar V0 €1.818.181.909,09 naast P0 €100,00. Dat is 114,2 + 59,8 + 6 > 172, dus
ook in de compacte weergave overloop. Vroeger ging het goed door het verkorte ‘V0 €1,8mrd’. De
proef toetst nu eerst de weigering ‘Voorpagina … prijs’. Daarna zet ze V0 op de as en toetst ze
p. 4 zoals voorheen.

### Waargenomen controles

- `uv run --locked pytest -q tests/test_rapport.py`: 92 geslaagd.
- `ruff check`, `ruff format --check` en `mypy` op `cover.py` en `test_rapport.py`: geslaagd.
- `sh scripts/check.sh`: exit 0, ‘LAAG 1 GESLAAGD’, 682 geslaagd (`artifacts/herstel-voorpagina-r10-check.log`).
- `docker compose run --build --rm test`: exit 0, ‘206 passed, 9 warnings’. Het volledige
  serverlog staat in `artifacts/herstel-voorpagina-r10-integratie.log`.
- De live-proef `sh scripts/verify-ahold-keten-live.sh --acceptatie` is niet gedraaid: uitkomst
  onbekend. Die volgt na de onafhankelijke bevestiging.

### Risico

- Een run met V0 buiten de as en een heel groot V0-bedrag (vanaf ongeveer 1 mrd per aandeel
  naast P0 €100) krijgt nu HTTP 409 in plaats van een verkort label. Dat volgt spec 2 en 5.

## Herstel ronde 12 (R12-F1: vaste tussenruimte bij #9)

Basis: `ad8858f`.

### Wijziging

| Eis | Wijziging | Proef |
|---|---|---|
| Spec 2 (#9) en 5: eerst leesbaar plaatsen, pas daarna weigeren | `_price_tile` in `cover.py` eiste tussen de labels altijd 6. Daardoor kreeg P0 €99,00 met V0 €1.818.181.909,09 buiten de as HTTP 409. Toch passen beide volle labels: 53,4 + 114,2 + 4 ≤ 172. De labels worden nu in deze volgorde geprobeerd: volle labels met tussenruimte 6, volle labels met `MIN_GAP` 4 (de kleinste leesbare), dan de compacte weergave met 6 en met 4. Pas daarna volgt `overflow("prijs")`. `_row` voor #12/#13 gebruikt dezelfde terugval naar 4 vóór `overflow("zone …")`, want spec 5 geldt ook voor #13. Design #9 beschrijft dit. | `test_v0_buiten_de_as_met_volle_labels_bij_de_kleinste_tussenruimte`: het reviewgeval. Toetst: met tussenruimte 6 past het niet, met 4 wel. Resultaat: een PDF van vijf pagina's met ‘P0 €99,00’ en ‘V0 €1.818.181.909,09’ voluit, zonder overlap, binnen x 680–852 en op MIN_SIZE 11,5 (7,6 pt). Grens: met P0 €100,00 past het nergens, dus ‘Voorpagina … prijs’. Gegenproef: op de `cover.py` van `ad8858f` faalt deze proef. |
| Bestaande proef van de compacte weergave | Met de nieuwe tussenruimte passen de volle labels uit die proef (V0 €1.234.567,89) wel. De proef dwong de compacte weergave dus niet meer af. Ze gebruikt nu V0 €123.456.789,01: 104,6 + 75,8 + 4 > 172. De overloopproef blijft ongewijzigd. | `test_v0_buiten_de_as_houdt_het_werkelijke_bedrag_in_de_compacte_weergave` |

`test_kasblokken_tonen_een_grote_beginkas_in_hun_eigen_eenheid` blijft ongewijzigd. P0 €100,00 met V0 €1,8 mrd past ook bij tussenruimte 4 niet, dus de weigering blijft terecht.

### Waargenomen controles

- `uv run --locked pytest -q tests/test_rapport.py`: 93 geslaagd.
- `ruff check`, `ruff format --check` en `mypy` op `cover.py` en `test_rapport.py`: geslaagd.
- `sh scripts/check.sh`: exit 0, ‘LAAG 1 GESLAAGD’ (`artifacts/herstel-voorpagina-r12-check.log`).
- De integratiesuite en de live-proef `--acceptatie` heb ik niet gedraaid. Uitkomst: onbekend.

<!-- promptmanager-loop-run-trace run=231 -->
## Runspoor looprun #231

Dit runspoor vat het opgeslagen bewijs van looprun #231 in PromptManager samen. Het detailbewijs staat bij die run in PromptManager, met het runnummer als sleutel, voor zover bewaard en toegankelijk. Het spoor bevat geen controlelogs, prompts of streamuitvoer, bevat geen nieuw AI-oordeel en beoordeelt of wijzigt eerdere tekst in dit verslag niet.

### Run

- Runnummer: 231
- Keten: `Implementation loop`
- Branch: `delivery/run-231-rapport-voorpagina` (bronbranch `main`)
- Gecontroleerde versie van de geaccepteerde release: inhoud `f62ed0a2fe9a`, spec `9b52e7c27fda`

### Release

- Releasecommit: `60d2f781be63`
- Mergecommit: `1362917e01ba`
- Gedeployde commit: `1362917e01ba`
- Back-upverwijzing: `[pad weggelaten] (hostpad van de Docker Engine)`
- Eerdere releases, afwijzingen en terugdraaiingen in deze run: geen

### Controles

- Opdracht `sh scripts/check.sh`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `f62ed0a2fe9a`, spec `9b52e7c27fda`
- Opdracht `docker compose run --build --rm test`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `f62ed0a2fe9a`, spec `9b52e7c27fda`
- Eerdere controlerondes: 12

### Reviews

- Reviewronde 1: rol `Loop: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel FAIL, score 5, gecontroleerde versie inhoud `d893543a98dc`, spec `00e23d236af7`, bevindingen: 7
  - hoog: De verplichte Ahold-acceptatie stopt in de voorstap 'uitkering' met een AssertionError, omdat die voor een nieuw aangemaakte run versie 5 eist terwijl de rekenkern versie 6 opslaat.
  - hoog: De verplichte R2-proef verwacht voor het opgeslagen risico ‘Proef: prijsdruk in de VS houdt aan tot na de Tesco-integratie.’ de tekst ‘RISICO · O \[ontbreekt: kop\]’, terwijl resultaat 3 vereist dat de PDF de geldige kop ‘Proef’ toont.
  - hoog: De Ahold-proef kan slagen met verkeerde netto-omzetbedragen bij de drie boekjaren, omdat de controle alleen de groeipercentages leest terwijl de meetbare acceptatie ook de omzetbedragen en bronmarkeringen van #17b moet toetsen.
  - hoog: Bij boekjaren 2022–2025 met ontbrekende netto-omzet in 2024 toont #17b de jaren 2022, 2023 en 2025, terwijl het ontwerp de laatste drie boekjaren vereist en dus voor 2024 een lacune moet tonen.
  - hoog: Bij een geldige v5-run zonder afgesloten boekjaren toont alleen kasrendement ‘niet in deze versie’, terwijl resultaat 1 die tekst ook vereist voor underlying marge, omzetgroei en nettoschuld/EBITDA.
  - hoog: Bij een passende curve met een numeriek q-anker met status ‘conditioneel’, bijvoorbeeld door een buffertekort in een gewogen scenario, publiceert #19b een ‘Kopen vanaf’-tick terwijl de ontwerpregel voor onbruikbare ankers de opgeslagen status en het weglaten van de tick vereist.
  - hoog: Bij twee marges van 12,0% in hetzelfde boekjaar overlappen de twee labels van #17a doordat hun middelpunten 20 pagina-eenheden uit elkaar staan en elk label breder is, terwijl resultaat 5 bij overloop HTTP 409 met ‘Voorpagina’ vereist.
  - Tegelijk met de controles (item #3643): controles green in 65 s, review in 187 s
- Reviewronde 2: rol `Loop: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel FAIL, score 6, gecontroleerde versie inhoud `e23cc5f51c69`, spec `00e23d236af7`, bevindingen: 3
  - hoog: De omzetcontrole van de Ahold-proef slaagt ook als de PDF de bedragen en bronmarkeringen van 2023 en 2025 omwisselt, omdat zij die combinaties over heel p. 1 zoekt terwijl de meetbare Ahold-acceptatie en #17b omzet en bronmarkeringen per boekjaar vereisen.
  - hoog: Een berekende v6-run met een passende EV/EBITDA-curve, een buffertekort in Negatief en ontbrekende huidige en historische multiples geeft HTTP 409 met ‘min() iterable argument is empty’, omdat na het weglaten van de drie conditionele ankers de as leeg is terwijl resultaat 2 en de bijbehorende ontwe…
  - hoog: Bij twee marges van 12,0% in 2023, twee van 4,0% in zowel 2024 als 2025 en een Basis-marge van 10,0% levert de renderer een PDF waarin de gestippelde modellijn door de vier labels ‘4,0’ loopt, terwijl resultaat 5 bij tekstoverloop HTTP 409 met ‘Voorpagina’ vereist.
  - Tegelijk met de controles (item #3650): controles green in 64 s, review in 171 s
- Reviewronde 3: rol `Loop: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel PASS, score 9, gecontroleerde versie inhoud `0ed4d1a4b0c8`, spec `00e23d236af7`, bevindingen: geen bevindingen
  - Tegelijk met de controles (item #3657): controles green in 69 s, review in 75 s
- Reviewronde 4: rol `Loop: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel FAIL, score 7, gecontroleerde versie inhoud `052b9277e836`, spec `00e23d236af7`, bevindingen: 2
  - hoog: Bij de Ahold-herstelproef met koersgrenzen €34,75 en €36,49 blijft het middelste vlak leeg: HOUDEN staat op y 318 boven het vlak op y 338–372, hoewel het label van 49,8 eenheden in het vlak van 61,8 eenheden past en resultaat 2 via ontwerpelement #13 het label gecentreerd in het vlak vereist.
  - hoog: Bij een berekende v6-run met P0 €100, een eis van 2%, een houdgrens van 1% en een gewogen IRR van 0% leidt de nieuwe plaatsing tot HTTP 409 met ‘Voorpagina’, hoewel het volledige label op x 341,7–425,4 binnen de kaart vrij van beide lijnen en de ruit past volgens resultaat 2 en ontwerpelement #18b.
  - Tegelijk met de controles (item #3668): controles green in 67 s, review in 131 s
- Reviewronde 5: rol `Loop: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel FAIL, score 7, gecontroleerde versie inhoud `92d6cb66f9c3`, spec `00e23d236af7`, bevindingen: 2
  - hoog: Bij een berekende v6-run met P0 €100, verkoopprijs €106, eis 6,3% en houdgrens 5,3% tekent de nieuwe plaatsing HOUDEN in het vlak, waarna de koersstreep de O deels bedekt en de renderer toch een PDF levert, terwijl resultaat 2 een leesbaar zonelabel (#13) vereist en resultaat 5 bij overloop HTTP 40…
  - hoog: Bij een berekende v6-run met P0 €100, eis 16,5% en vier gelijkgewogen scenario-IRR’s van −1,3%, 5,5%, 10,0% en 21,0% veroorzaakt de extra speling HTTP 409 met ‘Voorpagina’, hoewel ‘gewogen 8,8%’ op x 112–195,7 vrij van de rijtitel, beide lijnen en de ruit past volgens resultaat 2 en ontwerpelement …
  - Tegelijk met de controles (item #3675): controles green in 63 s, review in 121 s
- Reviewronde 6: rol `Loop: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel FAIL, score 7, gecontroleerde versie inhoud `9f2d0ae0b3b5`, spec `00e23d236af7`, bevindingen: 2
  - hoog: Bij een berekende v6-run met P0 €100, verkoopprijs €106, eis 6,3% en houdgrens 5,3% levert de renderer een PDF met HOUDEN op y 318 boven het lege Houden-vlak op y 338–372, terwijl resultaat 2 via #13 het label in het vlak vereist en resultaat 5 bij tekstoverloop HTTP 409 met ‘Voorpagina’ voorschrij…
  - hoog: Bij een berekende v6-run met P0 €100, eis 16,5% en vier gelijkgewogen scenario-IRR’s van −1,0%, 4,2%, 10,0% en 21,0% veroorzaakt de resterende breedtespeling HTTP 409 met ‘Voorpagina’, hoewel ‘gewogen 8,6%’ op x 110,50–193,19 vrij van de rijtitel, beide lijnen en de ruit past en resultaat 2 via #18…
  - Tegelijk met de controles (item #3682): controles green in 74 s, review in 145 s
- Reviewronde 7: rol `Loop: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel FAIL, score 6, gecontroleerde versie inhoud `b2033a67c40c`, spec `00e23d236af7`, bevindingen: 2
  - hoog: Bij een v6-run met P0 €100, verkoopprijs €106, eis 5%, houdgrens 4,12% en slotbereik €92,50–€100 geeft de renderer HTTP 409 met ‘Voorpagina’ doordat V0 de ondergrens naar €89 trekt, terwijl op de voorgeschreven as van €90–€104 (resultaat 2, #11) het label HOUDEN gecentreerd en vrij van de koersstre…
  - hoog: De verplichte PDF-proef voor passende en afwijkende curvegrondslag schakelt de koersladder uit, waardoor zij slaagt voor beide proefruns met P0 €100 en koopgrens €50,93 terwijl de volledige renderer voor beide HTTP 409 met ‘Voorpagina: … zone KOPEN’ geeft en de vereiste curvelacune daardoor op geen…
  - Tegelijk met de controles (item #3689): controles red in 66 s, review in 140 s
- Reviewronde 8: rol `Loop: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel FAIL, score 6, gecontroleerde versie inhoud `5fa71bc6d144`, spec `00e23d236af7`, bevindingen: 3
  - hoog: De verplichte curveproef schakelt de koersladder uit, waardoor zij slaagt terwijl beide proefruns met P0 €100 en K(q) €50,93 via de volledige renderer stoppen met HTTP 409 ‘Voorpagina … zone KOPEN’ voordat p. 1 en p. 3 de vereiste omslaginformatie kunnen tonen.
  - hoog: Bij een v6-run met P0 €100, V0 €90,91 en een slotbereik van €100–€130 tekent de PDF V0 op de asgrens van €98 en overlappen de twee stippen, doordat hun middelpunten 8,9 pagina-eenheden uit elkaar liggen bij een diameter van 12, waardoor de vergelijking op de gedeelde koersas van resultaat 2 (#9 en …
  - hoog: De verplichte PDF-proef voor terugval zonder advies stopt vóór de controle van resultaat 3, omdat de eerste run met P0 €50 en houdprijs €86,38 HTTP 409 ‘Voorpagina … zone VERKOPEN’ geeft waar de proef een PDF met de modelzone verwacht.
  - Tegelijk met de controles (item #3700): controles red in 68 s, review in 215 s
- Reviewronde 9: rol `Loop: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel FAIL, score 7, gecontroleerde versie inhoud `8844473bf59d`, spec `1bf86d975867`, bevindingen: 1
  - hoog: Bij een berekende v6-run met P0 €100, verkoopprijs €104, eis 8,4%, houdgrens 8,3% en slotbereik €100–€130 zet de PDF HOUDEN boven de balk, 73,7 pagina-eenheden uit het midden van zijn zone, doordat alle uitgeweken labels dezelfde rij moeten delen, terwijl HOUDEN direct onder de zone gecentreerd pas…
  - Tegelijk met de controles (item #3713): controles green in 76 s, review in 205 s
- Reviewronde 10: rol `Loop: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel FAIL, score 8, gecontroleerde versie inhoud `726058f42f52`, spec `1bf86d975867`, bevindingen: 1
  - hoog: Bij een berekende v6-run met P0 €100, verkoopprijs €105, eis 4,6%, houdgrens 3,5% en slotbereik €100–€190 zet de PDF HOUDEN 97 pagina-eenheden uit het zonemidden boven de balk, terwijl het label rechts van ‘nu €100,00’ leesbaar past op x 110,93–161,76 met 71,4 eenheden verschuiving en een kortere v…
  - Tegelijk met de controles (item #3724): controles green in 70 s, review in 147 s
- Reviewronde 11: rol `Loop: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel PASS, score 9, gecontroleerde versie inhoud `68ab42d63f7a`, spec `9b52e7c27fda`, bevindingen: geen bevindingen
- Reviewronde 12: rol `Loop: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel FAIL, score 8, gecontroleerde versie inhoud `bf49a3cb2342`, spec `9b52e7c27fda`, bevindingen: 1
  - hoog: Een berekende v6-run met P0 €99,00 en V0 €1.818.181.909,09 buiten de koersas krijgt HTTP 409 met ‘Voorpagina’ door de vaste tussenruimte, terwijl dezelfde run met de volledige labels op x 680,38–732,81 en x 737,81–851,00 bij 7,61 pt een leesbare PDF van vijf pagina’s oplevert en resultaat 2 (#9) en…
  - Tegelijk met de controles (item #3740): controles green in 71 s, review in 133 s
- Reviewronde 13: rol `Loop: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel PASS, score 9, gecontroleerde versie inhoud `f62ed0a2fe9a`, spec `9b52e7c27fda`, bevindingen: geen bevindingen

### Acceptatieproeven

- Versie `1d85de6650d1`: AFKEUREN
  - P1-F1: Expected: De koersladder toont KOPEN, HOUDEN en VERKOPEN bij verschillende koersgrenzen. Observed: Het middelste vlak tussen de koersgrenzen heeft geen label. Evidence: De weergave van p. 1 toont KOPEN en VERKOPEN, met een leeg vlak tussen €34,75 en €36,49. design.md, element 13, schrijft daar HOUD…
  - P1-F2: Expected: De scenariokaart toont het gewogen rendement leesbaar bij de ruit. Observed: De verticale nullijn loopt door de tekst van het gewogen rendement. Evidence: Op p. 1 snijdt de nullijn de waarde in ‘gewogen 3,8%’. design.md beschrijft het label bij element 18b.
  - P1-F3: Expected: De kaart Omslag meldt dat de historie ontbreekt. Observed: Het onderschrift herhaalt dezelfde melding. Evidence: P. 1 toont onder het spoor ‘eigen historie \[ontbreekt: historie\] · \[ontbreekt: historie\]’. design.md beschrijft het onderschrift bij element 19b.
- Versie `60d2f781be63`: ONVOLLEDIG

### Eigenaarsbesluiten

- 2026-11-28 23:45:30: release geaccepteerd, archiveren gekozen

Onveilig detail, zoals een geheime waarde of een absoluut lokaal pad, is weggelaten.
