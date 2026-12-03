# Rapport zonder advies terwijl het advies nog wordt opgesteld

**Status:** open
**Vastgelegd:** 3 december 2026 (rapport-1 van Ahold, run `4ce334c5`; besluit Erwin, optie A)
**Herkomst:** code op `main`, alleen gelezen; geldt voor elk aandeel.
**Git-basis bij onderzoek:** `bd20ec8`

## Symptoom

Erwin maakte op 3 december 2026 een rapport van run `4ce334c5` terwijl de eerste adviesopdracht nog liep (status
`bezig`, gereed drie minuten later). Kwaliteit, kans, risico en de onderbouwing op p. 1, 4 en 5 toonden ‘de aanbeveling
is niet opgesteld’. Dezelfde tekst staat er ook als het advies nooit startte of mislukte.

## Oorzaak

- **Rapport maken** staat alleen uit tijdens het eigen downloadverzoek (`report.busy`,
  `frontend/src/components/security-analyses.tsx`, kop van de Analyse-kaart), niet zolang
  `run.aanbevelingsopdracht.status` `bezig` is.
- Het rapport leest alleen de aanbevelingen van de run (`application/rapport.py`, `_lees`), niet de laatste
  aanbevelingsopdracht. `_oordeelreden` (`application/rapport_schema.py`) kent daardoor alleen ‘niet opgesteld’ en
  ‘geen onderbouwing’.

## Gewenst gedrag

1. Zolang de laatste aanbevelingsopdracht van de analyse `bezig` is en er nog geen aanbeveling is, staat **Rapport
   maken** uit, met ernaast ‘Wacht op het advies (gestart {tijd})’. Bestaat er al een aanbeveling (**Opnieuw
   opstellen**), dan blijft de knop aan en gebruikt het rapport die, zoals nu.
2. `_lees` neemt de laatste aanbevelingsopdracht mee. Zonder aanbeveling noemt het rapport de echte stand: ‘het advies
   wordt opgesteld (gestart {tijd})’, ‘het advies is mislukt: {reden}’ of ‘de aanbeveling is niet opgesteld’. Met een
   aanbeveling zonder onderbouwing blijft ‘de aanbeveling bevat hiervoor geen onderbouwing’.
3. De API weigert een rapport niet om de adviesstand; een rapport dat toch tijdens `bezig` wordt gemaakt, noemt die stand.

Ontwerp: [design.md](design.md).

## Acceptatie

`sh scripts/verify-ahold-keten-live.sh --acceptatie` draait `eersteanalyse` met zijn afhankelijkheden; de map van
deze bugfix staat daarvoor bij die stap in de stappentabel.

- Eén eenheidstest: `_oordeelreden` geeft bij een opdracht `bezig` zonder aanbeveling ‘het advies wordt opgesteld’ en
  bij `mislukt` de reden.
- `sh scripts/check.sh` en `sh scripts/verify-invoerbehoud.sh` slagen; `scripts/invoerbehoud.mjs` toetst dat **Rapport
  maken** uit staat bij een opdracht `bezig` zonder aanbeveling.
- Erwin klikt **Eerste analyse opstellen**, ziet **Rapport maken** uit met de wachttekst, en na het advies een rapport
  met kwaliteit, kans en risico.

## Buiten deze opdracht

Automatisch een rapport maken na het advies, en de inhoud van advies en rapport.

## Reparatie

**Oorzaak.** De knop keek alleen naar het eigen downloadverzoek (`report.busy`), en `_lees` las de
aanbevelingsopdracht niet, zodat `_oordeelreden` geen ‘bezig’ of ‘mislukt’ kon onderscheiden van ‘niet opgesteld’.

**Wijziging.**
- `application/rapport.py`, `_lees`: leest in dezelfde leestransactie `dossier.opdrachten.laatste(run.id)` en geeft die
  als `opdracht` mee in `Rapportinvoer` (`rapport_schema.py`, nieuw optioneel veld).
- `rapport_schema.py`, `_oordeelreden`: met een aanbeveling blijft ‘de aanbeveling bevat hiervoor geen onderbouwing’;
  zonder aanbeveling ‘het advies wordt opgesteld (gestart {d mmm jjjj}, {uu:mm})’ (Europe/Amsterdam), ‘het advies is
  mislukt: {reden}’ of ‘de aanbeveling is niet opgesteld’. Alle plaatsen op p. 1, 4 en 5 gebruiken deze functie al.
  De API weigert niets nieuws.
- `security-analyses.tsx` (kop van de Analyse-kaart): **Rapport maken** staat uit zolang
  `aanbevelingsopdracht.status` `bezig` is en `aanbevelingen` leeg is, met `aria-describedby` naar de `StatusLine`
  ‘Wacht op het advies (gestart {formatDateTime})’ direct onder de knoppen. `StatusLine` kreeg een optioneel `id`;
  `globals.css` zet die regel op een eigen rij. De bestaande verversing van 2 s zet de knop weer aan.
- `verify-ahold-keten-live.sh`: `rapport-na-het-advies` staat bij de stap `eersteanalyse`.

**Bewijs.**
- `backend/tests/test_rapport.py::test_oordeelreden_noemt_de_stand_van_de_adviesopdracht` (bezig en mislukt); zonder
  de fix kent `Rapportinvoer` geen `opdracht` en geeft `_oordeelreden` ‘de aanbeveling is niet opgesteld’. Niet gedraaid.
- `scripts/invoerbehoud.mjs` (analyse nr. 11): met advies blijft **Rapport maken** aan; zonder advies en opdracht
  `bezig` staat de knop uit met de wachttekst, en gaat weer aan zodra het advies er is.
- Gedraaid door deze stap: `ruff format`/`ruff check` op de gewijzigde Python-bestanden, `mypy`, `lint-imports`,
  `tsc --noEmit`, `eslint` op de twee componenten: alle groen. Geen tests gedraaid.

### Herstel R1-F1 en R1-F2

**R1-F1, oorzaak.** De regel ‘zonder aanbeveling noemt het rapport de echte stand’ brak in de kwaliteitskaart op
p. 1: een lange foutreden past niet in het vak van 56 hoog, en zonder zinsgrens viel `fit_paragraph` terug op ‘…’,
zodat ook ‘het advies is mislukt’ verdween.

**R1-F1, wijziging.** `report/cover.py`: `Pen.text` geeft een optionele `fallback` door aan het bestaande
`fit_paragraph`. `_quality_tile` geeft als terugval de stand vóór de dubbele punt (‘het advies is mislukt.’). Past de
volledige reden, dan verandert er niets; een reden zonder dubbele punt houdt het oude gedrag.

**R1-F2 (niet blokkerend), wijziging.** `_lees` leest de aanbevelingsopdracht nu vóór de aanbevelingen. Legt het
advies tussen beide lezingen aanbeveling en status `gereed` vast, dan ziet de tweede lezing de aanbeveling al; de
combinatie ‘geen aanbeveling, status gereed’ door die volgorde kan niet meer ontstaan.

**Bewijs.** `backend/tests/test_rapport.py::test_kwaliteitskaart_houdt_de_stand_bij_een_lange_foutreden` rendert een
rapport met opdracht `mislukt` en de lange validatiefout uit R1-F1 en eist ‘het advies is mislukt’ op p. 1; zonder de
terugval staat daar alleen ‘…’. Niet gedraaid. Gedraaid door deze stap: `ruff format`, `ruff check` op de gewijzigde
bestanden, `mypy` en `lint-imports`: groen.

### Herstel R2-F1, R2-F2 en de rode laag 1

**R2-F1, oorzaak.** De terugval uit R1-F1 hield alleen de stand (‘het advies is mislukt.’) over; de regel vraagt stand
én reden. `fit_paragraph` kortte alleen op zinsgrenzen af, en een foutreden heeft die meestal niet.

**R2-F1, wijziging.** `report/canvas.py`: `fit_paragraph` krijgt `words=True`, dat op woordgrenzen afkort. `cover.py`:
`Pen.text` geeft `words` door (de `fallback` uit R1-F1 is weer weg) en de kwaliteitskaart gebruikt het voor de reden.
Past de reden niet in het vak, dan staat er ‘het advies is mislukt: onbekende velden … …’: stand en zoveel van de reden
als past. Een reden die past, en elke andere tekst, blijft ongewijzigd.

**R2-F2 en laag 1, wijziging.** De test hing af van `pdftotext`, dat in de runner ontbreekt. Hij heet nu
`test_kwaliteitskaart_houdt_stand_en_reden_bij_een_lange_foutreden` en leest de getekende tekst via een monkeypatch op
`cover.fit_paragraph`, zonder extern programma. Hij eist dat de kaarttekst begint met ‘het advies is mislukt: ’, een
deel van de reden bevat en op een woordgrens met ‘ …’ eindigt. Zonder `words` gaf de kaart alleen ‘…’, dus de test
faalt zonder de wijziging. Niet gedraaid. Gedraaid door deze stap: `ruff format`, `ruff check` op `src/aimm/report` en
de test, `mypy` en `lint-imports`: groen.

### Herstel R3-F1

**Oorzaak.** De kwaliteitskaart op p. 1 heeft een vast vak van vier regels; een foutreden van willekeurige lengte past
daar nooit gegarandeerd, ook niet met afkorten op woordgrenzen (R2-F1). De kans- en risicokaart op dezelfde pagina
groeien wel mee (`_judgments`, `maxh=2000`) en tonen dezelfde `_oordeelreden` al volledig.

**Wijziging.** `rapport_schema.py`: nieuwe `_kwaliteitsreden` voor `quality_reason`. Bij een mislukte opdracht staat
in de kwaliteitskaart ‘het advies is mislukt; de reden staat bij Kans en Risico.’; elke andere stand blijft
`_oordeelreden`. De woordafkorting uit R2-F1 (`report/canvas.py`, `report/cover.py`) is teruggedraaid; die bestanden
zijn weer gelijk aan `main`.

**Bewijs.** `backend/tests/test_rapport.py::test_pagina1_toont_stand_en_volledige_foutreden` (vervangt de test uit
R2-F1) rendert het rapport met de lange validatiefout en eist de verwijzende stand in de kwaliteitskaart en
‘het advies is mislukt: {volledige reden}.’ in de kans- en risicokaart. Zonder `_kwaliteitsreden` tekent de
kwaliteitskaart alleen ‘…’ en faalt de eerste bewering. Niet gedraaid. Gedraaid door deze stap: `ruff format`,
`ruff check`, `mypy` en `lint-imports`: groen.

### Herstel R4-F1

**Oorzaak.** `_kwaliteitsreden` (R3-F1) verving elke foutreden in de kwaliteitskaart door een verwijzing, ook een
korte die past, zoals ‘schema ongeldig’. Daarmee brak de regel ‘het advies is mislukt: {reden}’ zonder noodzaak.

**Wijziging.** `_kwaliteitsreden` is weg; `quality_reason` is weer `_oordeelreden`. `report/cover.py`,
`_quality_tile`: de kaart meet de reden met het bestaande `Pen.text(..., measure=True)` en tekent haar volledig als
ze in het vaste vak van 56 past. Alleen als ze niet past, staat er de stand met ‘; de reden staat bij Kans en
Risico.’; die kaarten op dezelfde pagina groeien mee en tonen de reden volledig. Het vak zelf kan niet groeien: de
koersladder begint direct eronder (y = 292).

**Bewijs.** `test_pagina1_toont_stand_en_volledige_foutreden`, nu met twee gevallen: ‘schema ongeldig’ moet letterlijk
in het redenvak van de kwaliteitskaart staan, en de lange validatiefout geeft daar stand plus verwijzing; in beide
gevallen staat ‘het advies is mislukt: {reden}.’ volledig in Kans en Risico. Met de stand van R3-F1 faalt het korte
geval. Niet gedraaid. Gedraaid door deze stap: `ruff format`, `ruff check`, `mypy` en `lint-imports`: groen.

### Herstel R5-F2

**Oorzaak.** De test zocht ‘het advies is mislukt: {reden}.’ in alle uitkomsten van `fit_paragraph`, ook in de
ongetekende meting van de kwaliteitskaart (`measure=True`). Daardoor slaagde hij ook als Kans en Risico de reden
weglieten.

**Wijziging.** Alleen `backend/tests/test_rapport.py::test_pagina1_toont_stand_en_volledige_foutreden`: de test legt per
getekende `Pen.text`-aanroep (geen meting) de plaats en de tekst ná het inpassen vast. Hij eist de verwachte tekst in
het redenvak van Kwaliteit (488, 176) en de volledige ‘het advies is mislukt: {reden}.’ in de toelichting van Kans
(56, 1078) en Risico (333,5, 1078), voor de korte en de lange reden. Laat een van die kaarten de reden weg of kort
ze in, dan faalt de test. Productcode ongewijzigd. Niet gedraaid. Gedraaid door deze stap: `ruff format`,
`ruff check` en `mypy`: groen.

<!-- promptmanager-loop-run-trace run=300 -->
### Runspoor looprun #300

Dit runspoor vat het opgeslagen bewijs van looprun #300 in PromptManager samen. Het detailbewijs staat bij die run in PromptManager, met het runnummer als sleutel, voor zover bewaard en toegankelijk. Het spoor bevat geen controlelogs, prompts of streamuitvoer, bevat geen nieuw AI-oordeel en beoordeelt of wijzigt eerdere tekst in dit verslag niet.

#### Run

- Runnummer: 300
- Keten: `Bugfixlus`
- Branch: `delivery/run-300-rapport-na-het-advies` (bronbranch `main`)
- Gecontroleerde versie van de geaccepteerde release: inhoud `689a1b34131b`, spec `c367f952051a`

#### Release

- Releasecommit: `82ce9386c145`
- Mergecommit: `36c2e94e3f89`
- Gedeployde commit: `36c2e94e3f89`
- Back-upverwijzing: `[pad weggelaten] (hostpad van de Docker Engine)`
- Eerdere releases, afwijzingen en terugdraaiingen in deze run: geen

#### Controles

- Testdienst gedraaid: `sh scripts/check.sh`
- Testdienst hergebruikt van item #5313 (basis `a8b1d618e859`): `sh scripts/verify-invoerbehoud.sh`
- Opdracht `sh scripts/check.sh a8b1d618e8594aa1cf125f705d68602854f41581`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `689a1b34131b`, spec `c367f952051a`
- Eerdere controlerondes: 5

#### Reviews

- Reviewronde 1: rol `Bugfix: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel FAIL, score 7, gecontroleerde versie inhoud `06bff590b81a`, spec `c367f952051a`, bevindingen: 2
  - hoog: Bij een mislukt eerste advies kan de kwaliteitskaart op p. 1 alleen ‘…’ tonen waar de opdrachtstatus en foutreden moeten staan, doordat de validatiefout voor de onbekende velden 'belangrijkste\_risicos\_en\_mogelijke\_tegenargumenten' en 'onderbouwing\_van\_de\_waardering' met het nieuwe statusvoorvoegsel…
  - middel: Een PDF-aanvraag tijdens het eerste advies kan nog steeds ‘de aanbeveling is niet opgesteld’ melden waar de starttijd of het voltooide advies hoort te staan, doordat de twee afzonderlijke PostgreSQL-lezingen een lege aanbevelingenlijst en status 'gereed' combineren als 'analysis\_decisions.py:111–11…
  - Tegelijk met de controles (item #5284): controles green in 128 s, review in 187 s
- Reviewronde 2: rol `Bugfix: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel FAIL, score 6, gecontroleerde versie inhoud `43abcef58037`, spec `c367f952051a`, bevindingen: 2
  - hoog: Bij de lange validatiefout uit R1-F1 moet de kwaliteitskaart op p. 1 de status én de foutreden tonen, maar de tekst van 69 eenheden valt in het vak van 56 terug op alleen ‘het advies is mislukt’, terwijl de nieuwe test op 'backend/tests/test\_rapport.py:679' alleen die status ergens op de pagina zoe…
  - hoog: De vereiste laag-1-controle moet ook in de PromptManager-runner slagen, maar de nieuwe PDF-test faalt daar zodra hij de aanwezigheid van 'pdftotext' controleert, omdat het programma op het geverifieerde 'PATH' ontbreekt en 'scripts/check.sh' het niet installeert.
  - Tegelijk met de controles (item #5291): controles red in 38 s, review in 90 s
- Reviewronde 3: rol `Bugfix: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel FAIL, score 8, gecontroleerde versie inhoud `0a6071b4f023`, spec `c367f952051a`, bevindingen: 1
  - hoog: Bij de validatiefout uit R2-F1 laat de kwaliteitskaart op p. 1 het tweede onbekende veld 'onderbouwing\_van\_de\_waardering' weg uit de vereiste foutreden, omdat de tekst tot en met dat veld zelfs zonder spaties circa 656 eenheden breed is en het vak slechts vier regels van 156 eenheden biedt, terwijl…
  - Tegelijk met de controles (item #5298): controles green in 46 s, review in 113 s
- Reviewronde 4: rol `Bugfix: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel FAIL, score 8, gecontroleerde versie inhoud `fed2d242faac`, spec `c367f952051a`, bevindingen: 1
  - hoog: Bij een mislukt eerste advies zonder aanbeveling moet de kaart Kwaliteit op p. 1 ‘het advies is mislukt: {reden}’ tonen, maar '\_kwaliteitsreden' vervangt zowel de lange validatiefout uit R3-F1 als de korte reden ‘schema ongeldig’ door een verwijzing naar Kans en Risico voordat 'cover.py:415' de kaa…
  - Tegelijk met de controles (item #5305): controles green in 48 s, review in 48 s
- Reviewronde 5: rol `Bugfix: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel FAIL, score 8, gecontroleerde versie inhoud `5e2b92b3d11a`, spec `c367f952051a`, bevindingen: 2
  - hoog: Bij een mislukt eerste advies zonder aanbeveling moet Kwaliteit op pagina 1 ‘het advies is mislukt: {reden}’ tonen, maar de validatiefout uit R4-F1 meet 69 eenheden bij een limiet van 56, waardoor de kaart vóór het tekenen beide onbekende veldnamen vervangt door een verwijzing naar Kans en Risico.
  - hoog: De regressietest moet aantonen dat de volledige lange foutreden daadwerkelijk in Kans en Risico op pagina 1 staat, maar de afgezwakte aanwezigheidscontrole slaagt al door de ongetekende meting van Kwaliteit op 'backend/src/aimm/report/cover.py:416', zelfs als beide kaarten de reden weglaten.
  - Tegelijk met de controles (item #5313): controles green in 49 s, review in 44 s
- Reviewronde 6: rol `Bugfix: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel PASS, score 10, gecontroleerde versie inhoud `689a1b34131b`, spec `c367f952051a`, bevindingen: geen bevindingen
  - Tegelijk met de controles (item #5321): controles green in 35 s, review in 32 s

#### Acceptatieproeven

- Versie `82ce9386c145`: ONVOLLEDIG

#### Eigenaarsbesluiten

- 2026-12-03 20:50:15: release geaccepteerd

Onveilig detail, zoals een geheime waarde of een absoluut lokaal pad, is weggelaten.
