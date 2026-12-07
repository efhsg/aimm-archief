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
