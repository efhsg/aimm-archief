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

## Herstel na review — R3

Na de specwijziging (Resultaat 3 en Meetbare acceptatie ‘Paginering’) begint de kasbuffertabel op
p. 4 en loopt ze door op extra pagina’s als ze daar niet leesbaar past. De verdeling volgt de
beschikbare ruimte; er is geen vaste grens voor N.

### R3-F1 — kasbuffer bij H=1, N=15 (hoog)

Wijziging in `company._cash_buffer` en de nieuwe `company.draw_buffer_pages`:

- Past de hele tabel leesbaar in het blok op p. 4 (8,5 pt, anders 7,5 pt; rijafstand minstens één
  regel), dan staat ze daar en blijft het rapport vijf pagina’s. Dat is de R2-regel.
- Anders staan de eerste rijen op p. 4 (8,5 pt, rijafstand 15 pt) en de rest op vervolgpagina’s
  ná p. 5. Zo blijven ‘Bronnen: p. 5’ en de bronnummers kloppen. Elke vervolgpagina herhaalt de
  paginakop, de titel ‘Kasbuffer · Basispad’, de eenheid (‘EUR · jaarultimo · vervolg van p. 4’)
  en de kolomkoppen. P. 4 zegt ‘vervolg op p. 6’. Een volle vervolgpagina zegt ‘Vervolg op p. 7.’
  en de volgende vervolgpagina noemt de pagina waar ze vandaan komt.
- Per pagina vult `_buffer_fit` zoveel hele rijen als in de ruimte passen (p. 4 ≈ 9 rijen, een
  vervolgpagina 45). Er valt geen rij weg. De weigering ‘kasbuffer met n jaarrijen past niet
  leesbaar op de pagina’ is vervallen.
- `report.render` tekent de vervolgpagina’s na p. 5 en telt ze mee in de paginacontrole.
  Elke vervolgpagina krijgt een eigen bladwijzer.

Waarom het nu geldt: de rijen worden over pagina’s verdeeld in plaats van samengeperst.
Daardoor past elke N ≥ 1.

Bewijs:
- `test_kasbuffer_toont_elk_jaar_van_een_lange_modelperiode[n-paginas]`: runs uit de rekenkern
  met H=1, nul kas en buffer. Alle rijen Opening t/m JN staan in volgorde in de getekende tekst
  van p. 4 en de vervolgpagina’s. Ook het aantal vervolgpagina’s, de herhaalde kolomkoppen en
  ‘vervolg op p. 6’ worden getoetst. N=12 en N=14 geven vijf pagina’s, N=15 geeft zes
  (Opening–J8 op p. 4, J9–J15 op p. 6). N=100 geeft acht pagina’s, dus drie vervolgpagina’s
  (p. 6 J9–J53, p. 7 J54–J98, p. 8 J99–J100).
- Op de code vóór dit herstel falen [15-6] en [100-8] (‘kasbuffer met 16 jaarrijen past niet
  leesbaar’); [12-5] en [14-5] slagen daar ook.
- Beeldcontrole p. 6 van N=100 (`/tmp`, niet bewaard): leesbare tabel met kop, eenheid en
  ‘Vervolg op p. 7.’.

### R3-F2 — breed tekort bij H=1, N=2 (hoog)

Wijziging: `company.buffer_layout` kiest van ruim naar compact de eerste tabelvorm die binnen de
blokbreedte past: 8,5 pt met het tekort op één regel, 8,5 pt met het bedrag onder het label,
dan hetzelfde op 7,5 pt. Het volledige label en het volledige bedrag blijven zo altijd staan.
Een omgeslagen rij telt twee regels hoog in de verdeling over pagina’s. De kolombreedtes
volgen nog steeds de breedste afgeronde cel.

Waarom het nu geldt: ‘Financieringstekort 900000,0’ (vet) paste niet op één regel naast
‘−900000,0’ en ‘900000,0’. Met het bedrag onder het label is de kolom zo breed als
‘Financieringstekort’.

Bewijs:
- `test_kasbuffer_toont_een_breed_tekort_met_label_en_bedrag`: H=1, N=2, buffer 900.000 uit de
  rekenkern (J1 is daar een buffertekort van 900.000). J2 is in de opgeslagen liquiditeit gezet
  op kas −900.000, ruimte −1.800.000, tekort 900.000 en soort financieringstekort (MVP A.12).
  De fixture kan geen negatieve kas maken zonder p. 2 te breken. Getekend:
  `J2 | −900000,0 | 900000,0 | Financieringstekort | 900000,0` en
  `J1 | 0,0 | 900000,0 | Buffertekort | 900000,0`, eenheid ‘EUR · jaarultimo’, vijf pagina’s.
  Op de code vóór dit herstel faalt de test.
- Beeldcontrole van het p. 4-blok: label vet in de stresskleur, het bedrag rechts eronder,
  geen overlap.

### R2-PDF-proef (`scripts/verify-ahold-keten-live.sh`)

- Stap ‘R2: tegels p. 3 en kasblokken p. 4’: het rapport heeft ≥ 5 pagina’s. Meer dan vijf mag
  alleen als p. 4 ‘vervolg op p. 6’ zegt. Elke vervolgpagina moet beginnen met de paginakop
  en titel, eenheid en kolomkoppen tonen. Daarna zoekt de proef elke jaarrij van de opgeslagen
  `liquiditeit` op weergaveprecisie, in volgorde, over p. 4 (na de kasbuffertitel) en de
  vervolgpagina’s. Na een rij moet een spatie volgen, zodat ‘J1’ niet ‘J10’ raakt.
- Stappen ‘R2-controle’ en ‘tekstruimte grens/ahold’: dezelfde paginaregel. Vijf pagina’s
  precies als p. 4 geen ‘vervolg op p. 6’ noemt. Hun overige toetsen gebruiken p. 1–5.
- `sh -n` slaagt. Droog gedraaid (`artifacts/r3herstel/proef/`, Python-deel uit het script,
  `pdftotext -raw` in `aimm-rapport-214-test-backend-test` zonder netwerk):
  `standaard`, `f2`, `n14`, `tekort` (5 pagina’s) en `n15` (6), `n100` (8) geven exit 0 en
  `KASBLOKKEN GETOETST`. Faalgevallen geven exit 1: J53 weggelaten (`n100-zonder-j53`), J20 en J21
  verwisseld (`n100-verwisseld`), J2-tekort 800000,0 (`f2-fout`) en zes pagina’s zonder
  ‘vervolg op p. 6’ (`n15-zonder-verwijzing`).

### Vijfpaginaproeven en beschermde punten

- Grensnaam van de tekstruimteproef (‘Koninklijke Proefmaatschappij voor Voedingsmiddelen en
  Supermarkten Nederland NV’) op fixture-runs (`artifacts/r3herstel/grens.log`): standaard, f2,
  N=14 en tekort geven vijf pagina’s, N=15 zes en N=100 acht. De vervolgkop draagt de lange naam.
- Feiten p. 4 en overige pagina’s: `pdftotext -raw` van p. 1–5 voor standaard, tekort, N=12 en
  €2 mrd is op de code vóór en na dit herstel gelijk, op de willekeurige id’s na
  (`artifacts/r3herstel/vergelijk/`).
- Rekenkern, rekenversie, opgeslagen runs en schema 8 zijn niet aangeraakt. Alleen de renderer
  verdeelt de opgeslagen rijen; er wordt niets berekend.

### Controles na herstel R3

- `cd backend && uv run --locked pytest -q tests/test_rapport.py`: 44 passed.
- `sh scripts/check.sh`: `LAAG 1 GESLAAGD`, exit 0 (`artifacts/check-rapport-kasblokken-r3.log`).
- `sh scripts/verify-select.sh HEAD` noemt `check.sh` en de integratiesuite. De integratiesuite
  draait op de server en is niet zelf gedraaid. `--acceptatie` is ook niet gedraaid (live EODHD).

## Herstel na review — R4

### R4-F1 — paginanummer 100 bij H=1, N=4300 (hoog)

Wijziging in `company.draw_buffer_pages`: het paginanummer van een vervolgpagina krijgt de
gemeten breedte van het volledige nummer (`stringWidth` op 9 pt, plus 2 pt), rechts uitgelijnd
op 559 pt. Vroeger was het vak 14 pt breed; ‘100’ paste daar niet en de renderer weigerde de
PDF wegens tekstoverloop. P. 4 tekent nog steeds zijn vaste ‘4’.

Waarom het nu geldt: de breedte komt uit het nummer zelf, dus elk nummer past.
De verwijzingen ‘Vervolg op p. n+1.’ en ‘vervolg van p. n−1’ staan in brede vakken (523 pt en
de blokbreedte) en hadden dit probleem niet.

Bewijs:
- `test_kasbuffer_vervolg_tekent_paginanummers_vanaf_100`: N=100 met de vervolgpagina’s genummerd
  99–101. Getekend: ‘vervolg van p. 4’ en ‘Vervolg op p. 100.’ op p. 99, ‘| 99 |’,
  ‘vervolg van p. 99’ en ‘Vervolg op p. 101.’ op p. 100, ‘| 100 |’, ‘vervolg van p. 100’, en
  aan het eind ‘J100 … | 101’. Op de code vóór dit herstel faalt de test met
  `Kasbuffer vervolg: tekst te lang; kort inhoudelijk in: 100`.
- Geldige v5-run H=1, N=4300, nul kas en buffer (`artifacts/r4herstel/proefkit-n.py`):
  renderen met de huidige code tot 101 pagina’s (`pagina's 101`, 332 s). In `pdftotext -raw` staat
  op p. 99 ‘Vervolg op p. 100.’ en het nummer ‘99’. P. 100 begint met ‘vervolg van p. 99’,
  toont J4239–J4283 en eindigt met ‘Vervolg op p. 101.’ en ‘100’. P. 101 begint met
  ‘vervolg van p. 100’ en eindigt met ‘J4300 0,0 0,0 0,0’ en ‘101’. De R2-PDF-proef geeft exit 0:
  4301 rijen (Opening–J4300), elk precies één keer en in volgorde. Ze staan op 97 pagina’s
  (p. 4 en p. 6–101) en elke pagina heeft minstens 9 rijen (`artifacts/r4herstel/proef/n4300.log`).

### R4-F2 — R2-PDF-proef leest de kasbuffer per pagina (hoog)

Wijziging in de stap ‘R2: tegels p. 3 en kasblokken p. 4’ van `scripts/verify-ahold-keten-live.sh`.
De proef leest de kasbuffer nu per pagina en niet meer als één doorlopende tekst:

- Stukken: p. 4 vanaf de kolomkoppen na ‘Kasbuffer · Basispad’ tot ‘Bronnen per boekjaar’; daarna
  elke pagina na p. 5, vanaf de kolomkoppen tot ‘Vervolg op p.’.
- Verwijzingen: p. 4 noemt ‘vervolg op p. 6’ precies als er vervolgpagina’s zijn, en verder geen
  enkele vervolgverwijzing. Vervolgpagina n heeft de paginakop, één keer titel, eenheid en
  kolomkoppen, precies één ‘vervolg van p. 4’ (n=6) of ‘vervolg van p. n−1’, en precies één
  ‘Vervolg op p. n+1.’, behalve op de laatste pagina. Die heeft er geen.
- Rijen: elk stuk moet minstens één jaarrij hebben. Zo valt een lege vervolgpagina af. De
  labels van alle stukken samen moeten precies Opening, J1 … JN van de opgeslagen `liquiditeit` zijn.
  Elke rij komt dus één keer voor, in volgorde, zonder ontbrekende of dubbele rijen.
  Elke rij wordt op weergaveprecisie vergeleken met haar opgeslagen moment.
  De proef meldt `KASBUFFER PER PAGINA {pagina: rijen}`.
- Stap ‘R2: tekstruimte grens/ahold’ draait nu ook deze kasblokproef op het eigen rapport.
  De runvelden komen opnieuw uit de variantrun, via dezelfde SQL, nu in de functie `kasvelden`.

Waarom het nu geldt: het geval van de server, een toegevoegde verwijzing naar p. 6 met een lege
vervolgpagina, heeft een stuk zonder jaarrij. Daarop faalt de proef. Een verwijzing zonder
vervolgpagina faalt op de verwijzingstoets.

Bewijs: het Python-deel van de stap (`artifacts/r4herstel/r2-kasblokken.py`, byte-gelijk aan het
script) op `pdftotext -raw` van fixture-PDF’s van de huidige code (`aimm-rapport-214-test-backend-test`,
`--network none`). Logs staan in `artifacts/r4herstel/proef/`. Faalgevallen zijn gemaakt met
`artifacts/r4herstel/manipuleer.py`.

| Geval | Exit | Uitkomst |
|---|---|---|
| `n14` (vijf pagina’s) | 0 | `KASBUFFER PER PAGINA {4: 15}`, `KASBLOKKEN GETOETST` |
| `n14-extra-leeg` (verwijzing p. 6 + lege p. 6) | 1 | `(6, 'kasbuffer zonder jaarrij')` |
| `n15` (zes pagina’s) | 0 | `{4: 9, 6: 7}` |
| `n100` (acht pagina’s) | 0 | `{4: 9, 6: 45, 7: 45, 8: 2}` |
| `n100-dubbel` (J53 ook op p. 7) | 1 | `ontbrekende, dubbele of verschoven rij`, 102 tegen 101 |
| `n100-vorige-fout` (p. 7 ‘vervolg van p. 5’) | 1 | `(7, 'vorige')` |
| `n100-volgende-fout` (p. 6 ‘Vervolg op p. 8.’) | 1 | `(6, 'volgende')` |
| `n100-laatste-verwijst` (p. 8 ‘Vervolg op p. 9.’) | 1 | `(8, 'verwijzingen')` |
| `n4300` (101 pagina’s) | 0 | 4301 rijen op p. 4 en p. 6–101, `KASBLOKKEN GETOETST` |
| `standaard`, `f2`, `tekort` | 0 | `KASBLOKKEN GETOETST` |

Grensproef voor rapporttekst (de lange naam in elke paginakop): `grens-n14` 0, `grens-n14-extra-leeg`
1 (`(6, 'kasbuffer zonder jaarrij')`), `grens-n15` 0, `grens-n100` 0 (`{4: 9, 6: 45, 7: 45, 8: 2}`),
`grens-n100-dubbel`, `-vorige-fout`, `-volgende-fout` en `-laatste-verwijst` 1, en `grens-n4300`
0 (101 pagina’s, 4301 rijen). Ook `grens-standaard`, `grens-f2` en `grens-tekort` geven 0.
De oude R3-faalgevallen (`f2-fout`, `n15-zonder-verwijzing`, `n100-zonder-j53`,
`n100-verwisseld`) falen nog steeds.

### Controles na herstel R4

- `cd backend && uv run --locked pytest -q tests/test_rapport.py -k "vanaf_100 or lange_modelperiode"`:
  5 passed.
- `sh scripts/check.sh`: `LAAG 1 GESLAAGD`, exit 0 (`artifacts/check-rapport-kasblokken-r4.log`).
- `sh -n scripts/verify-ahold-keten-live.sh` slaagt. `--acceptatie` is niet gedraaid (live EODHD).
  De integratiesuite draait op de server.

## Herstel na review — R5

### R5-F1 — R2-PDF-proef toetst vijf pagina’s als de kasbuffer op p. 4 past (hoog)

Wijziging in `scripts/verify-ahold-keten-live.sh`, stappen ‘R2: tegels p. 3 en kasblokken p. 4’
en ‘R2: tekstruimte grens/ahold’. Rekenkern, renderer en rapportinvoer zijn niet gewijzigd.

- Nieuwe functie `kaspast`: leest in de api-container de rapportinvoer van de run
  (`rapport._lees` + `schema8`, dus niet de PDF) en neemt daaruit het kasbufferblok. Daarna
  bepaalt `r2-kaspast.py` of de volledige tabel leesbaar op p. 4 past. Het hergebruikt
  `company.buffer_layout` (leesbare tabelvormen binnen de blokbreedte) en
  `company._buffer_height` (regels × rijhoogte, rijafstand 0). Het meet titel en eenheid met
  `Drawing.text(measure=True)` en gebruikt de blokruimte van 193 pt min 22 pt, de kolomkoppen
  (rijhoogte + 3 pt) en titel en eenheid. Uitvoer: `KASBUFFER PAST OP P. 4 ja|nee`.
- `r2-kasblokken.py` krijgt die verwachting als derde argument. Bij `ja` moet de PDF precies vijf
  pagina’s hebben; bij `nee` meer dan vijf. Vervolgverwijzingen, paginatelling en rijverdeling uit
  de PDF bepalen de verwachting niet. De controles op bedragen, rijvolgorde en verwijzingen zijn
  ongewijzigd.
- Beide proeven roepen `kaspast` aan: de gewone R2-PDF-proef en, per naam, de grensproef voor
  rapporttekst.

Waarom het nu geldt: de verwachting volgt uit de invoer en de renderermaten. Een rapport dat een
passende tabel toch over een zesde pagina verdeelt, heeft zes pagina’s terwijl de verwachting
`ja` is. Daarop faalt de proef, ook als alle rijen en verwijzingen geldig zijn.

Bewijs (`artifacts/r5herstel/`): `r2-kaspast.py` en `r2-kasblokken.py` zijn byte-gelijk uit de
heredocs van het script gehaald. Fixture-PDF’s van de huidige code komen uit `proefkit.py`
(`aimm-rapport-214-test-backend-test`, `--network none`, code via tar op stdin, `pdftotext -raw`).
De manipulatie is gemaakt met `j14-naar-p6.py`. Logs staan in `artifacts/r5herstel/proef/`.

| Geval (grensproef: lange naam in de kop) | Verwachting | Exit | Uitkomst |
|---|---|---|---|
| `grens-n14`, N=14, nul kas en buffer, 5 pagina’s | `ja`, 15 rijen, ruimte 147,48 pt | 0 | `{4: 15}`, `KASBLOKKEN GETOETST` |
| `grens-n14-j14-p6`: J14 op een zesde pagina, geldige verwijzingen | `ja` | 1 | `('kasbuffer past op p. 4: ja', 6, "pagina's")` |
| `grens-n15`, N=15, nul kas en buffer, 6 pagina’s | `nee`, 16 rijen | 0 | `{4: 9, 6: 7}`, `KASBLOKKEN GETOETST` |

De oude proef (`artifacts/r4herstel/r2-kasblokken.py`) gaf op `grens-n14-j14-p6` nog exit 0 met
`{4: 14, 6: 1}` (`proef/oud-grens-n14-j14-p6.log`). Dat is de bevinding.

Gewone R2-PDF-proef (korte naam): `n14` 0, `n14-j14-p6` 1 (zelfde melding), `n15` 0. Ook
`standaard`, `f2`, `tekort` (`ja`) en `n100` (`nee`, `{4: 9, 6: 45, 7: 45, 8: 2}`) geven 0, met
en zonder grensnaam. De R4-faalgevallen falen nog: `n14-extra-leeg` (nu op de paginatelling),
`n100-dubbel`, `-vorige-fout`, `-volgende-fout` en `-laatste-verwijst`, met en zonder grensnaam.

### Controles na herstel R5

- `sh scripts/check.sh`: `LAAG 1 GESLAAGD`, exit 0 (`artifacts/check-rapport-kasblokken-r5.log`).
- `sh -n scripts/verify-ahold-keten-live.sh` slaagt.
- Niet gedraaid: `--acceptatie` (live EODHD) en de container-aanroepen van `kaspast` tegen een
  echte run. `rapport._lees` met `runtime.dossier` volgt hetzelfde patroon als
  `r2-herkomsten.py`. De integratiesuite draait op de server.
- Restpunt: `r2-kasblok.py` gebruikt de private `rapport._lees`. Er is geen publieke lezer van
  de rapportinvoer, en een nieuwe lezer valt buiten deze opdracht.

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
- Kasbuffer: de weigering vanaf N=15 uit R2 is vervallen; zie ‘Herstel na review — R3’.
- Een run met een financieringstekort in elk van 9+ jaren strandt al op p. 1: de K(q)-reden is
  te lang voor het vaste voorpaginavak. Dat bestond al vóór deze bouw en valt buiten deze
  opdracht.

<!-- promptmanager-loop-run-trace run=225 -->
## Runspoor looprun #225

Dit runspoor vat het opgeslagen bewijs van looprun #225 in PromptManager samen. Het detailbewijs staat bij die run in PromptManager, met het runnummer als sleutel, voor zover bewaard en toegankelijk. Het spoor bevat geen controlelogs, prompts of streamuitvoer, bevat geen nieuw AI-oordeel en beoordeelt of wijzigt eerdere tekst in dit verslag niet.

### Run

- Runnummer: 225
- Keten: `Implementation loop`
- Branch: `delivery/run-225-rapport-kasblokken` (bronbranch `main`)
- Gecontroleerde versie van de geaccepteerde release: inhoud `5224c42ac066`, spec `d3547c8bc0f5`

### Release

- Releasecommit: `d8b57f20b81f`
- Mergecommit: `ed9fda1ca67d`
- Gedeployde commit: `ed9fda1ca67d`
- Back-upverwijzing: `[pad weggelaten] (hostpad van de Docker Engine)`
- Eerdere releases, afwijzingen en terugdraaiingen in deze run: geen

### Controles

- Opdracht `sh scripts/check.sh`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `5224c42ac066`, spec `d3547c8bc0f5`
- Opdracht `docker compose run --build --rm test`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `5224c42ac066`, spec `d3547c8bc0f5`
- Eerdere controlerondes: 6

### Reviews

- Reviewronde 1: rol `Loop: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel FAIL, score 6, gecontroleerde versie inhoud `6e7d79515ddd`, spec `dfc899e6d319`, bevindingen: 3
  - hoog: Een geldige v5-run met H=1, N=9 en nul kas en buffer levert op de broncommit vijf pagina’s op, maar strandt in de nieuwe kasbuffertabel op rij J9, waardoor Resultaat 3 en de pagineringseis onhaalbaar zijn voor deze run.
  - hoog: Een geldige éénjaarsrun met €100 omzet en €2 miljard beginkas levert op de broncommit vijf pagina’s op, maar het nieuwe bedragvak weigert de tekst '2000000000,0', waardoor Resultaat 2 voor deze run geen kasbrug oplevert.
  - middel: De R2-PDF-proef zoekt het Basis-potentieel op de hele pagina, waardoor een Basis-tegel met −7,0% slaagt bij een opgeslagen potentieel van −9,0% zodra −9,0% ook in het zoekinterval staat.
  - Tegelijk met de controles (item #3529): controles green in 104 s, review in 216 s
- Reviewronde 2: rol `Loop: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel FAIL, score 7, gecontroleerde versie inhoud `4d2a6ee680dd`, spec `dfc899e6d319`, bevindingen: 2
  - hoog: Resultaat 3 vereist kas, buffer en bufferruimte per jaar, maar een geldige v5-run met H=1, N=12 en nul kas en buffer geeft ‘kasbuffer past niet op de pagina’, terwijl dezelfde run op de broncommit vijf pagina’s oplevert.
  - hoog: Bij een geldige éénjaarsrun met €100 omzet en €999.999,99 beginkas rondt de kasbuffertabel het bedrag af tot '1000000,0' en weigert het rapport wegens tekstoverloop, waardoor Resultaten 2 en 3 ontbreken voor een run die vóór het herstel vijf pagina’s opleverde.
  - Tegelijk met de controles (item #3535): controles green in 105 s, review in 157 s
- Reviewronde 3: rol `Loop: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel FAIL, score 7, gecontroleerde versie inhoud `977e50ea4335`, spec `dfc899e6d319`, bevindingen: 2
  - hoog: Resultaat 3 vereist kas, buffer en bufferruimte per jaar, maar een geldige v5-run met H=1, N=15 en nul kas en buffer geeft ‘kasbuffer met 16 jaarrijen past niet leesbaar op de pagina’, terwijl dezelfde run op de broncommit vijf pagina’s oplevert.
  - hoog: De aangepaste kolombreedtes weigeren een geldige v5-run met H=1, N=2 en in J2 €−900.000 kas, €900.000 buffer en €900.000 financieringstekort, waardoor Resultaat 3 ontbreekt terwijl de broncommit voor dezelfde run vijf pagina’s oplevert.
  - Tegelijk met de controles (item #3541): controles green in 113 s, review in 226 s
- Reviewronde 4: rol `Loop: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel FAIL, score 7, gecontroleerde versie inhoud `b69c0a09430b`, spec `d3547c8bc0f5`, bevindingen: 2
  - hoog: Een geldige v5-run met H=1, N=4300 en nul kas en buffer levert op de broncommit vijf pagina’s op, maar strandt nu bij het tekenen van paginanummer 100 wegens tekstoverloop, waardoor de PDF met alle jaarrijen uit Resultaat 3 ontbreekt.
  - hoog: De R2-PDF-proef meldt voor N=14 ‘KASBLOKKEN GETOETST’ nadat aan de uitvoer een verwijzing naar p. 6 en een vervolgpagina zonder jaarrijen zijn toegevoegd, terwijl alle vijftien rijen al leesbaar op p. 4 staan en de pagineringseis dus vijf pagina’s voorschrijft.
  - Tegelijk met de controles (item #3549): controles green in 114 s, review in 277 s
- Reviewronde 5: rol `Loop: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel FAIL, score 8, gecontroleerde versie inhoud `7b528c439de1`, spec `d3547c8bc0f5`, bevindingen: 1
  - hoog: De pagineringseis schrijft vijf pagina’s voor als de hele kasbuffertabel leesbaar op p. 4 past, maar de R2-PDF-proef meldt ook bij de tekstruimtegrens ‘KASBLOKKEN GETOETST’ voor N=14 nadat J14 naar een overbodige zesde pagina is verplaatst, terwijl alle vijftien rijen leesbaar op p. 4 passen.
  - Tegelijk met de controles (item #3555): controles green in 131 s, review in 80 s
- Reviewronde 6: rol `Loop: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel PASS, score 9, gecontroleerde versie inhoud `5224c42ac066`, spec `d3547c8bc0f5`, bevindingen: 1
  - middel: De pagineringstoets geeft het volledige kasbufferblok als één procesargument door, waardoor de geldige grensrun met N=4300 na het renderen van 101 pagina’s bij 454.920 bytes strandt op ‘Argument list too long’ voordat de proef de 4.301 jaarrijen kan controleren.
  - Tegelijk met de controles (item #3561): controles green in 110 s, review in 178 s

### Acceptatieproeven

- Versie `d8b57f20b81f`: AKKOORD

### Eigenaarsbesluiten

- 2026-11-28 01:58:20: release geaccepteerd, archiveren gekozen

Onveilig detail, zoals een geheime waarde of een absoluut lokaal pad, is weggelaten.
