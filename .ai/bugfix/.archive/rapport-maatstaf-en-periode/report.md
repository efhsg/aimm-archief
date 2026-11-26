# Rapport mengt waarderingsmaatstaven en perioden

**Status:** open; vastgelegd voor na de release van R2 (lus #203)
**Vastgelegd:** 26 november 2026 (besluit Erwin: R2 accepteren, deze fouten apart herstellen)
**Herkomst:** vergelijking van het AIMM-rapport `rapport-analyse-11.pdf` (run `9ce9f129`, snapshot 20 nov 2026)
met het skillrapport `Ahold_Delhaize_analyse_2026-11-02.pdf`.
**Git-basis bij onderzoek:** `064b555b4a1de362ba8bc714102357349b87bb37` (checkpoint van lus #203)
**Spec:** [R2-rapport](../../../features/r2-rapport/spec.md), pagina 2 (prijs en kwaliteit) en pagina 4 (het bedrijf).

## Symptoom

1. **Pagina 2, ‘Prijs: welke verkoopmultiple is nodig?’** toont alleen ‘nu 6,4×’ en de historieband 6–7× op een as
   van 4× tot 8×. De norm en de scenariomultiples ontbreken. De noot noemt alles EV/EBITDA. Pagina 3 zet dezelfde
   verkoopwaardering op een as van 14× tot 24× met omslagpunten 15,8× en 21,4×, zonder de maatstaf te noemen.
2. **Pagina 4, ‘Kasstroom en uitkeringen’** staat onder ‘2025-Q4’ en toont operationele kasstroom 2,7, investeringen
   2,6, betaald dividend 0,0 en inkoop 0,2 (mrd EUR). Ahold keert in het vierde kwartaal geen dividend uit; over 2025
   wel.

## Oorzaak

1. `_pagina2` in `backend/src/aimm/application/rapport_schema.py` (regel 751) zet ‘nu’ op EV/EBITDA bij P0 en de
   historie op de EV/EBITDA-band, maar de norm op `gewogen_omslagmultiple` en de scenario's op `omslagmultiple`. Die
   volgen de verkoopaanname van de run; in deze run is dat koers / FCFE (kasstroombasis op pagina 1: operationele
   kasstroom min investeringen plus netto schuldopname). Waarden buiten de as vallen zonder melding weg. Pagina 3
   (regel 928) noemt de maatstaf alleen ‘verkoopmaatstaf (waarderingsbasis)’.
2. `_feiten` (regel 947) neemt per begrip de laatste waarde uit het snapshot, ongeacht of dat een kwartaal of een
   boekjaar is, en geeft de kaart het periodelabel van de eerste regel. Kwartaal Q4 en boekjaar 2025 eindigen allebei
   op 28 december 2025. Zo staan kwartaalwaarden (kasstroom, dividend, inkoop) naast een jaarwaarde (investeringen)
   onder één label.

Een eerdere poging staat op branch `delivery/run-210-rapport-maatstaf-en-periode` (lus #210, gestopt). Neem daaruit
over wat binnen het gewenste gedrag valt.

## Gewenst gedrag

- Pagina 2 en 3 gebruiken de maatstaf van de verkoopaanname in het basispad (EV/EBITDA of koers/FCFE) en noemen
  die met naam. ‘Nu’, historie, norm en scenario's staan in die maatstaf. Een pad met een andere verkoopaanname
  telt als ontbrekend. Ontbreekt een waarde in die maatstaf, dan meldt de kaart dat met `[ontbreekt: …]`; een waarde
  verdwijnt nooit buiten de as. Heeft het basispad een andere verkoopaanname, dan melden beide kaarten
  `[ontbreekt: maatstaf]`.
- De reparatie toont alleen waarden die de run in die maatstaf vastlegt. Ze rekent geen waarden om tussen maatstaven
  en herberekent geen opgeslagen runs.
- Een feitenkaart bevat één periodesoort: het laatste volledige boekjaar in het snapshot, met dat boekjaar als label.
  Een begrip zonder waarde voor dat boekjaar staat als `[ontbreekt: …]` op de kaart.

## Acceptatie

- Een run met verkoop koers/FCFE: pagina 2 toont ‘nu’, norm en scenario's op één as met de naam koers/FCFE, en
  pagina 3 noemt dezelfde maatstaf. Een run met EV/EBITDA-verkoop toont dezelfde opbouw in EV/EBITDA.
- Een snapshot met kwartaal- en jaarwaarden die op dezelfde datum eindigen: ‘Kasstroom en uitkeringen’ en ‘Balans’
  tonen alleen jaarwaarden van het laatste volledige boekjaar, met dat boekjaar als label; het betaalde dividend van
  Ahold over 2025 is niet 0.
- `sh scripts/check.sh` slaagt.
- Erwin opent het rapport van de Ahold-run en ziet op pagina 2 en 3 dezelfde maatstaf en op pagina 4 de kasstroom
  van boekjaar 2025.

`sh scripts/verify-ahold-keten-live.sh --acceptatie` bereidt de Ahold-run in de acceptatieomgeving voor.

## Reparatie

- Pagina 2 combineerde EV/EBITDA bij P0 en uit de historische band met omslagmultiples in de
  verkoopmaatstaf van de run. Op pagina 3 had de curve een generiek aslabel. Beide kaarten volgen nu
  de verkoopaanname van het basispad en tonen opgeslagen waarden in die maatstaf. Een afwijkende
  aanname of een ontbrekende waarde geeft een lacune. De curve verschijnt als haar grondslag past
  bij het basispad en de paden met gewicht dezelfde maatstaf gebruiken. Het bereik omvat alle
  getekende waarden. De Ahold-proefinvoer gebruikt de FCFE-grondslag op H uit de bestaande proefrun.
- De feitenkaarten selecteerden per begrip de laatste datum. Daardoor konden Q4 en het boekjaar
  door elkaar staan. Beide kaarten gebruiken nu het laatste afgesloten boekjaar in het snapshot.
  De balans gebruikt ook de standen op het einde van dat boekjaar. Ontbrekende begrippen staan
  met naam op de kaart.
- `uv run --locked pytest tests/test_rapport.py -q` gaf vanuit `backend` 20 geslaagde tests.
  De regressieproeven controleerden beide maatstaven, ontbrekende en afwijkende waarden,
  PDF-opbouw en het jaardividend naast een nulwaarde voor Q4 op dezelfde einddatum.
- Ruff-formaatcontrole en Ruff-lint slaagden voor de tien gewijzigde Python-bestanden.
  Mypy controleerde 167 bronbestanden zonder fouten. De importcontrole meldde 15 geldige
  contracten. De shellsyntax van het Ahold-script, compilatie van de elf Python-blokken
  daarin en `git diff --check` slaagden.

- R1-F1. De balans mag alleen waarden van het laatste afgesloten boekjaar tonen. Bij
  EODHD-standen was de einddatum het enige selectiecriterium. Daardoor telde een
  Q4-stand mee als Q4 en het boekjaar op dezelfde dag eindigden. De balans gebruikt
  nu ook het bronpad om EODHD-jaarstanden te herkennen. Een stand met uitsluitend
  kwartaalbronnen geeft een lacune. Een stand die ook uit een jaarbron komt, blijft
  zichtbaar.
- R1-F2. De historische band moet uit de opgeslagen run komen en bij de
  verkoopmaatstaf van het basispad passen. De adapter las de getypeerde invoerband
  alleen om de maatstaf van de curveband te bepalen. Als de curve uitvalt doordat de
  netto brug ontbreekt, tonen beide pagina's nu de opgeslagen invoerband zodra de
  maatstaf past en beide grenzen bruikbaar zijn.
- De drie gerichte regressiegevallen faalden vóór de codewijziging en slaagden erna
  (17 tests gedeselecteerd). Ze controleerden een Q4-stand op het boekjaareinde met
  en zonder jaarbron en een opgeslagen historieband zonder curve voor beide maatstaven.
  Ruff-formaatcontrole en Ruff-lint slaagden voor beide gewijzigde Python-bestanden.
  Mypy controleerde 167 bronbestanden zonder fouten. `git diff --check` slaagde.

- R2-F1. Een balansstand op een gedeelde einddatum moet bij het laatste volledige boekjaar
  horen. De balans liet een EODHD-kwartaalstand door zodra ook een document dezelfde waarde
  droeg. Bij een stand met EODHD-bronnen vereist de balans nu een EODHD-jaarbron of een
  ESEF-bron. Zonder die jaaronderbouwing toont de kaart de lacune.
- R2-F2. Beide waarderingskaarten moeten een ontbrekende historieband melden. De terugval
  op de opgeslagen invoerband liet de getalconversie mislukken bij een niet-numerieke grens.
  Een onbruikbare grens in die invoerband geeft nu op beide kaarten `[ontbreekt: historie]`
  en de PDF wordt opgebouwd. Een bruikbare invoerband in de juiste maatstaf blijft zichtbaar.
- De gerichte rapporttests gaven vóór de reparatie 3 mislukkingen en 5 geslaagde gevallen.
  Na de reparatie slaagden alle 8 gevallen, met 17 tests gedeselecteerd. De tests controleerden
  kwartaalstanden met en zonder document, een stand met een jaarbron en PDF-opbouw bij
  bruikbare, niet-numerieke, ontbrekende en omgekeerde bandgrenzen. Ruff-formaatcontrole en
  Ruff-lint slaagden voor beide gewijzigde Python-bestanden. Mypy controleerde 167
  bronbestanden zonder fouten. `git diff --check` slaagde.

- R3-F1. De Balans toont standen van het laatste volledige boekjaar. De filter liet
  standen met uitsluitend documentbronnen door op basis van de einddatum. Het rapport
  koppelt een documentbron in het snapshot nu via het waarnemings-ID aan de vastgelegde
  periodesoort, het label en de einddatum. Een stand uit alleen een Q4-document geeft
  daardoor `[ontbreekt: Liquide middelen]`.
- R3-F2. Dezelfde regel geldt als Evidence meerdere bronnen voor één bedrag bewaart.
  De filter sloot de jaarstand uit zodra de documentbron vergezeld ging van een
  EODHD-kwartaalbron met hetzelfde bedrag. Eén bron voor het juiste boekjaar volstaat
  nu. Ook een later ingetrokken waarneming blijft via haar ID bruikbaar voor het
  historische snapshot waarin zij is opgenomen.
- Vóór de reparatie faalden 3 gerichte gevallen en slaagden er 4. Na de reparatie
  slaagden alle 8 geselecteerde tests, inclusief de bestaande test voor een weigering
  bij onvolledige invoer. De tests dekten jaar- en Q4-documenten met en zonder gelijke
  EODHD-kwartaalbron en een afwijkend boekjaarlabel op dezelfde einddatum.
  Ruff-formaatcontrole en Ruff-lint slaagden voor de drie gewijzigde Python-bestanden.
  Mypy controleerde 167 bronbestanden zonder fouten. De importcontrole meldde 15
  geldige contracten. `git diff --check` slaagde.

<!-- promptmanager-loop-run-trace run=211 -->
### Runspoor looprun #211

Dit runspoor vat het opgeslagen bewijs van looprun #211 in PromptManager samen. Het detailbewijs staat bij die run in PromptManager, met het runnummer als sleutel, voor zover bewaard en toegankelijk. Het spoor bevat geen controlelogs, prompts of streamuitvoer, bevat geen nieuw AI-oordeel en beoordeelt of wijzigt eerdere tekst in dit verslag niet.

#### Run

- Runnummer: 211
- Keten: `Bugfixlus`
- Branch: `delivery/run-211-rapport-maatstaf-en-periode` (bronbranch `main`)
- Gecontroleerde versie van de geaccepteerde release: inhoud `90a19431a412`, spec `8addd85088df`

#### Release

- Releasecommit: `2bf9f35ecfa9`
- Mergecommit: `bd0be285578d`
- Gedeployde commit: `bd0be285578d`
- Back-upverwijzing: `[pad weggelaten] (hostpad van de Docker Engine)`
- Eerdere releases, afwijzingen en terugdraaiingen in deze run: geen

#### Controles

- Opdracht `sh scripts/check.sh`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `90a19431a412`, spec `8addd85088df`
- Opdracht `docker compose run --build --rm test`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `90a19431a412`, spec `8addd85088df`
- Eerdere controlerondes: 3

#### Reviews

- Reviewronde 1: rol `Bugfix: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel FAIL, score 6, gecontroleerde versie inhoud `fe360b50b65e`, spec `8addd85088df`, bevindingen: 2
  - hoog: De Balans neemt een Q4-stand van liquide middelen op onder boekjaar 2025 zodra de einddatum samenvalt: in een proef verscheen €9 miljard uit 'Financials.Balance\_Sheet.quarterly' op 28 december terwijl het snapshot voor dat begrip geen jaarwaarde bevatte en de kaart '\[ontbreekt: Liquide middelen\]' m…
  - hoog: Een koers/FCFE-run met een opgeslagen koers/FCFE-historieband van 12–18× toont op beide pagina’s '\[ontbreekt: historie\]' zodra de curve geen netto brug heeft, doordat de adapter de band alleen uit de curve overneemt terwijl de getypeerde band al in de opgeslagen runinvoer staat.
  - Tegelijk met de controles (item #3261): controles green in 110 s, review in 295 s
- Reviewronde 2: rol `Bugfix: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel FAIL, score 6, gecontroleerde versie inhoud `3847f4420606`, spec `8addd85088df`, bevindingen: 2
  - hoog: De Balans toont €9 miljard aan liquide middelen onder boekjaar 2025 terwijl beide bronnen uitsluitend Q4 betreffen, want in een proef met samenvallende einddatums liet de filter de EODHD-kwartaalstand door zodra een Q4-document dezelfde waarde bevestigde, terwijl de kaart '\[ontbreekt: Liquide midde…
  - hoog: Een opgeslagen koers/FCFE-run zonder curve en met 'n.v.t.' als ondergrens van de historieband levert sinds de terugval op de invoerband HTTP 409 op, want in een proef gaf de nieuwe adapter een 'ValueError' waar de vorige versie een PDF opleverde en beide kaarten '\[ontbreekt: historie\]' moeten tonen.
  - Tegelijk met de controles (item #3268): controles green in 103 s, review in 178 s
- Reviewronde 3: rol `Bugfix: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel FAIL, score 6, gecontroleerde versie inhoud `2ce0289f391f`, spec `8addd85088df`, bevindingen: 2
  - hoog: Bij samenvallende einddatums toont de Balans een gekozen stand van liquide middelen uit uitsluitend een Q4-document onder boekjaar 2025, omdat de filter elke stand met alleen documentbronnen doorlaat, terwijl de kaart '\[ontbreekt: Liquide middelen\]' moet tonen.
  - hoog: Sinds deze reparatie toont de Balans '\[ontbreekt: Liquide middelen\]' voor een geldige stand uit het jaarverslag 2025 zodra een EODHD-Q4-bron op dezelfde datum hetzelfde bedrag geeft, omdat Evidence beide bronnen in het snapshot bewaart en de nieuwe filter die combinatie uitsluit terwijl het jaarbed…
  - Tegelijk met de controles (item #3275): controles green in 129 s, review in 87 s
- Reviewronde 4: rol `Bugfix: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel PASS, score 9, gecontroleerde versie inhoud `90a19431a412`, spec `8addd85088df`, bevindingen: geen bevindingen
  - Tegelijk met de controles (item #3282): controles green in 105 s, review in 94 s

#### Acceptatieproeven

- Versie `2bf9f35ecfa9`: ONVOLLEDIG

#### Eigenaarsbesluiten

- 2026-11-26 16:25:54: release geaccepteerd

Onveilig detail, zoals een geheime waarde of een absoluut lokaal pad, is weggelaten.
