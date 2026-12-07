# Begrippen voor het oordeel: historische K/W leeg, cijfers lezen zoekt wat niemand leest

**Status:** open
**Doel:** de begrippen die het kwaliteits- en prijsoordeel dragen, zijn gevuld, en cijfers lezen zoekt alleen wat
een berekening of modelvraag leest. Dat geldt voor elk aandeel.
**Vereiste kwaliteit:** de [principes](../../../CLAUDE.md#principes). Er komt geen nieuw mechanisme bij: de
leesbehoefte (spec 41) wordt de enige declaratie van wat analyse, rapport en modelvragen lezen, en de historie rekent
zoals de projectie. De catalogus verandert niet.
**Vastgelegd:** 7 december 2026, na het doorlichten van de catalogus op kosten en baten (besluit Erwin:
"Nakijken en bugfix"). Aanleiding: [voorstel documentketen](../../../project/evaluaties/documentketen.md).
Specreview 293: review 1 verwerkt.
**Git-basis bij onderzoek:** `3736e928`

## Symptoom

- **Historische K/W ontbreekt.** In de nieuwste analyse op aimm-dev (4 december) staat de K/W bij elk afgesloten
  boekjaar en bij P0 op "onbeschikbaar: wpa_verwaterd_underlying ontbreekt". Alleen de K/W op de horizon is gevuld.
- **Cijfers lezen zoekt vooral wat niemand leest.** De 185 figure-runs op aimm-dev hebben 2.223 afwijzingen; 2.213
  daarvan gaan over begrippen die geen berekening of modelvraag leest: `segmentcijfers` (1.393),
  `goodwill_mva_gebruiksrechten` (446), `eenmalige_posten` (199) en andere.

## Oorzaak

1. **K/W.** `historische_multiples` (`analytics/valuation.py`) deelt de koers door `wpa_verwaterd_underlying`. Dat
   begrip heeft bron E, maar de normalisatie koppelt er geen EODHD-veld aan; op aimm-dev bestaat geen waarneming van
   het begrip. Alleen `horizonmultiples` (`analytics/api.py`) vult het, met nettowinst gedeeld door aandelen.
2. **Open combinaties.** `open_requirements` (`evidence/completeness.py`) neemt elk catalogusbegrip met eenheid
   bedrag of aantal en een andere bron dan E. Spec 41 legde de verplichting bij de leesbehoefte; deze functie volgt
   nog de hele catalogus.
3. **Nettoschuld in de historie.** `_jaarmaatstaven` (`analytics/run_output.py`) rekent
   `bruto_schuld_zonder_leases + leaseverplichtingen − liquide_middelen`; de waardering en de historische EV/EBITDA
   rekenen met `bruto_schuld_totaal`. Zet een onderneming leases in de schuldregels, zoals ASML, dan is "zonder
   leases" in een document niet aan te tonen.

## Gewenst gedrag

1. **Historische K/W op nettowinst.** `historische_multiples` rekent de K/W als slotkoers ×
   `aandelen_uitstaand` / `nettowinst_gewone_aandeelhouders` van dat boekjaar, net als op de horizon. Ontbreekt een
   van beide, of is de nettowinst niet positief, dan blijft de K/W onbeschikbaar met die reden. Dat geldt per
   boekjaar en bij P0.
2. **Nettoschuld uit het totaal.** Nettoschuld/EBITDA in de historie rekent met `bruto_schuld_totaal −
   liquide_middelen`; de reden bij een ontbrekende post noemt die twee.
3. **De leesbehoefte declareert alles wat gelezen wordt.** `LEESBEHOEFTE` krijgt niet-verplichte regels met twee
   nieuwe perioden, `alle_boekjaren` en `alle_jaareinden`:
   - `alle_boekjaren`: `netto_omzet`, `bedrijfsresultaat_ifrs`, `afschrijvingen_amortisatie`,
     `underlying_bedrijfsresultaat`, `nettowinst_gewone_aandeelhouders`, `operationele_kasstroom`, `capex_totaal`,
     `leasebetalingen`, `betaalde_rente_buiten_cfo`, `betaald_dividend`, `inkoop_eigen_aandelen`, `opname_schuld`,
     `aflossing_schuld` (de laatste twee onderbouwen nieuwe schuld en aflossing in de eerste analyse);
   - `alle_jaareinden`: `aandelen_uitstaand`, `slotkoers`, `bruto_schuld_totaal`, `liquide_middelen`,
     `kortlopende_beleggingen`, `minderheidsbelangen`.

   `_historie` en `historische_multiples` roepen `leest` aan voor wat ze lezen, zodat een nieuwe lezing zonder
   declaratie faalt. De docstring zegt "rekenkern, rapport en modelvragen". De verplichting blijft alleen uit de
   verplichte regels komen.
4. **Open combinaties alleen voor gedeclareerde begrippen.** `open_requirements` neemt een begrip alleen als het in
   de leesbehoefte staat, met de perioden uit de catalogus; Application geeft die set bij de samenstelling door, zoals
   nu de verplichting. Dat raakt de drie aanroepers:
   - **cijfers lezen** (`figure_request`) vraagt alleen gedeclareerde begrippen;
   - **Bevestiging** (`row_waits`) toont bij een niet-gedeclareerd begrip geen wachtreden meer;
   - **Rapportages zoeken** (`start_report_search`) zoekt geen periode meer waarin alleen niet-gedeclareerde
     begrippen open staan.

   Bestaande waarnemingen blijven en tellen zoals nu. Een niet-gedeclareerd begrip krijgt geen nieuwe documentwaarde.
   Is het E→D, dan telt een nieuwe EODHD-waarde alleen als ESEF of een leidend EODHD-jaar haar draagt (besluit 8).
   Dat geldt onder meer voor `brutomarge`, `eigen_vermogen`, `segmentcijfers` en `eenmalige_posten`. Wie zo'n begrip
   nodig heeft, declareert het in de leesbehoefte.
5. **Versies.** `CALCULATION_VERSION` wordt 13: dezelfde invoer geeft een andere historie. Runs op 12 tonen hun
   opgeslagen historie; herhalen gaat zoals nu. `CATALOG_VERSION` blijft 19, want geen begrip, periode, bron of
   definitie verandert. Een nieuwe catalogusversie zou bij de release elk document opnieuw laten lezen.

## Acceptatie

- Pas de bestaande tests aan, geen nieuwe ernaast: `test_historische_multiples` (K/W uit nettowinst en aandelen;
  zonder nettowinst onbeschikbaar), `test_nettoschuld_ebitda_op_balansdatum` (bruto schuld totaal min liquide
  middelen) en `test_documentwaarde_en_bron_e_krijgen_geen_wacht` (een ontbrekend gedeclareerd begrip,
  `netto_omzet`, staat open; een ontbrekend niet-gedeclareerd begrip, `segmentcijfers`, niet).
- `sh scripts/check.sh` slaagt, net als de integratietests die `sh scripts/verify-select.sh main` noemt.
- `sh scripts/verify-ahold-keten-live.sh --acceptatie` draait de stap `nieuweanalyse`. De tabelregel krijgt map
  `begrippen-voor-het-oordeel` erbij. De stap controleert dat de K/W in minstens één afgesloten boekjaar bruikbaar
  is en dat `kw_band` jaren heeft. Erwin opent Ahold → Analyse in de acceptatieomgeving en ziet in de tabel
  **Historische multiples** een K/W per boekjaar naast de EV/EBITDA, met een K/W-band, en een K/W bij P0.
- **Wat Erwin daarna ziet** op aimm-dev: in een nieuwe analyse de K/W per boekjaar en bij P0. Na een volgende
  documentlezing komen er geen afwijzingen meer bij voor segmentcijfers, goodwill of eenmalige posten. In Bevestiging
  staan bij zulke begrippen geen wachtredenen meer; hun waarden blijven staan.

## Beschermde invarianten

- Bestaande snapshots, analyses en waarnemingen veranderen niet.
- De verplichting per begrip, en dus de volledigheid van een snapshot, blijft gelijk.
- De catalogus en `CATALOG_VERSION` blijven gelijk; de release leest geen documenten opnieuw.
- Geen migratie, geen nieuw scherm.

## Buiten deze opdracht

- **ROIC en geïnvesteerd kapitaal** ([beoordeling beleggingsexpert](../../../project/evaluaties/beleggingsexpert.md),
  na de MVP). Die spec declareert `eigen_vermogen` en wat ze verder leest.
- **De catalogus zelf opruimen:** `wpa_verwaterd_underlying` (geen bron) verwijderen en het teken van
  `mutatie_werkkapitaal` vastleggen ("kasstroomeffect; een toename van werkkapitaal is negatief"). Dat gebeurt bij
  de volgende catalogusversie die toch een herlezing vraagt; het teken is nog nooit uit een document gelezen.
- Scherpere definities van `eenmalige_posten` en `bruto_schuld_zonder_leases`: geen berekening leest ze.

## Reparatie

**Oorzaak.** De drie oorzaken hierboven kloppen: `historische_multiples` las het lege begrip
`wpa_verwaterd_underlying`, `open_requirements` volgde de hele catalogus in plaats van de
leesbehoefte, en `_jaarmaatstaven` rekende de nettoschuld uit schuld zonder leases plus
leaseverplichtingen.

**Wijziging.**
- `analytics/leesbehoefte.py`: perioden `alle_boekjaren` en `alle_jaareinden` met de niet-verplichte
  regels uit Gewenst gedrag 3; de docstring noemt rekenkern, rapport en modelvragen.
- `analytics/valuation.py`: `historische_multiples` rekent de K/W als koers × `aandelen_uitstaand` /
  `nettowinst_gewone_aandeelhouders`; ontbreekt een van beide of is de winst niet positief, dan
  onbeschikbaar met die reden. Ze roept `leest` aan voor slotkoers, nettowinst en de EV-posten.
- `analytics/api.py`: `horizonmultiples` geeft de horizonnettowinst als
  `nettowinst_gewone_aandeelhouders` door, dus dezelfde formule; `CALCULATION_VERSION` 13.
- `analytics/run_output.py`: nettoschuld = `bruto_schuld_totaal − liquide_middelen`, reden
  "Bruto schuld totaal, liquide middelen of EBITDA ontbreekt."; `_jaarmaatstaven` en de kasbrug
  per boekjaar (`gerealiseerd` met `_boekjaarpost`) roepen `leest` aan.
- `evidence/completeness.py`, `evidence/api.py`: `open_requirements` en `row_waits` krijgen
  `read`; Evidence krijgt die set bij de constructie en geeft haar door aan cijfers lezen,
  `row_waits` en de zoekrun. `application/bootstrap.py` geeft `GELEZEN` (alle begrippen uit
  `LEESBEHOEFTE`) door, naast `VERPLICHTING`, die ongewijzigd uit de verplichte regels komt.
- `scripts/verify-ahold-keten-live.sh`: stap `nieuweanalyse` krijgt map
  `begrippen-voor-het-oordeel` en controleert een bruikbare K/W in minstens één boekjaar en een
  `kw_band` met jaren; de verwachte rekenversie is overal 13. De rekenversie in
  `test_analytics`, `test_kasbrug`, `test_rapport` en `test_nieuwe_analyse` is ook 13.

**Bewijzende tests (aangepast, niet gedraaid in deze stap).**
- `test_historische_multiples`: K/W 20 × 10 / 20 = 10; zonder nettowinst onbeschikbaar met
  "nettowinst_gewone_aandeelhouders ontbreekt". Faalt op de oude code (die zocht de wpa).
- `test_nettoschuld_ebitda_op_balansdatum`: (500 − 100) / 200 = 2 uit `bruto_schuld_totaal`;
  zonder dat begrip de nieuwe reden.
- `test_documentwaarde_en_bron_e_krijgen_geen_wacht`: `netto_omzet` staat open,
  `segmentcijfers` niet.

`ruff check`, `ruff format` en `mypy` slagen op de gewijzigde bestanden; `mypy src` slaagt.
`sh -n` op het live-script slaagt.

**Opmerking.** Ook `bruto_schuld_zonder_leases` en `leaseverplichtingen` zijn nu niet
gedeclareerd en worden dus niet meer in documenten gezocht; bestaande waarnemingen blijven.
De vervangingsvraag voor waarden onder een oudere catalogusversie (`figure_request`, `outdated`)
is ongemoeid: de catalogusversie blijft 19, dus die route vraagt nu niets nieuws.

### Herstelronde 1

- **Importcontract (check.sh).** `valuation.py` mocht `leesbehoefte` niet importeren ("Analytics
  rekent uitsluitend met het eigen contract"). De `leest`-aanroepen zijn uit `historische_multiples`
  weg; de declaratie zit nu in de waarden zelf: `leesbehoefte.Jaarwaarden` toetst elke lezing
  (`get`, `[]`, `in`) met `leest_historie` (gedeclareerd voor `alle_boekjaren` of
  `alle_jaareinden`). `_historie` en `historische_waardering` geven hun boekjaarwaarden zo door,
  dus ook `historische_multiples` en `_jaarmaatstaven` falen bij een niet-gedeclareerde lezing
  (dekt ook R1-F6; de vaste lijsten in `_jaarmaatstaven` zijn weg). `_historie` roept
  `leest("slotkoers", "alle_jaareinden")` aan. Afwijking van de letter van Gewenst gedrag 3:
  `historische_multiples` roept `leest` niet zelf aan; het contract verbiedt dat, het doel
  (een lezing zonder declaratie faalt) blijft gehaald.
- **R1-F1.** Bij een hogere leesversie vraagt `figure_request` een verouderde waarde alleen
  opnieuw als haar begrip gedeclareerd is, en `record_figure_run` trekt een verouderde waarde van
  een niet-gedeclareerd begrip niet in (behalve bij een ingetrokken document, zoals voorheen).
  Bewijs: `test_ma5_…` in `test_documentcijfers_integration.py` herleest het leasedocument onder
  leesversie + 1 met `GELEZEN` zonder de twee leasebegrippen: geen vraag ernaar, beide waarden
  ongewijzigd; daarna loopt de bestaande controle met de volledige set.
- **R1-F2.** Runs onder rekenversie 3 en eerder rekenen hun multiples bij het tonen opnieuw
  (`analyse_multiples`). Die geven nu `wpa=True` door aan `historische_multiples` en via
  `multiples_op_h` aan `horizonmultiples`, dat dan exact de oude route volgt (K/W = koers /
  `wpa_verwaterd_underlying`, met de wpa uit nettowinst en aandelen op de horizon). Hun weergave
  blijft dus gelijk. Bewijs: `test_historische_multiples` met `wpa=True` geeft
  "wpa_verwaterd_underlying ontbreekt" bij aanwezige nettowinst.
- **R1-F3.** `test_nieuwe_analyse_integration.py:278` verwacht rekenversie 13.
- **R1-F4.** In `stap_nieuweanalyse` wordt `na_herrekend` uit `$out` gelezen vóór de K/W-query
  die `$out` overschrijft.
- **R1-F5.** `test_historische_multiples` toetst weer een niet-positieve winst (nul nettowinst:
  onbeschikbaar, "nettowinst_gewone_aandeelhouders is niet positief") naast de ontbrekende.

`ruff format`, `ruff check`, `mypy src` en `lint-imports` (15 kept, 0 broken) slagen; `sh -n` op
het live-script slaagt. Geen tests gedraaid.

### Herstelronde 2

- **R2-F1.** `_historie` begon met een gewone lege dict; zonder afgesloten boekjaar las `bij_p0`
  (en `multiples_op_h`) die zonder declaratiecontrole. De beginwaarde is nu `Jaarwaarden()`, zodat
  ook dat pad elke lezing toetst. Geen aparte test: dezelfde controle als op elk boekjaar.
- **R2-F2.** `_figure_values` sloeg een voorstel voor een niet-gevraagd begrip op als afwijzing
  ("begrip of periode is niet gevraagd"), ook buiten de leesbehoefte. Nu slaat het een voorstel
  van een begrip buiten de leesbehoefte over, zonder waarde en zonder afwijzing; afwijzingen uit
  het samenvoegen van delen (`reading.rejections`) voor zulke begrippen vallen ook weg. Een
  gedeclareerd begrip voor een niet-gevraagde periode blijft een afwijzing. Bewijs: run A in
  `test_ma5_…` (`test_documentcijfers_integration.py`) levert naast netto-omzet ook een
  `segmentcijfers`-voorstel en houdt `accepted 1, rejected 1`; zonder de wijziging is dat
  `rejected 2`.

`ruff format`, `ruff check`, `mypy src` en `lint-imports` (15 kept, 0 broken) slagen. Geen tests
gedraaid.

### Herstelronde 3

- **R3-F1.** Het filter uit herstelronde 2 liet alleen afwijzingen met een gedeclareerd begrip
  door. `merge_readings` meldt een mislukt deel (bijvoorbeeld "deel 2: time-out") zonder begrip,
  dus die melding viel weg. Het filter houdt nu ook afwijzingen zonder begrip; alleen een
  afwijzing van een begrip buiten de leesbehoefte valt weg. Bewijs: run A in `test_ma5_…`
  (`test_documentcijfers_integration.py`) krijgt uit het samenvoegen een afwijzing voor
  `segmentcijfers` en "deel 2: time-out"; de run telt `rejected 2` (de niet-gevraagde periode en
  het mislukte deel) en toont "deel 2: time-out". Zonder de wijziging is dat `rejected 1`.

`ruff format`, `ruff check` en `mypy src` slagen. Geen tests gedraaid.
