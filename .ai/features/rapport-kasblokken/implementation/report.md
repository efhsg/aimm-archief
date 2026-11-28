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
`beleid`), = Eindkas (`eind.cash`) en Buffer (`buffer`). Kasbrug en kasbuffer delen een
eigen schaal (mrd, mln of geen) uit hun eigen bedragen, met 1 decimaal (zie R1-F2). De staven lopen vanaf nul, zonder cumulatie. De paginavoetnoot zegt:
‘Kasbrug en kasbuffer: Basispad van de run (M); grondslag dividend: economische
uitkeringscapaciteit | dividendbeleid.’ Tekenfunctie: `company._cash_bridge`; `_quality` is
vervallen.

### Resultaat 3 — p. 4, kasbuffer (M)

`_kasbuffer` vervangt ‘Balans’. Bron: `scenarios[basis].liquiditeit`. Per jaar (Opening, J1…)
staan kas, buffer en `ruimte`, één regel per jaar (zie R1-F1 en R2-F1). Bij `soort` buffertekort of financieringstekort staat in plaats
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

## Herstel na review #3531

### R1-F1 — kasbuffer bij H=1, N=9 (hoog)

Wijziging: `company._cash_buffer` tekent elke jaarrij op één regel (8,5 pt, de tekortcel mag
naar 7,5 pt). De rijafstand is `min(15, beschikbare hoogte / aantal rijen)` en moet minstens
10,5 pt zijn. Eerst groeide elke rij met de gemeten tekst plus 4 pt; J9 viel dan buiten het blok.

Bewijs: `test_kasbuffer_toont_elk_jaar_van_een_lange_modelperiode`. De run komt uit de rekenkern
met H=1, N=9, nul kas en nul buffer (nieuwe fixtureknop `n`). De rijen lopen van Opening t/m J9,
de getekende p. 4 toont `J9 | 0,0 | 0,0 | 0,0` en het rapport heeft vijf pagina's. Op de
oude `company.py` en `rapport_schema.py` faalt de test (`ReportError`). Met dezelfde fixture past
de tabel tot N=11 (12 rijen); N=12 geeft ‘kasbuffer past niet op de pagina’.

### R1-F2 — beginkas €2 mrd bij €100 omzet (hoog)

Wijziging: `rapport_schema._kasblokken` kiest één schaal voor kasbrug en kasbuffer uit hun eigen
bedragen. Daarvoor gebruikt het dezelfde `_schaal` als p. 4. Beide kopregels noemen de eenheid
(‘mrd EUR · J1 vanaf …’, ‘mrd EUR · jaarultimo’). De weergave blijft 1 decimaal. Eerst kwam
de schaal uit de omzet (€100 → geen schaal), en ‘2000000000,0’ paste niet in het bedragvak.
De feitenkaart ‘Kasstroom en uitkeringen’ en de omzetgrafiek houden de paginaschaal.

Bewijs: `test_kasblokken_tonen_een_grote_beginkas_in_hun_eigen_eenheid`. De run komt uit de
rekenkern met beginkas 2·10⁹ en €100 omzet (nieuwe fixtureknop `opening`). Kopregels ‘mrd EUR’,
`Beginkas | 2,0` en `= Eindkas | 2,0` getekend, vijf pagina's. Op de oude code faalt de test.

### R1-F3 — Basis-potentieel in de R2-PDF-proef (middel)

Wijziging in `scripts/verify-ahold-keten-live.sh` (stap ‘R2: tegels p. 3 en kasblokken p. 4’):
Basis-V0 en -potentieel worden als één aaneengesloten stuk van de tegel ‘Waarde bij k_e’
gezocht: `k_e <k_e> · Basis <V0>, <potentieel>`. Twee gelijke statussen staan er één keer, net
als in het rapport. Eerst zocht de proef het potentieel op de hele pagina. Bij de droge
proef bleken nog twee notaties van de proef af te wijken van de pagina. Procenten en p. 4-bedragen
groeperen geen duizendtallen, en een negatief eurobedrag heeft het minteken vóór ‘€’. `vormen` en
`euro` volgen nu de pagina.

Bewijs (droog, `artifacts/r2proef/`): het Python-deel van de stap is uit het script geknipt en
gedraaid op `pdftotext -raw` van fixture-PDF's (pdftotext uit
`aimm-rapport-214-test-backend-test`, `--network none`, PDF via stdin):

- `n9` (R1-F1-run), `kas2mrd` (R1-F2-run) en `capaciteit`: exit 0, `KASBLOKKEN GETOETST`. In
  `n9.log` staat `kasbuffer J9 · J9 0,0 0,0 0,0`, in `kas2mrd.log` `Beginkas 2,0`.
- `f3-goed.txt`: tegel `Basis €95,45, −9,0%`, zoekinterval `−9,0% tot 20,0%`, opgeslagen
  potentieel −0,09. De nieuwe proef geeft exit 0.
- `f3-fout.txt`: hetzelfde, maar met `−7,0%` in de tegel. De nieuwe proef geeft exit 1 met
  `AssertionError: ('Waarde bij k_e: k_e en Basis', ['k_e 10,0% · Basis €95,45, −9,0%'])`.
  De proef van de checkpointcommit (`b41eb10`) gaf op dit bestand exit 0
  (`GETOOND Basis t.o.v. P0 · −9,0%`).

### Controles na herstel

- `cd backend && uv run --locked pytest -q tests/test_rapport.py`: 38 passed.
- `sh scripts/check.sh`: `LAAG 1 GESLAAGD`, exit 0 (`artifacts/check-rapport-kasblokken-r1.log`).
- `sh -n scripts/verify-ahold-keten-live.sh`: geslaagd.
- Integratiesuite en `--acceptatie` zijn niet zelf gedraaid (server en acceptatie).

## Herstel na review — R2

Eerst bepaald welke projectieduren het rapportpad ondersteunt. De rekenkern eist N ≥ H zonder
bovengrens. Op de broncommit `b29a958` geeft de fixture-run (H=1, nul kas en buffer) vijf
pagina's bij N = 9, 12, 20, 30, 40, 50, 60, 80 en 100; het rapportpad stelde dus geen grens.
Het checkpoint `a9de0a9` weigerde vanaf N=12 (`artifacts/r2herstel/scripts/nproef.py`).

### R2-F1 — kasbuffer bij H=1, N=12 (hoog)

Wijziging in `company._cash_buffer`: lettergrootte en rijafstand volgen het aantal jaarrijen.
Eerst 8,5 pt; passen de rijen niet, dan 7,5 pt (het minimum van de tekenlaag) met een
rijafstand van minstens één regelhoogte (9 pt). De kolombreedtes volgen de breedste afgeronde
cel per kolom, gemeten met `glyph_width`; de bedragkolommen verdelen de rest. Het blok gebruikt
de binnenbreedte van het kader (x 339, 212 pt). De scheidingslijn staat alleen tussen regels als
er ≥ 2 pt ruimte is; anders raakte ze de cijfers (beeldcontrole). Elke rij blijft één regel en
elke cel één regel (`maxh` = regelhoogte). Past het niet, dan weigert het rapport met ‘kasbuffer
met <n> jaarrijen past niet leesbaar op de pagina’; er valt geen rij weg.

Waarom het nu geldt: tot en met N=12 (13 rijen) past de tabel op 8,5 pt; N=13 en N=14 (15 rijen)
passen op 7,5 pt (rijruimte ≈ 124 pt; regelhoogte 10,2 resp. 9 pt). Het grootteverschil is zichtbaar
in de beeldcontrole van N=12 en N=14.

Bewijs:
- `test_kasbuffer_toont_elk_jaar_van_een_lange_modelperiode`: run uit de rekenkern met H=1,
  N=12, nul kas en buffer. Rijen Opening t/m J12, getekend `J12 | 0,0 | 0,0 | 0,0`, vijf
  pagina's. Faalgeval: N=15 weigert met de melding hierboven. Op de checkpointcode faalt de
  test (`kasbuffer past niet op de pagina`, `artifacts/r2herstel/oud-checkpoint.log`).
- `artifacts/r2herstel/p4proef.log`: N=9, 12 en 14 geven vijf pagina's met elke jaarrij
  getekend. `pdftotext -layout` van p. 4 (N=12, N=14) toont alle rijen; de beeldcontrole van
  het blok bij N=12 en N=14 (`artifacts/r2herstel/pdf/*-p4.png`) is leesbaar.
- Breedteproef (`artifacts/r2herstel/breedte.log`, rijen van een N=14-run vervangen):
  financieringstekort 999,9 in elk jaar, buffertekort 999999,9 bij kas 999999,9 en
  12345,6 mrd passen.

### R2-F2 — beginkas €999.999,99 bij €100 omzet (hoog)

Wijziging in `rapport_schema._kasblokken`: na de schaalkeuze uit de bedragen kiest `_schaal`
opnieuw op de bedragen afgerond op weergaveprecisie (1 decimaal). Haalt een bedrag zo de
volgende grens, dan geldt de volgende eenheid: 999.999,99 wordt ‘1,0’ onder ‘mln EUR’, niet
`1000000,0`; 999.960.000 wordt ‘1,0’ onder ‘mrd EUR’, niet ‘1000,0 mln’. Daarnaast meet de
kasbuffer de kolombreedte uit de afgeronde bedragen (R2-F1), zodat ook ‘999999,9’ past.
`_schaal` zelf en de paginaschaal van de feiten blijven ongewijzigd.

Bewijs:
- `test_kasblokken_tonen_een_grote_beginkas_in_hun_eigen_eenheid`, drie gevallen uit de
  rekenkern met €100 omzet: €2 mrd → ‘mrd EUR’, 2,0; €999.999,99 → ‘mln EUR’, 1,0;
  €999.999,94 → ‘EUR’, 999999,9. Telkens getekend in kasbrug (`Beginkas`, `= Eindkas`) en
  kasbuffer (`Opening | … | 0,0 | …`), vijf pagina's. Het geval €999.999,99 faalt op de
  checkpointcode.
- Schaalgrenzen (`artifacts/r2herstel/p4proef.log`): 999.999,94 → EUR 999999,9;
  999.999,99 → mln 1,0; 1.000.000 → mln 1,0; 999.949.999 → mln 999,9; 999.960.000 → mrd 1,0;
  10⁹ → mrd 1,0; 2·10⁹ → mrd 2,0. Alle vijf pagina's.

### Acceptatieproef en beschermde punten

- De R2-PDF-proef leest de eenheid al uit de PDF (kopregel kasbrug) en rekent daarmee; niet
  gewijzigd. Droog gedraaid (`artifacts/r2herstel/proef/`, Python-deel uit het script,
  `pdftotext -raw` in `aimm-rapport-214-test-backend-test` zonder netwerk): `n12`, `n9`,
  `kas2mrd`, `kas999999_99`, `kas999999_94`, `kas999960000`, `kas999949999` geven elk exit 0 en
  `KASBLOKKEN GETOETST`.
- Feiten p. 4 en overige pagina's: `pdftotext -raw` van vier fixture-runs (standaard, tekort,
  N=9, €2 mrd) op checkpoint- en herstelcode is gelijk, op de willekeurige run- en
  revisie-id's van de fixture na (`artifacts/r2herstel/vergelijk/`). Rekenkern, rekenversie en
  opgeslagen runs zijn niet aangeraakt.

### Grens die blijft (melding)

Niet elke ondersteunde projectieduur past leesbaar op p. 4. Concreet: een geldige v5-run met
H=1, **N=15** en nul kas en buffer (16 jaarrijen) geeft ‘Het bedrijf: kasbuffer met 16
jaarrijen past niet leesbaar op de pagina.’; de broncommit gaf voor die run vijf pagina's. Het
blok (228 × 196 pt naast de kasbrug) houdt op 7,5 pt en 9 pt regelafstand 15 rijen (N ≤ 14).
Twee kolomgroepen naast elkaar passen niet: alleen ‘Bufferruimte’ en ‘Financieringstekort 5,0’
vragen samen al meer dan de halve breedte. Een tweede, theoretische breedtegrens: kas
−999999,9 met ‘Financieringstekort 999999,9’ in één tabel (ongeschaald, net onder €1 mln)
vraagt 219 pt bij 212 pt beschikbaar en weigert ook. Er is geen horizonlimiet toegevoegd; het
rapport weigert in deze gevallen in plaats van rijen weg te laten. Een besluit over N > 14
(bijv. kasbuffer over meer ruimte of naar een andere pagina) vraagt een specwijziging.

### Controles na herstel R2

- `cd backend && uv run --locked pytest -q tests/test_rapport.py`: 40 passed.
- `sh scripts/check.sh`: `LAAG 1 GESLAAGD`, exit 0 (`artifacts/check-rapport-kasblokken-r2.log`).
- `sh scripts/verify-select.sh HEAD` noemt `check.sh` en de integratiesuite; die laatste draait
  de server en is niet zelf gedraaid. `--acceptatie` is niet gedraaid (live EODHD).

## Controles (eerste bouw)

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
- Kasbuffer: vanaf N=15 (16 rijen) weigert het rapport; zie ‘Grens die blijft’ onder R2.
- Een run met een financieringstekort in elk van 9+ jaren strandt al op p. 1: de K(q)-reden is
  te lang voor het vaste voorpaginavak. Dat bestond al vóór deze bouw en valt buiten deze
  opdracht.
