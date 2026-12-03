# Servercontroles draaien meer dan de essentie

**Status:** open
**Vastgelegd:** 3 december 2026 (lusrun 302, servercontroles item 5348; besluit Erwin: eerst tot de essentie beperken)
**Herkomst:** code op `main`, alleen gelezen; geldt voor elke lusrun.
**Git-basis bij onderzoek:** `57463ae`

## Symptoom

De servercontroles van lusrun 302 (spec 33) duurden 3:02, tegen een norm van hooguit 2 minuten. Ze startten alle vier
om 21:58:38 en liepen parallel: `verify-invoerbehoud.sh` 171 s, `verify-f2.6.sh` 163 s, de integratiesuite 159 s
(30 van de 31 bestanden, met `--build`) en `check.sh` 70 s.

## Oorzaak

- **Browserproef buiten haar doel.** `scripts/invoerbehoud.mjs` begon als ‘de enige browserproef’ voor invoerbehoud
  (proef 1: notitie bij 401; proef 2: open blok in Bevestiging bij een mislukte herlezing). Er kwamen proeven en
  controles bij voor presentatie en stromen: nieuwe analyse met 503, geblokkeerde zone, knophiërarchie, badges,
  **Rapport maken**, verwijderen op 375 px en documentaantallen (`analysis`, `deletion`, `documentDeletion`), samen
  212 `expect`-regels. `scripts/verify-select.sh` selecteert de proef ook bij elke wijziging aan
  `frontend/src/components/security-analyses.tsx`.
- **`verify-f2.6.sh` te breed geselecteerd.** Het script dekt volgens zijn kop alleen wat de integratiesuite niet dekt:
  de import via de CLI over het netwerk met een nepleverancier, nul leveranciersrequests bij lezen en geen sleutel in
  logs. De selector start het ook bij `evidence/api.py`, `contracts.py`, `normalization.py` en `adapters/postgres.py`.
- **Integratiesuite niet tot de kern beperkt.** `scripts/relevante-tests.py` volgt de importgraaf transitief; vrijwel
  elke test importeert Evidence. [testing.md](../../../../.claude/rules/testing.md) houdt alleen essentiële tests (‘Een
  niet-essentiële test gaat weg’), maar de 31 integratiebestanden zijn daar niet op getoetst.

## Gewenst gedrag

1. **Browserproef.** `invoerbehoud.mjs` houdt alleen proef 1 en 2 (invoerbehoud bij 401 en bij een mislukte
   herlezing). `analysis`, `deletion` en `documentDeletion` en hun hulpfuncties verdwijnen. De selector start
   `verify-invoerbehoud` alleen bij de componenten van die twee proeven en `api-client.ts`, niet meer bij
   `security-analyses.tsx`. De kop van het script en `testing.md` blijven ‘de enige browserproef: invoerbehoud’.
2. **`verify-f2.6.sh`.** De selector start het alleen bij `evidence/adapters/eodhd.py`,
   `application/cli.py` (`aimm import eodhd`) en `scripts/eodhd-fake.mjs`.
3. **Integratiesuite.** Elk integratiebestand wordt getoetst aan de kern van `testing.md`: rekenregels en bronregels,
   dataverlies en snapshots, toegang en geheimen, back-up, release en deploy. Een bestand of test daarbuiten gaat weg;
   per regel blijft één normaal en één faalgeval. De Reparatie noemt per bestand ‘blijft’ of ‘weg’ met de reden.
4. Geen versnelling in deze opdracht (gedeelde stacks, `--build`); die volgt alleen als de servercontroles daarna nog
   boven 2 minuten liggen.

## Acceptatie

- `sh scripts/check.sh` slaagt.
- `sh scripts/verify-select.sh` op de padenset van lusrun 302 (`git diff --name-only 57463ae...` van
  `delivery/run-302-33-opening-op-de-peildatum`) noemt `check.sh` en de integratiesuite, zonder `verify-invoerbehoud`
  en zonder `verify-f2.6`.
- `sh scripts/verify-invoerbehoud.sh` slaagt met alleen proef 1 en 2.
- De servercontroles van de eerstvolgende lusrun met een Evidence-wijziging duren hooguit 2 minuten (loopfeiten).

## Buiten deze opdracht

Versnellen van de verify-scripts, de unittests in `check.sh`, en live-proeven (`verify-*-live.sh`).

## Reparatie

**Oorzaak.** De drie selecties groeiden mee met elke feature: `invoerbehoud.mjs` kreeg proeven
voor presentatie en stromen, de selector koppelde `verify-f2.6` aan de hele Evidence-kern en
`verify-invoerbehoud` aan `security-analyses.tsx`, en de integratietests kregen varianten per
bug in plaats van één normaal en één faalgeval per regel.

**Wijziging.**

- `scripts/invoerbehoud.mjs`: alleen `notes` (proef 1) en `confirmation` (proef 2) blijven;
  `analysis`, `deletion`, `documentDeletion` en de alleen daar gebruikte `longSource` zijn weg
  (1170 → 240 regels, 212 → 22 `expect`-regels). De kop van `verify-invoerbehoud.sh` noemt
  verwijderen op 375 px niet meer. `testing.md` noemt de browserproef niet en bleef ongewijzigd.
- `scripts/verify-select.sh`: `verify-invoerbehoud` niet meer bij `security-analyses.tsx`;
  `verify-f2.6` alleen bij `evidence/adapters/eodhd.py`, `application/cli.py` en
  `scripts/eodhd-fake.mjs` (niet meer bij `postgres.py`, `api.py`, `normalization.py`,
  `contracts.py`).
- Integratiesuite, per bestand getoetst aan de kern van `testing.md`:

| Bestand | Oordeel | Reden |
|---|---|---|
| `test_aanbevelingsopdracht` | blijft | dataverlies: advies en PDF blijven na een mislukte herpoging; citaten |
| `test_bevestiging_http` | blijft | bronregel: keuze legt alleen de getoonde waarde vast, geen leveranciersrequest |
| `test_boekjaren` | blijft | bronregel: boekjaren uit ESEF, geen leverancier op het leespad |
| `test_document_delete` | blijft | dataverlies: gedeeld bestand, dossiergrens, rechten `aimm_app` |
| `test_document_text` | blijft | bronregel: tekst per pagina, geen tekst over de dossiergrens |
| `test_document_url` | blijft | bronregel: herkomst, geen web op lees- of extractiepad |
| `test_document_volledig_verwijderen` | blijft | dataverlies: document met keuze, snapshot of citaat |
| `test_documentcijfers` | blijft | bronregel: normaal (ma5), faal (ma6), andere onderneming |
| `test_documents` | blijft | dataverlies: bytes ongewijzigd en binnen het dossier |
| `test_eerste_analyse` | blijft, ingekort | rekenregels en opslag; zie hieronder |
| `test_esef_import` | blijft | bronregel en dataverlies bij een mislukte filing |
| `test_esef_leidend` | blijft | bronregel ESEF leidend en onveranderlijk snapshot |
| `test_evidence` | blijft | dataverlies bij een mislukte import; geen leverancier bij lezen |
| `test_identity` | blijft | dataverlies: migratie behoudt identiteit, geen halve schrijving |
| `test_import_http` | blijft | bronregel: geen bronverkeer bij lezen of afwijzen |
| `test_keuze_snapshot` | blijft | snapshots en rechten `aimm_app` |
| `test_market` | blijft | bronregel slotkoersvaluta, toegang, bronbehoud |
| `test_marktgegevens` | blijft, ingekort | bronregel marktimport en snapshot; zie hieronder |
| `test_marktinvoer` | blijft | keten CLI → snapshot → analyse zonder leveranciersverkeer |
| `test_nieuwe_analyse` | blijft | bronregel koers van eigen aandeel en valuta; geen tweede run |
| `test_notes` | blijft | dataverlies: revisie tegen ongemerkt overschrijven |
| `test_onderbouwing` | blijft | onveranderlijke citaten; geciteerd document blijft |
| `test_reporting_identity` | blijft | uniciteit en rollback van de rapportage-identiteit |
| `test_runopslag` | blijft | opgeslagen run leesbaar, rechten, q-toets normaal en faal |
| `test_security_delete` | blijft | dataverlies: hele dossier weg, ander aandeel intact |
| `test_seed` | blijft | geen halve identiteit; `verify-test-databases.sh` gebruikt dit bestand als proef |
| `test_sensitivity` | blijft | opgeslagen v6-run blijft ongewijzigd (snapshotbehoud) |
| `test_snapshot_analyse_verwijderen` | blijft | dataverlies bij verwijderen van snapshot of analyse |
| `test_snapshot_http` | blijft | snapshot: niet dubbel, geen cijferverlies, eigen onderneming |
| `test_testdatabase` | blijft | toegang: de fixture wist alleen de eigen testdatabase |
| `test_waarneming` | blijft | bronregel: waarneming met vindplaats, document met verwijzing blijft |

Weg binnen de ingekorte bestanden (samen 10 testgevallen minder):

- `test_eerste_analyse`: `test_replay_4635_correct_label` (3 gevallen) weg, want dezelfde
  regel (dividendvloer per aandeel) als `test_dividendschaal`; daarvan `tekort` weg (rekenregel
  financieringstekort hoort in de unittests), blijven `fout` en `herstel`. Promptinterval:
  `herstel` weg, blijven `fout` en `geldig`. `api_toegang`: 2 weigeringen weg, blijven 0 en 3.
  `tot_aanbeveling_en_pdf`: de variant zonder modelzone weg, blijven gelukt en mislukt.
- `test_marktgegevens`: import `(False, False, historisch)` weg (historische notering blijft
  in de lokale en de foutvariant); overlappende EUR-imports houden `zoeken` en `vastleggen`
  (vóór en na de lock), `rentebron` en `bronverzoek` weg.

**Bewijs.** Geen nieuwe test: de wijziging snoeit controles. Uitgevoerd in deze stap:
`ruff format --check` en `ruff check` op beide testbestanden en `mypy` (217 bestanden) slagen;
`node --check scripts/invoerbehoud.mjs` slaagt; `sh scripts/verify-select.sh --check` meldt een
volledige koppeling. Een kopie van de selector op de paden van
`git diff --name-only 57463ae...delivery/run-302-33-opening-op-de-peildatum` noemt
`check.sh`, de integratiesuite en `verify-invoerbehoud`; dat laatste alleen omdat run 302
`scripts/invoerbehoud.mjs` zelf wijzigde, uitsluitend in de nu verwijderde `analysis` en
`deletion`. Zonder dat pad noemt de selector alleen `check.sh` en de integratiesuite, zonder
`verify-invoerbehoud` en zonder `verify-f2.6`. `verify-invoerbehoud.sh`, `check.sh` en de
integratiesuite zijn in deze stap niet gedraaid.

### Herstel R1-F2 en R1-F3

**R1-F2.** Geschonden regel: de selector start `verify-invoerbehoud` bij de componenten van
proef 1 en 2 (Gewenst gedrag 1). Die proeven lopen ook door `security-confirmation.tsx` (open
keuzeformulier), `security-dossier.tsx` (herlezen na ontgrendelen), `security-notes.tsx`
(notitieopslag), `security-documents.tsx` (de 401-poll) en `company-data.tsx` (start van de
herlezing). Wijziging: die vijf paden staan nu in de koppeling van `scripts/verify-select.sh`.
Bewijs: een kopie van de selector selecteert `verify-invoerbehoud` voor elk van de vijf paden
apart. Op de paden van run 302 zonder `scripts/invoerbehoud.mjs` noemt ze nog steeds alleen
`check.sh` en de integratiesuite. `verify-select.sh --check` meldt een volledige koppeling.

**R1-F3.** Geschonden regel: per rekenregel één normaal en één faalgeval (`testing.md`). Het
financieringstekort na databaseopslag (dividendvloer 7 per aandeel, tekort 872872012, zichtbaar
in het analysedetail) had na het snoeien geen integratiegeval meer. Wijziging: het geval
`tekort` van `test_dividendschaal_via_api_en_opslag` staat weer in de test, met dezelfde
controles op `run.uitvoer` en het analysedetail. Deze test is nu gelijk aan die op `80452aa`.
`test_replay_4635` blijft weg, want het controleerde hetzelfde tekort. De telling hierboven
wordt 9 testgevallen minder. `ruff format --check`, `ruff check` en `mypy` slagen; de test zelf
draaide in deze stap niet.

### Herstel R2-F1

Geschonden regel: het faalgeval van de rekenregel moet de regel zelf toetsen. Bij een
dividendvloer van 7 per aandeel moet het analysedetail na opslag de IRR-reden
'financieringstekort van 872872012' in het basisscenario tonen. Het geval `tekort` van
`test_dividendschaal_via_api_en_opslag` zocht 'financieringstekort' en '872872012' los in de
hele respons. Het bleef dus slagen via `liquiditeit`, ook als die reden wegviel. Wijziging: het
geval controleert nu dat `irr.redenen` van het basisscenario in het analysedetail
'financieringstekort van 872872012' bevat. Dat is dezelfde controle als in het geschrapte
`test_replay_4635`; de reden komt uit `analytics/returns.py`
(`f"{moment.soort} van {moment.tekort}."`). De controle op `run.uitvoer` blijft.
`ruff format --check`, `ruff check` en `mypy` slagen; de test zelf draaide in deze stap niet.

<!-- promptmanager-loop-run-trace run=303 -->
### Runspoor looprun #303

Dit runspoor vat het opgeslagen bewijs van looprun #303 in PromptManager samen. Het detailbewijs staat bij die run in PromptManager, met het runnummer als sleutel, voor zover bewaard en toegankelijk. Het spoor bevat geen controlelogs, prompts of streamuitvoer, bevat geen nieuw AI-oordeel en beoordeelt of wijzigt eerdere tekst in dit verslag niet.

#### Run

- Runnummer: 303
- Keten: `Bugfixlus`
- Branch: `delivery/run-303-servercontroles-tot-de-essentie` (bronbranch `main`)
- Gecontroleerde versie van de geaccepteerde release: inhoud `d941c699f39c`, spec `c3fadfa0a3c0`

#### Release

- Releasecommit: `633e786db63b`
- Mergecommit: `53c153d4ebf7`
- Gedeployde commit: `53c153d4ebf7`
- Back-upverwijzing: `[pad weggelaten] (hostpad van de Docker Engine)`
- Eerdere releases, afwijzingen en terugdraaiingen in deze run: geen

#### Controles

- Testdienst gedraaid: `sh scripts/check.sh`, `tests/test_eerste_analyse_integration.py`, `tests/test_marktgegevens_integration.py`
- Testdienst hergebruikt van item #5376 (basis `50d16dd799ef`): `sh scripts/verify-invoerbehoud.sh`
- Opdracht `sh scripts/check.sh 50d16dd799ef740bed4fbd4b760dea1a7bbcb873`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `d941c699f39c`, spec `c3fadfa0a3c0`
- Opdracht `docker compose run --build --rm test pytest -m integration -n auto -p no:cacheprovider tests/test_eerste_analyse_integration.py tests/test_marktgegevens_integration.py`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `d941c699f39c`, spec `c3fadfa0a3c0`
- Eerdere controlerondes: 2

#### Reviews

- Reviewronde 1: rol `Bugfix: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel FAIL, score 4, gecontroleerde versie inhoud `ad548fbb94dd`, spec `c3fadfa0a3c0`, bevindingen: 6
  - hoog: De volledige padenset van run 302 moet alleen check.sh en de integratiesuite selecteren, maar selecteert ook verify-invoerbehoud doordat verify-invoerbehoud.sh het gewijzigde scripts/invoerbehoud.mjs noemt, waardoor de browserbuild voor deze Evidence-wijziging op het controlepad blijft.
  - hoog: Wijzigingen aan de componenten die de twee behouden proeven uitvoeren moeten verify-invoerbehoud selecteren, maar de padregels missen security-confirmation.tsx voor het open keuzeformulier, security-dossier.tsx voor herlezen na ontgrendeling, security-notes.tsx voor notitieopslag, security-document…
  - hoog: Bij een geldige dividendvloer van 7 per aandeel moet het financieringstekort van 872.872.012 na databaseopslag via het analysedetail zichtbaar blijven, maar beide integratiegevallen die dat controleerden zijn geschrapt en de resterende unittest op regel 1494 van test\_eerste\_analyse.py controleert a…
  - middel: De integratiesuite moet per regel één normaal en één faalgeval houden en presentatiecontroles schrappen, maar voor behoud van dezelfde koerslevering blijven zowel een ongeldige koerswaarde als HTTP 500 staan en de PDF-proef controleert nog advieskoppen en paginateksten.
  - laag: De opdracht vraagt dat testing.md invoerbehoud als enige browserproef noemt, maar die regel ontbreekt, waardoor de grens voor het toevoegen van nieuwe browserproeven alleen in de scriptkop staat.
  - laag: De acceptatieomgeving van deze reparatie kan de norm van hooguit twee minuten voor de eerstvolgende lusrun met een Evidence-wijziging pas verifiëren zodra die lusrun is voltooid en de server haar doorlooptijd heeft vastgelegd.
  - Tegelijk met de controles (item #5366): controles green in 72 s, review in 144 s
- Reviewronde 2: rol `Bugfix: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel FAIL, score 6, gecontroleerde versie inhoud `ae5d9babba21`, spec `c3fadfa0a3c0`, bevindingen: 3
  - hoog: Bij een dividendvloer van 7 per aandeel moet het analysedetail na databaseopslag het financieringstekort van 872.872.012 tonen in de IRR-redenen van het basisscenario, maar de herstelde test zoekt de twee waarden overal in het antwoord en blijft slagen zodra de waarden in 'liquiditeit' staan, zelfs…
  - middel: De suite moet per regel één normaal en één faalgeval behouden en presentatiecontroles schrappen, maar de koersproef doet nog twee mislukte imports voordat zij dezelfde bewaarde koers controleert en de PDF-proef kan nog falen door een gewijzigde advieskop of paginaplaatsing.
  - laag: De testregels moeten invoerbehoud als enige browserproef benoemen, maar de regel staat alleen in de kop van 'scripts/verify-invoerbehoud.sh', waardoor de projectbrede testregels de afgesproken grens missen.
  - Tegelijk met de controles (item #5376): controles green in 68 s, review in 71 s
- Reviewronde 3: rol `Bugfix: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel PASS, score 8, gecontroleerde versie inhoud `d941c699f39c`, spec `c3fadfa0a3c0`, bevindingen: 2
  - middel: Het behoud van de laatst geldige koers vraagt één geslaagde en één mislukte import, maar de test doet zowel een import met een ongeldige slotkoers als een met HTTP 500 vóór dezelfde behoudscontrole, terwijl de PDF-proef nog kan falen door een gewijzigde advieskop of paginaplaatsing bij inhoudelijk …
  - laag: De projectbrede testregels moeten invoerbehoud als enige browserproef aanwijzen, maar die afspraak staat alleen in scripts/verify-invoerbehoud.sh:2-5, waardoor de testregels de afgesproken grens voor nieuwe browserproeven missen.
  - Tegelijk met de controles (item #5385): controles green in 69 s, review in 52 s

#### Acceptatieproeven

- Versie `633e786db63b`: AFKEUREN

#### Eigenaarsbesluiten

- 2026-12-03 22:33:42: release geaccepteerd

Onveilig detail, zoals een geheime waarde of een absoluut lokaal pad, is weggelaten.
