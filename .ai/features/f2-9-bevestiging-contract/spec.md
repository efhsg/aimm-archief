# F2.9 bevestiging: contract — Evidence leest zijn eigen bronwaarden

**Status:** opgesteld op 10 november 2026; de drie keuzes hieronder zijn op 10 november door
Erwin geaccepteerd. De kern is gebouwd in run 116 (`382729f`, herstelronde R4-F1; zie het
[verslag](../.archive/f2-9-dossier-bevestiging/implementation/report.md#herstelronde-r4-f1)).
Open zijn alleen Meetbare acceptatie 5 en 7: de integratietests voor twee noteringen met elk één
bron en voor een waarneming bij een ambigue EODHD-bron. Herstelt de twee
bevindingen met prioriteit Hoog uit de architectuurbeoordeling van 10 november 2026. Geen
nieuw gedrag: CLI, opslag en uitkomsten blijven gelijk.
**Plan:** [plan van aanpak §5, F2.9](../../../project/aimm_plan_van_aanpak.md#5-fase-2--aandelendossier-en-eerste-data-import).
**Aanleiding:** de keten bevestiging, waarneming, keuze en snapshot
([bevestiging](../.archive/f2-9-bevestiging/spec.md), [waarneming](../.archive/f2-9-waarneming/spec.md),
[keuze en snapshot](../.archive/f2-9-keuze-snapshot/spec.md)) werkt, maar de grens tussen
Application en Evidence klopt daar niet met de centrale moduleregel (definitie §27):

1. **Evidence laat zijn eigen feiten door de aanroeper aanleveren.** `Evidence.record_observation`,
   `record_choice` en `make_snapshot` krijgen `provider_values`, met standaard `()`
   (`evidence/api.py:1260`, `1354`, `1431`). Application leest die waarden eerst uit Evidence
   en geeft ze terug (`application/use_cases.py:739-758`, `813-818`, `853-856`, `888-893`).
   De juistheid van een keuze en een snapshot hangt zo af van de aanroeper; een vergeten
   argument geeft stil een snapshot zonder ESEF- en EODHD-waarden.
2. **De bevestigingsketen staat in twee modules.** `current_choices`, `confirm` en
   `with_choices` worden samengesteld in `application/use_cases.py:785-789` en opnieuw in
   `evidence/api.py:1374-1376`. Application importeert daarvoor de rekenkern
   (`application/use_cases.py:35`, `application/cli.py:31`). De getoonde bevestiging en de
   bevestiging waartegen een keuze wordt getoetst, kunnen zo uiteenlopen.

De regelnummers gelden voor `main` op commit `c18c6a7`. Na de release van run 116 verschuiven
ze; zoek dan op de genoemde namen. Run 116 voegt aan dezelfde keten `overview` toe (ook uit
de rekenkern aangeroepen in `use_cases.confirmation`) en de binding van een keuze aan de
getoonde bronwaarde in `Evidence.record_choice`.
**Bronnen:** [definitie §27](../../../project/aimm_definition.md#27-modulaire-architectuur);
[techstack §5](../../../project/aimm_techstack.md#5-publieke-contracten-en-afhankelijkheden);
[codestandaard](../../../.claude/rules/coding-standards.md); [ARCHITECTURE.md](../../../ARCHITECTURE.md);
[testing](../../../.claude/rules/testing.md).
**Cyclus:** [lus van PromptManager](../../../.claude/rules/workflow.md#lus-van-promptmanager);
de voortgang staat alleen in de todo.

## Keuzes ter beoordeling

1. **Deze spec komt na [bevestiging in het dossier](../.archive/f2-9-dossier-bevestiging/spec.md)**
   (besluit Erwin, 10 november, herzien). Run 116 was gebouwd, gereviewd en geaccepteerd toen
   deze spec ontstond; eerst het contractherstel zou dat werk opnieuw laten bouwen en
   accepteren. Deze spec neemt daarom de regels van run 116 mee: het overzicht met
   ontbrekend en historie komt in `Evidence.confirmation`, en de binding van een keuze toetst
   tegen de bronwaarden die Evidence zelf leest. De namen en parameters van de use-cases
   blijven gelijk, dus de tekst van beide dossierspecs blijft kloppen.
2. **De importgrens komt erbij.** Eén import-linter-contract verbiedt Application een directe
   import van de rekenkern van Evidence. Dat maakt het herstel van punt 2 controleerbaar in
   `check.sh`. Het contract dat de domeinmodules onderling onafhankelijk houdt, valt buiten
   deze opdracht.
3. **Acceptatie via de bestaande live-proef, ongewijzigd** (herzien door Erwin, 11 november).
   `verify-f2.9-live.sh` doorloopt sinds ESEF leidend (`616686f`) de hele keten met echte
   bronnen: een documentcorrectie op ESEF, een geweigerde en een gebonden keuze, een herimport
   en het intrekken van keuze en waarneming, met snapshots ertussen. Stap 2 van Acceptatietest
   eigenaar volgt de regels van die proef. Slaagt het ongewijzigde script, dan werkt de keten
   met echte bronnen. Het vergelijkt snapshots alleen binnen één codeversie; dat een bestaand
   snapshot na de release gelijk blijft, bewijzen Meetbare acceptatie 5 en 6. Dit kost dezelfde
   ene betaalde EODHD-request als eerder.

## Resultaat

Evidence leest zelf de actuele ESEF- en EODHD-waarden waarmee het bevestigt, toetst en een
snapshot maakt. Application zegt alleen bij welke notering elke bron hoort. De bevestiging
naast de keuzes wordt op één plek afgeleid, in Evidence.

### 1. Contract van Evidence

- **Noteringen per bronsoort.** `evidence/contracts.py` krijgt één invoertype, `SourceListings`:
  per bronsoort (`esef`, `eodhd`) het ID van de notering, of `None` als het effect voor die
  bron geen geldige identifier heeft. Evidence kent die noteringen alleen als ID.
- **Geen `provider_values` meer.** `Evidence.record_choice` en `Evidence.make_snapshot` krijgen
  `SourceListings` als verplichte parameter, zonder standaardwaarde. `Evidence.record_observation`
  krijgt `SourceListings | None`, ook zonder standaardwaarde: `None` mag alleen bij een
  waarneming zonder `corrects`. Een correctie zonder noteringen is een programmeerfout en geen
  domeinweigering.
- **Evidence leest zelf**, binnen de transactie van de aanroeper en met dezelfde regels als
  `use_cases._provider_values` nu:
  - ESEF: de financiële waarnemingen van de actuele selectie van de notering
    (`Evidence.reports`), met het filing-ID als oorsprong;
  - EODHD: de financiële waarnemingen van de actuele dataset `fundamentals` van de notering op
    `now` (`Evidence.dataset`), met het leverings-ID van de laatste geslaagde import als
    oorsprong;
  - een bronsoort zonder notering levert geen waarden.
- **Bevestiging lezen.** Een nieuwe operatie `Evidence.confirmation(company_id, listings, now)`
  geeft in één resultaat (`ConfirmationState` in `contracts.py`): de actuele kalender, de
  bevestiging naast de actuele keuzes (`ConfirmationResult`), per combinatie de actuele
  keuze, ook een vervallen keuze, en het overzicht voor het dossier (`ConfirmationOverview`
  uit run 116). Niets wordt gekozen of opgeslagen.
- **`CombinationKey`** staat in `evidence/contracts.py`; `completeness.py` gebruikt het vanaf
  daar.

### 2. Eén afleiding in Evidence

- Kalender, bronwaarden, handmatige waarnemingen en keuzes worden op één plek in `Evidence`
  gelezen. `confirmation` en `record_choice` gebruiken dezelfde afleiding van de bevestiging
  naast de keuzes. De binding van een keuze aan oorsprong, bronpad en getoonde waarde toetst
  tegen die gelezen bronwaarden.
- `make_snapshot` en de betwiste waarde van een correctie gebruiken dezelfde gelezen invoer.
  Hun eigen regels blijven zoals nu: het snapshot neemt de bevestiging zonder `with_choices`,
  de betwiste waarde komt uit de bevestiging van alleen ESEF en EODHD.
- De rekenkern (`completeness.py`) blijft puur en verandert inhoudelijk niet.

### 3. Application

- De use-cases `confirmation`, `record_observation`, `withdraw_observation`, `record_choice`,
  `withdraw_choice`, `make_snapshot`, `snapshots` en `snapshot` houden hun naam, parameters en
  resultaat. `ConfirmationView` houdt zijn velden; `missing` volgt uit de noteringen.
- Application bepaalt per bronsoort de notering via Securities, zoals bij de import, en geeft
  die als `SourceListings` door. Het bouwt geen `SourceValue` en roept `confirm`,
  `current_choices`, `with_choices` en `overview` niet aan. `_provider_values` verdwijnt.
- Een waarneming zonder `corrects` bepaalt geen noteringen, zoals nu: een effect met twee
  geldige identifiers van één bron kan dan nog steeds een waarneming vastleggen.
- Meer dan één geldige identifier van een bron geeft waar noteringen nodig zijn nog steeds
  `MissingProviderIdentifierError`, zonder request.
- `application/cli.py` en `application/use_cases.py` importeren `CombinationKey` uit
  `evidence/contracts.py`. De CLI-uitvoer verandert niet.

### 4. Importgrens

`backend/pyproject.toml` krijgt een contract "Application gebruikt alleen de voordeur van
Evidence": `aimm.application` importeert `aimm.evidence.completeness`, `aimm.evidence.catalog`,
`aimm.evidence.normalization` en `aimm.evidence.html_text` niet direct. Het contract telt
alleen directe imports, want `evidence/api.py` gebruikt die bestanden zelf.

### 5. Documentatie

- ARCHITECTURE.md → Evidence beschrijft dat Application per bronsoort de notering geeft en
  Evidence zelf leest, en noemt `Evidence.confirmation`.
- De moduledocstrings van `evidence/api.py` en `application/use_cases.py` volgen de nieuwe
  verdeling.

## Meetbare acceptatie

1. `sh scripts/check.sh` eindigt met exit 0 (`LAAG 1 GESLAAGD`), inclusief `lint-imports` en
   de OpenAPI-driftcontrole; `docker compose run --build --rm test` eindigt met exit 0; de
   controles uit `sh scripts/verify-select.sh` eindigen met exit 0.
2. **Grens**, elk met lege uitvoer:
   - `grep -rn "provider_values" backend/src/aimm/application`;
   - `grep -rnE "aimm\.evidence\.(completeness|catalog|normalization|html_text)" backend/src/aimm/application`;
   - `grep -rn "SourceValue(" backend/src/aimm/application`.
3. **Importcontract.** De uitvoer van `lint-imports` noemt het nieuwe contract als gehouden.
   Eenmalige proef, niet committen: een directe import van `aimm.evidence.completeness` in
   `application/use_cases.py` laat `uv run --locked lint-imports` falen op dit contract. Het
   verslag bevat de beslissende regel van die uitvoer.
4. **Gedrag ongewijzigd.** De bestaande tests van kalender, bevestiging, waarneming, keuze en
   snapshot (`test_kalender_integration.py`, `test_waarneming_integration.py`,
   `test_keuze_snapshot_integration.py`, `test_bevestiging.py`, `test_snapshot.py`) blijven
   groen. `git diff main...HEAD -- backend/tests` wijzigt in bestaande tests alleen imports en
   aanroepen, geen verwachting.
5. **Juiste notering per bron** (integratie, fixtures zonder netwerk): bij een effect met twee
   noteringen, de ESEF-identifier op de ene en de EODHD-identifier op de andere, toont de
   bevestiging de waarden van beide bronnen, en een snapshot neemt een daardoor bevestigde
   waarde op met beide bronwaarden. De test controleert per bronwaarde in het opgeslagen
   snapshot bron, oorsprong en bronpad: ESEF met het filing-ID, EODHD met het leverings-ID van
   de import. Dekt een bestaande test dit al, dan noemt het verslag die test en komt er geen
   nieuwe.
6. **Snapshot gelijk na de release.** De vingerafdruk volgt uit peildatum, catalogusversie en
   opgenomen waarden. Van deze wijziging hangen alleen de bronwaarden in die waarden af, en die
   toetst acceptatie 5. Daarom: in `git diff main...HEAD --
   backend/src/aimm/evidence/completeness.py` verandert alleen de herkomst van
   `CombinationKey`, en de diff van `evidence/adapters/postgres.py` raakt `_value_json` en
   `_fingerprint` niet.
7. **Waarneming bij een ambigue bron** (integratie, fixtures zonder netwerk): een effect met
   twee geldige EODHD-identifiers, een boekjaarkalender en een actief eigen document.
   - `aimm waarneming vastleggen` zonder `--corrigeert` eindigt met exit 0, en de waarneming wordt
     teruggelezen.
   - Dezelfde invoer met `--corrigeert eodhd` eindigt met exit 1 en de reden
     `heeft 2 geldige eodhd-identifiers; verwacht precies één`; er komt geen waarneming bij.
   - Beide gevallen doen nul requests.
8. **Leespad:** de bestaande controles met geblokkeerd netwerk voor `aimm bevestiging`,
   `aimm snapshot maken` en `aimm snapshot toon` blijven groen: nul requests.
9. **Geen transportwijziging:** `git diff main...HEAD -- frontend backend/migrations` is leeg.

## Beoordeelbare acceptatie

- Evidence leest de bronwaarden in dezelfde transactie waarin het toetst en schrijft; geen
  operatie van Evidence vertrouwt op feiten die de aanroeper aanlevert.
- Evidence importeert niets uit Securities of Application en kent noteringen, effecten en
  ondernemingen alleen als ID. Welke notering bij een bron hoort, blijft een besluit van
  Application met Securities.
- Er komt geen nieuwe abstractie: geen poort, register of strategie voor bronsoorten.
  `SourceListings` en `ConfirmationState` zijn de enige nieuwe contracttypen.
- De use-cases bevatten na de wijziging geen afleiding van status, keuze of herkomst.
- Tests toetsen onderscheidend gedrag; geen test schrijft de implementatie na of toetst
  alleen de vorm van het contract.

## Beschermde invarianten

- Schema `evidence` krijgt geen migratie; opgeslagen waarnemingen, keuzes en snapshots
  veranderen niet.
- Oorsprong, bronpad en volgorde van de waarden in een snapshot blijven gelijk. Voor
  ongewijzigde gegevens geeft `snapshot maken` na de release dus het bestaande snapshot terug.
- De CLI houdt zijn commando's, uitvoerregels en exitstatussen. Er komt geen HTTP-route bij
  en OpenAPI verandert niet.
- Bevestigen, kiezen en een snapshot maken veroorzaken nul leverancier- en registerrequests.
- Onbekend blijft onbekend: geen nul, standaardvaluta of afgeleide periode.
- De beschermde paden uit `.ai/loop.json` blijven ongewijzigd.

## Acceptatietest eigenaar

1. Controleer in de werkboom van de deliverybranch dat de proef zelf niet is gewijzigd:

   ```bash
   git diff --stat main...HEAD -- scripts/verify-f2.9-live.sh
   ```

   Verwacht: geen uitvoer.

2. Draai in dezelfde werkboom, met `EODHD_API_KEY` in de omgeving:

   ```bash
   sh scripts/verify-f2.9-live.sh
   ```

   Verwacht: exit 0 en als slotregel `VERIFICATIE GESLAAGD: ESEF leidend met filing 23719, `.
   Het log bevat onder meer regels met deze tekst; `<sha>` en `<id>` verschillen per run:
   - de bronversie aan begin en einde: tweemaal `Bronversie <sha>, werkboom schoon`, met
     dezelfde `<sha>`;
   - de documentcorrectie op ESEF:
     `document 2895000001 EUR — waarneming <id>, financial-statements-and-sustainability-notes.pdf p. 3; corrigeert esef 2895000000.0 — filing 23719`;
   - de gebonden keuze: na `HTTP 201` de regel
     `KEUZE resultaat_voor_belasting 2025: 2895000001 EUR; document; Proef: documentcorrectie`;
   - na de herimport hetzelfde snapshot-ID: `HERIMPORT: zelfde snapshot-ID`;
   - na het intrekken van keuze en waarneming
     `HERSTEL resultaat_voor_belasting 2025: 2895000000 EUR; ESEF automatisch` en
     `HISTORIE: eerder snapshot ongewijzigd`. Het snapshot-ID na het intrekken verschilt van
     dat van het keuzesnapshot. Het mag het eerste snapshot zijn (`(bestaand)`): voor
     ongewijzigde gegevens geeft `snapshot maken` het bestaande snapshot terug;
   - de geweigerde keuze bij leidend: `WEIGERING leidend: geen keuze nodig; niets opgeslagen`.

   Deze stap doet dezelfde ene betaalde EODHD-request als de bestaande proef; andere betaalde
   aanroepen niet.

Akkoord als stap 1 geen uitvoer geeft en stap 2 exit 0. Ontbreekt de sleutel in de omgeving
van de acceptatieproef, dan blijft stap 2 open en draait Erwin dit ene commando zelf in de
werkboom van de branch.

## Buiten deze opdracht

- De HTTP-routes en schermen van F2.9: [bevestiging in het dossier](../.archive/f2-9-dossier-bevestiging/spec.md)
  en [snapshots in het dossier](../f2-9-dossier-snapshot/spec.md).
- De overige bevindingen van de architectuurbeoordeling:
  - een contract dat Securities, Backups en Evidence onderling onafhankelijk houdt;
  - het beschikbaarheidsmoment per feit en per snapshotwaarde (definitie §23);
  - de geldigheid van een leveranciersidentifier op een datum als functie van Securities;
  - de naam van de rapportagebron (`_REPORT_DATASET` als leverancier in
    `application/use_cases.py`);
  - de omvang van `evidence/api.py` en `_EvidenceStore`.
- Een tweede rapportagebron (SEC) of een andere leverancier dan EODHD.
