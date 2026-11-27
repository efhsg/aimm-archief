# Verslag bouw — rapport-kasblokken

Basis: `b29a958`. Spec: [spec.md](../spec.md).

## Wat er gebouwd is

### Resultaat 1 — p. 3, vier tegels (M)

`rapport_schema._tegels` vervangt de vier oude tegels en leest alleen opgeslagen runvelden:

| Tegel | Waarde | Toelichting |
|---|---|---|
| Waarde bij k_e | `waardering.gewogen_v0` (€, 2 dec.) | `eigenvermogenskosten`; Basis `waardering.v0` en `opwaarts_potentieel` (met teken) |
| Ingeprijsde groei | `omgekeerde_toets.omzetgroei` (%, 1 dec., p.j.) | `omgekeerde_toets.interval` als zoekinterval |
| Omslag-k_e | `omslag_k_e` (%, 1 dec.) | tegenover `eigenvermogenskosten` |
| Tegenover historie (F/M) | `historie.bij_p0.ev_ebitda` (×, 1 dec.) | `historie.ev_band` laag–hoog met jaren, anders `band [ontbreekt: <ev_band.reden>]` |

Een onbruikbare maat toont in het waardevak haar opgeslagen status. Haar eerste reden (met het
aantal overige) staat in de toelichting. Een Basismaat toont status en reden in de toelichting.
De band-lacune staat naast een bruikbare EV/EBITDA bij P0. Er wordt niets nagerekend.

Geometrie: de tegels zijn 32 pt hoger (`valuation.TILES`) en het curvepaneel begint zoveel
lager. De waarde mag terugvallen naar 9 pt en de toelichting naar 7,5 pt. Zo past een status
met reden zonder woordbreuk. Een proef met 15 curvevarianten gaf bij de oude en de nieuwe
geometrie dezelfde uitkomst.

### Resultaat 2 — p. 4, kasbrug J1 (M)

`_kasbrug` vervangt ‘EBIT-marge per boekjaar’. Bron: `scenarios[basis].jaren[0]`. Volgorde:
Beginkas (`begin.cash`), + Operationele kasstroom (`cfo`), − Investeringen (`capex`),
+ Nieuwe schuld, − Aflossing, FCFE (`cash_fcfe`) en, alleen bij een niet-nulbedrag,
+ Emissieopbrengst en − Inkoopcash. Daarna − `dividend` met het label volgens
`methode.uitkeringsbasis` (‘Uitkeerbaar’ bij `capaciteit`, ‘Dividend volgens beleid’ bij
`beleid`), = Eindkas (`eind.cash`) en Buffer (`buffer`). De bedragen staan op de schaal van
p. 4 met 1 decimaal. De staven lopen vanaf nul, zonder cumulatie. De paginavoetnoot zegt:
‘Kasbrug en kasbuffer: Basispad van de run (M); grondslag dividend: economische
uitkeringscapaciteit | dividendbeleid.’ Tekenfunctie: `company._cash_bridge`; `_quality` is
vervallen.

### Resultaat 3 — p. 4, kasbuffer (M)

`_kasbuffer` vervangt ‘Balans’. Bron: `scenarios[basis].liquiditeit`. Per jaar (Opening, J1…)
staan kas, buffer en `ruimte`. Bij `soort` buffertekort of financieringstekort staat in plaats
van de ruimte ‘Buffertekort’ of ‘Financieringstekort’ met het opgeslagen `tekort`, vet.
Tekenfunctie: `company._cash_buffer`. Met de balans vervallen ook de balansafleiding
uit snapshotstanden en het lezen van handwaarnemingen (`Rapportinvoer.waarnemingen`,
`rapport.py`); alleen de balans gebruikte die.

### Buiten de nieuwe blokken, nodig om een tekortrun te renderen

Een run met een kastekort in J1 werd vóór deze bouw met 409 geweigerd. Daardoor kon p. 4 het
A.12-voorbeeld 5 niet tonen. Twee kleine herstellingen:

- P. 1, smal IRR-vak per scenario: alleen ‘waarde (status)’. De redenen staan al bij de
  gewogen IRR; zo zei het bestaande commentaar het al.
- P. 5, gewogen-IRR-label: `min_size=10`, zodat ‘niet financierbaar’ past.

## Bewijs per eis

Tests in `backend/tests/test_rapport.py`. De runs komen uit de rekenkern via nieuwe
fixtureknoppen `jaar1`, `buffer` en `uitkeringsbasis` (`rapport_fixture.run_document`).

- `test_tegels_p3_tonen_runwaarden_status_en_bandlacune`: elke tegelwaarde tegenover de run op
  weergaveprecisie, ook in de getekende p. 3-tekst. Status en reden bij een onbruikbare
  `omslag_k_e` en `omzetgroei`. De band-lacune naast een bruikbare P0-maat, en de band met
  jaren.
- `test_kasbrug_j1_volgt_de_uitkeringsgrondslag[beleid|capaciteit]`: rijen en bedragen gelijk
  aan `jaren[0]`, het label en de voetnoot per grondslag. De beleidsrun heeft nul dividend en
  een eindkas (20) boven de buffer (15).
- `test_kasbrug_toont_emissie_en_inkoop_alleen_bij_een_bedrag`.
- `test_kasbuffer_toont_het_opgeslagen_tekort_met_zijn_soort[Financieringstekort|Buffertekort]`:
  kas −5 bij buffer 30 toont ‘Financieringstekort 5,0’ (MVP A.12, voorbeeld 5), kas 25 toont
  ‘Buffertekort 5,0’, en zonder tekort staat de bufferruimte er.
- Paginering: elke nieuwe test rendert vijf pagina’s. Handmatig zwaarste geval: 11 brugrijen,
  financieringstekort en de lange naam uit de grensproef. Dat gaf vijf pagina’s en is als beeld
  gecontroleerd.
- Live R2-proef (`scripts/verify-ahold-keten-live.sh`), nieuwe stap ‘R2: tegels p. 3 en
  kasblokken p. 4 tegenover de opgeslagen run’. Die stap leest de gebruikte runvelden uit
  `analytics.runs` en vergelijkt tegels, brugrijen, label, voetnoot en kasbufferrijen met de
  PDF-tekst. Elke afronding geldt in beide richtingen. De stap toetst ook dat de controle
  `jaar 1 cash` van het Basispad ‘geslaagd’ is met |verschil| ≤ tolerantie. De bestaande stap
  ‘tekstruimte grens/ahold’ blijft de pagineringsproef.

## Controles

- `cd backend && uv run --locked pytest -q tests/test_rapport.py`: 36 passed.
- `sh scripts/check.sh`: `LAAG 1 GESLAAGD`, exit 0 (`artifacts/check-rapport-kasblokken.log`).
- `docker compose run --build --rm test pytest -q -m integration tests/test_rapport_integration.py`
  (worktreeproject): 1 passed, exit 0 (`artifacts/rapport-integratie.log`).
- Nieuwe live-stap: `sh -n` slaagt. Het ingebedde Python-script is droog gedraaid op
  fixture-PDF’s (pdftotext uit de backendimage, zonder netwerk) voor capaciteit, beleid en een
  financieringstekort met emissie en inkoop: steeds `KASBLOKKEN GETOETST`.
- `sh scripts/verify-ahold-keten-live.sh --acceptatie` is niet gedraaid (live EODHD, acceptatie).

## Tests aangepast

- `test_feitenkaarten_gebruiken_hetzelfde_afgesloten_boekjaar`: alleen het blok ‘Kasstroom en
  uitkeringen’ blijft; de balansasserties zijn vervallen.
- `test_balans_volgt_de_periode_van_de_snapshotdocumentbron`: verwijderd, omdat de spec de
  balans vervangt.

## Open punten

- De echte Ahold-curve is niet getekend met het 32 pt lagere curvepaneel; dat gebeurt pas in de
  live-proef. Past een curvelabel niet, dan laat de bestaande terugval eerst het label van de
  fundamentele lijn weg en daarna de historietegel.
- De historietegel kan zo wegvallen (‘Wegens ruimte in rekenbijlage: historietegel’). Die
  terugval bestond al; de spec noemt hem niet.
