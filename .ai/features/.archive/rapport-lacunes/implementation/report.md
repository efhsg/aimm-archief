# Verslag bouw — rapport-lacunes

Basis: `0f7538e`. Spec: [spec.md](../spec.md). Bouwcommit: `05b4d64`.

## Wat er gebouwd is

### Resultaat 1 — koersbereik (F), p. 1

- `Evidence.close_range(waarde, begin, eind)` leest via de nieuwe opslagmethode
  `revisions_with_close` elke bronrevisie (normalisatieversie) van de levering die de
  vastgelegde slotkoers bevat. `close_extremes` kiest per revisie de laagste en hoogste slotkoers
  na `begin` tot en met `eind`. Bij gelijke uitersten wint de recentste handelsdag.
- Geen bereik (lacune) als P0 niet uit precies één EODHD-bron komt, als het venster leeg is of
  als meer dan één revisie P0 bevat. `rapport._lees` toetst ook of de
  notering van de levering bij het aandeel hoort (Securities).
- Venster: `koersvenster`, de 12 maanden tot en met de koersdatum van de run; de dag precies een
  jaar eerder valt erbuiten. `p0_waarde` is de bestaande P0-herleiding, nu als functie die ook
  `_p0_bronnen` gebruikt.
- P. 1 tekent lijn, uitersten met handelsdatum en bedrag op centen (afgerond vanuit de Decimal),
  en de bronmarkering van de P0-levering. Op p. 5 omvat het datumbereik van die levering ook de
  dagen van beide uitersten.

### Resultaat 2 — controlepunten (M), p. 2

- `_controlepunten` maakt twee rijen voor elke slotkoers: KOPEN op of onder K(q) en VERKOPEN
  boven K(houdgrens). Daarna volgt per zoneomslag van p. 1 een rij ‘bij een nieuwe analyse’
  met naam, aannametekst en zone.
- Een onbruikbare grens toont haar status met de opgeslagen redenen (`Maat.reden`).
  Een bruikbare grens bij een modelzone zonder label toont de zonestatus.
- Zonder KOPEN-, VERKOPEN- of omslagrij blijft `[ontbreekt: controlepunten]` onder de
  statusregels staan.
- De volgtabel tekent kleiner dan in de skill: 10 eenheden, dus 7,5 pt na schaling. DREMPEL is
  de breedste kolom. Zo passen beide drempels en vier omslagen. Een tabel die niet past, geeft
  de bestaande weigering ‘Prijs en kwaliteit’ (HTTP 409).

### Resultaat 3 — omzetblootstelling en deeloordelen (O)

- Ze staan in `ONDERBOUWINGSVELDEN` en vallen onder dezelfde regels via `check_onderbouwing`.
  CLI-help en OpenAPI-typen zijn bijgewerkt. Een migratie is niet nodig: de jsonb-lijst
  beperkt veldnamen niet.
- P. 4 toont beide velden in de samenvatting, elk met de volledige tekst en bronmarkeringen.
  Een ontbrekend veld houdt zijn lacune. De samenvatting mag nu tot 110 pt hoog worden en
  zakt zo nodig naar 8,5 pt. De inhoud eronder schuift mee.

### Acceptatiescript

`scripts/verify-ahold-keten-live.sh`:

- **Stappentabel.** `rapport-lacunes` staat bij `r2rapport` en `tekstruimte`. De nieuwe stap
  `koersbereik` hangt af van `r2rapport`.
- **`koersbereik`.** Vergelijkt het bereik van het rapport exact (Decimal en datum) met de
  uitersten uit `evidence.price_observations` van de P0-revisies. Toetst datums, bedragen op
  centen en de markering `EODHD · <levering>` op p. 5. Voegt daarna tijdelijk revisie 32000
  van dezelfde levering toe, met dezelfde P0 en een hoger slot op een andere handelsdag.
  Toetst de lacune, verwijdert de revisie en toetst in een nieuwe PDF dat het bereik terugkomt.
- **`r2-controle`.** Toetst op p. 2 de twee drempelrijen. Per omslag van p. 1 toetst het
  naam, aannametekst en zone ‘bij een nieuwe analyse’. Tesco ontbreekt in de volgtabel.
- **Tekstruimte.** De proefupload krijgt een derde passage. De grens- en Ahold-proef leggen
  zes velden vast, waarvan de twee nieuwe elk een eigen vindplaats hebben (publicatie passage
  2, upload passage 3). `r2-tekstruimte` volgt hun markering op p. 4 naar document, passage
  en revisie op p. 5.
- **Link.** De gemelde link heet ‘Rapport R2 (klik Rapport maken)’.

## Bewijs per eis

| Eis | Test |
|---|---|
| Koersbereik met koersen, gelijke uitersten, venstergrens, centen, markering | `test_rapport.py::test_koersbereik_geeft_de_uitersten_van_het_venster_met_de_recentste_gelijke_dag` |
| Lacune: andere uitersten per revisie, leeg venster, geen of twee EODHD-bronnen | `test_rapport.py::test_koersbereik_is_een_lacune_zonder_koersen_of_eenduidige_p0_bron` |
| Revisies tegen PostgreSQL (één revisie → bereik, twee met dezelfde P0 → lacune) | `test_evidence_integration.py::test_koersbereik_leest_alleen_een_eenduidige_revisie_van_de_p0_levering` |
| Twee drempels met omslag; overloop weigert met ‘Prijs en kwaliteit’ | `test_rapport.py::test_controlepunten_tonen_beide_modeldrempels_en_de_zoneomslag` |
| Grensstatus, zonestatus en de lacune bij alleen statusregels | `test_rapport.py::test_onbruikbare_grens_en_zone_zonder_label_geven_statusregels_met_lacune` |
| Beide velden geldig; leeg, te lang of zonder bron geweigerd | `test_rapport.py::test_onderbouwing_aanvaardt_beide_nieuwe_velden_en_weigert_leeg_of_zonder_bron` |
| P. 4 met tekst en vindplaats, of de lacune | `test_rapport.py::test_omzetblootstelling_en_deeloordelen_staan_op_p4_met_hun_vindplaats` |
| CLI: velden en citaten na herextractie ongewijzigd; bron van een ander effect geeft exit 1 | `test_onderbouwing_integration.py` (eerste test, uitgebreid) |
| HTTP: overlopende volgtabel geeft 409 zonder PDF, ‘Prijs en kwaliteit’ | `test_rapport_integration.py` (Ahold-HTTP-proef, uitgebreid) |

## Controles vóór herstel (waargenomen)

- `sh scripts/check.sh`: exit 0, ‘LAAG 1 GESLAAGD’, 636 unit-tests geslaagd.
- Integratie in Docker: `docker compose run --build --rm test pytest -m integration -n 3
  tests/test_evidence_integration.py tests/test_onderbouwing_integration.py
  tests/test_rapport_integration.py`: exit 0, 19 passed.
- `sh scripts/verify-f2.6.sh` (geselecteerd door `verify-select.sh`): op de bouwcommit exit 0,
  log `artifacts/verify-f2.6-20261128T035240Z.log`. De eerste poging liep vóór de commit en
  weigerde in stap 0 (‘commit eerst de werkboom’).
- Zwaarste lokale proef: naam van 80 tekens, zes velden van 300 tekens, vier boekjaren, een
  koersbereik, beide drempels en vier omslagen met de Ahold-aannameteksten. Uitkomst: vijf
  pagina's. De volgtabel eindigt op y = 1050 van de grens 1060. `pdftotext -bbox` (backendimage)
  vond geen overlap en geen woorden buiten het afdrukgebied.
- Droogproef van de nieuwe scriptcontroles op `pdftotext -raw` van een lokaal gerenderde PDF.
  `koersbereik-controle.py`, het volgtabelblok uit `r2-controle.py` en de zesveldenlus uit
  `r2-tekstruimte.py` slaagden. Alle ingebedde Python-blokken compileren; `sh -n` slaagt.
- `sh scripts/verify-ahold-keten-live.sh --acceptatie` is niet gedraaid: live-data, in de
  acceptatieomgeving. De uitkomst is onbekend.

## Herstel na review R1

Herstelcommit `3605a19`, vanaf checkpoint `8c810d9`. De geaccepteerde
[`spec.md`](../spec.md) heeft SHA-256
`1e372fa83e483772129ba138771a419b34afc2777206156b355f00391055c593`.

| Bevinding | Herstel en waarneming |
|---|---|
| R1-F1 | `Evidence.close_range` eist precies één bronrevisie die P0 bevat. De HTTP-proef met echte opslag in de testdatabase leverde eerst €30,00 (1 juni) en €36,00 (3 augustus) op p. 1. Een tweede revisie van dezelfde levering behield die waarden en datums en P0 €34,58. Alleen de koers op 1 juli wijzigde van €32,00 naar €33,00. De volgende download toonde op p. 1 `[ontbreekt: koersbereik laatste 12 maanden]`. De Evidence-integratietest controleert hetzelfde revisiegedrag via hernormalisatie. |
| R1-F2 | De volgtabel gebruikt `Maat.reden()` bij een onbruikbare grens. De tekstextractie van een berekende geblokkeerde proefrun toonde op p. 2 bij K(q) én K(houdgrens) de status ‘geblokkeerd’, ‘EBITDA niet positief’ en ‘Jaar 1: financieringstekort van 10.0’. Onder de twee statusregels stond `[ontbreekt: controlepunten]`. De bestaande HTTP-integratieproef gaf bij overloop 409 zonder PDF en met ‘Prijs en kwaliteit’. |
| R1-F3 | De acceptatiecontrole eist exact vijf pagina’s en zes opgeslagen proefteksten van elk 300 tekens. De lokale HTTP-grensproef gebruikte de naam van 80 tekens, vier synthetische boekjaren, het CAPM-alternatief en de vijf bestaande Ahold-gevoeligheden. De PDF telde vijf pagina’s. Vier omslagen op p. 2 kwamen overeen met naam, aannametekst en zone op p. 1. De geblokkeerde Tesco-variant stond buiten de volgtabel. Op p. 4 stonden beide teksten volledig. `[4]` leidde naar de proefpublicatie, passage 2, revisie `de62f9fc`. `[5]` leidde naar de proefupload, passage 3, revisie `82f78c8a`. Poppler vond geen tekstoverlap of tekst buiten het afdrukgebied. De opmaak paste met deze proefinvoer. |
| R1-F4 | Het acceptatiescript kiest de hoogste slotkoers van een andere handelsdag binnen het venster en verhoogt die tot boven het oude maximum. De lokale HTTP-proef gebruikte de SQL en PDF-controle uit het script. In revisie 32000 bleef het minimum €34,58 (P0, 20 november) en werd het maximum op 3 augustus €37,00 in plaats van €36,00. P. 1 toonde de lacune. Na verwijdering kwam het oorspronkelijke bereik terug met identieke paginatekst. |

### Uitvoering bij herstel

- `cd backend && uv run --locked pytest -q tests/test_rapport.py` gaf 51 geslaagde tests
  (exit 0, `artifacts/herstel/unit.log`).
- `docker compose run --build --rm test pytest -q -m integration tests/test_rapport_integration.py tests/test_evidence_integration.py tests/test_onderbouwing_integration.py`
  gaf 18 geslaagde tests (exit 0, `artifacts/herstel/integratie.log`).
- De lokale PDF-proeven draaiden in de Compose-testcontainer met
  `pytest -q -s -m "" tests/test_delivery_proof.py` (exit 0, 2 geslaagd). De proefinvoer,
  PDF’s, ruwe `pdftotext -raw`-uitvoer en het log `pdf-proeven.log` staan lokaal onder
  `artifacts/herstel/`. De testcontainer gebruikte `aimm_test`.
- Ruff format en lint, mypy, alle 15 importcontracten, `git diff --check`,
  `sh -n scripts/verify-ahold-keten-live.sh` en compilatie van de 21 ingebedde
  Python-blokken slaagden.
- `sh scripts/verify-f2.6.sh` slaagde op de schone herstelcommit (exit 0,
  `artifacts/verify-f2.6-20261128T040706Z.log`).

### Openstaand bewijs

De controles `sh scripts/check.sh` en de volledige integratiesuite draaien op de server in
de bouwlus. Voor de herstelcommit zijn de serverresultaten nog open. De live-Ahold-keten
met EODHD/ESEF en de eigenaarstest in de browser zijn nog open. De lokale grensproef
gebruikt de proefdocumenten uit het acceptatiescript en synthetische bedrijfs- en koersdata.

## Herstel P1-F1 na live-acceptatie

Checkpoint `619dea0`. De [opgeslagen acceptatierun](../../../../../artifacts/acceptatie/verify-ahold-keten-live.log)
stopte in stap 16 met `AssertionError: ('EV/EBITDA per scenario', 'VERKOPEN')`.
Een nieuwe HTTP-download van de bewaarde Ahold-run, gevolgd door `pdftotext -raw`, reproduceerde
dezelfde fout met de controle van het checkpoint (exit 1, `artifacts/p1-f1/voor.log`).
P. 1 toont eerst ‘EV/EBITDA per scenario’ met KOPEN en direct daarna ‘Ander scenariogewicht’
met VERKOPEN. De EV/EBITDA-aannametekst loopt over twee regels.

- **Ahold-PDF, Resultaat 2.** Stap 16 van `scripts/verify-ahold-keten-live.sh` begrenst
  elke gevoeligheid op p. 1 vóór het samenvoegen van de tekstregels. Daardoor kan de
  VERKOPEN-zone van ‘Ander scenariogewicht’ niet bij ‘EV/EBITDA per scenario’ terechtkomen.
  De functies van stap 16 draaiden tegen de bewaarde Ahold-run, met snapshot- en
  documentgegevens uit het acceptatielog. De HTTP-download, tekstextractie en
  `python3 artifacts/p1-f1/r2-controle.py` gaven exit 0 (`artifacts/p1-f1/stap-16.log`).
  P. 2 toont de drie omslagen met hun naam, volledige aannametekst en zone onder
  ‘bij een nieuwe analyse’. De geblokkeerde Tesco-variant en de EV/EBITDA-variant
  ontbreken in de volgtabel.
- **Faalproeven.** Dezelfde Python-controle gaf exit 1 wanneer op p. 2 achtereenvolgens
  de naam, aanname, zone of het controlemoment was gewijzigd, of een Tesco-rij of
  EV/EBITDA-rij was toegevoegd. De afzonderlijke logs staan onder `artifacts/p1-f1/`.
- **PDF-grensproef.** De herhaalde lokale HTTP-proef met synthetische koers- en
  bedrijfsdata gebruikte een naam van 80 tekens, vier boekjaren, de Ahold-gevoeligheden
  en zes onderbouwingsvelden van elk 300 tekens. De PDF telde vijf pagina’s. De aangepaste
  controle accepteerde alle vier omslagrijen. De controle volgde de volledige teksten voor
  omzetblootstelling en deeloordelen van p. 4 naar hun afzonderlijke vindplaatsen en
  extractierevisies op p. 5. `pytest -q -s -m "" -p no:cacheprovider tests/test_delivery_proof.py::test_delivery`
  in de Compose-testcontainer gaf één geslaagde proef (exit 0, `artifacts/p1-f1/grensproef.log`).

`sh -n scripts/verify-ahold-keten-live.sh`, compilatie van alle 21 ingebedde Python-blokken
en `git diff --check` slaagden. Het herstel bestaat uit de controle in stap 16 en dit verslag.
De volledige live-acceptatie, de eigenaarstest in de browser en laag 1 op deze herstelcommit
blijven onderdeel van de serveracceptatie.

<!-- promptmanager-loop-run-trace run=229 -->
## Runspoor looprun #229

Dit runspoor vat het opgeslagen bewijs van looprun #229 in PromptManager samen. Het detailbewijs staat bij die run in PromptManager, met het runnummer als sleutel, voor zover bewaard en toegankelijk. Het spoor bevat geen controlelogs, prompts of streamuitvoer, bevat geen nieuw AI-oordeel en beoordeelt of wijzigt eerdere tekst in dit verslag niet.

### Run

- Runnummer: 229
- Keten: `Implementation loop`
- Branch: `delivery/run-229-rapport-lacunes` (bronbranch `main`)
- Gecontroleerde versie van de geaccepteerde release: inhoud `b957211f5475`, spec `1e372fa83e48`

### Release

- Releasecommit: `5d35e7e480f7`
- Mergecommit: `c97ed1d23946`
- Gedeployde commit: `c97ed1d23946`
- Back-upverwijzing: `[pad weggelaten] (hostpad van de Docker Engine)`
- Eerdere releases, afwijzingen en terugdraaiingen in deze run: geen

### Controles

- Opdracht `sh scripts/check.sh`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `b957211f5475`, spec `1e372fa83e48`
- Opdracht `docker compose run --build --rm test`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `b957211f5475`, spec `1e372fa83e48`
- Eerdere controlerondes: 2

### Hoofdbranch

- Hoofdbranch `55889c1b1033` samengevoegd vóór de review: merge `5d35e7e480f7`
- Controles op het samengevoegde resultaat (item #3627): uitkomst green

### Reviews

- Reviewronde 1: rol `Loop: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel FAIL, score 6, gecontroleerde versie inhoud `6accd62fd315`, spec `1e372fa83e48`, bevindingen: 4
  - hoog: Resultaat 1 vereist een lacune bij een onherleidbare bronrevisie, maar twee revisies van dezelfde levering met P0 34,58, dezelfde gedateerde extrema 30 en 36 en een tussentijdse slotkoers van respectievelijk 32 en 33 leveren op p. 1 toch het bereik 30–36 op.
  - hoog: Resultaat 2 vereist de opgeslagen status en reden op p. 2, maar de geblokkeerde proefrun met zowel niet-positieve EBITDA als een financieringstekort toont bij beide grenzen alleen de EBITDA-reden en ‘(+1)’.
  - hoog: De meetbare acceptatie voor Tekstruimte vereist exact vijf pagina’s bij de grensproef met zes velden van 300 tekens, maar de paginacontrole accepteert ook zes pagina’s zodra p. 4 ‘vervolg op p. 6’ bevat.
  - middel: Als de P0-handelsdag ook de laagste slotkoers heeft, verlaagt de lacuneproef P0 zelf in revisie 32000, waardoor het rapport het oorspronkelijke bereik blijft tonen en de proef faalt zonder de vereiste ambiguïteit te hebben aangemaakt.
  - Tegelijk met de controles (item #3609): controles green in 54 s, review in 209 s
- Reviewronde 2: rol `Loop: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel PASS, score 9, gecontroleerde versie inhoud `610a064a1212`, spec `1e372fa83e48`, bevindingen: geen bevindingen
  - Tegelijk met de controles (item #3617): controles green in 52 s, review in 79 s
- Reviewronde 3: rol `Loop: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel PASS, score 9, gecontroleerde versie inhoud `b957211f5475`, spec `1e372fa83e48`, bevindingen: geen bevindingen
  - Tegelijk met de controles (item #3627): controles green in 67 s, review in 67 s

### Acceptatieproeven

- Versie `619dea0df67c`: AFKEUREN
  - P1-F1: Expected: Het verify-script slaagt. Observed: k (most recent call last): 2026-11-28T10:47:14Z File "\[pad weggelaten\]", line 87, in \<module\> 2026-11-28T10:47:14Z assert zone == g\["modelzone"\]\["waarde"\], (g\["naam"\], zone) 2026-11-28T10:47:14Z ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^ 2026-11-28T10:47:14Z Asse…
- Versie `5d35e7e480f7`: AKKOORD

### Eigenaarsbesluiten

- 2026-11-28 12:02:16: release geaccepteerd, archiveren gekozen

Onveilig detail, zoals een geheime waarde of een absoluut lokaal pad, is weggelaten.
