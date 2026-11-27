# Bouwverslag — Nieuwe analyse en rapport vanuit Analyse

Analyse maakt nu zelf een nieuwe analyse: de aannames van een gekozen analyse op een toegelaten
snapshot, via de bestaande variantroute. Het rapport valt zonder onderbouwd advies terug op de
modelzone. Het tabblad Analyse volgt de opbouw van [design.md](../design.md).

Gebouwd vanuit `32cdd7756c1420b731bfc6a7431be28d1ef8031d`. De bevroren [spec](../spec.md) had
SHA-256 `d7b7fd767cf342929ded260849142dd380f385763a7d7fd395ed1c681d8af816`.

## Resultaten en bewijs

| Resultaat | Uitvoering en waargenomen bewijs |
|---|---|
| 1 · Nieuwe analyse | `POST /api/v1/securities/{id}/analyses` met `ouder_id` en `snapshot_id` (`application/nieuwe_analyse.py`). Eén transactie leest aandeel, ouder en snapshot. Ouder of snapshot van een ander aandeel geeft 404. De slotkoers op de peildatum moet uit een EODHD-levering komen waarvan Evidence de notering kent (`Evidence.snapshot_close_listings`, nieuw `delivery_listing` in de adapter), en die notering moet bij het aandeel horen (Securities). `GET …/analyses/snapshots` geeft alleen zulke snapshots; `GET …/snapshots` is ongewijzigd. `Runs.nieuwe_analyse` leidt de aannames af met de pure functie `analytics/snapshotvariant.py` en roept `Runs.maak` aan: dezelfde variantcontroles, rekenversie, invoerhash en opslag als `aimm analyse variant`. P0 en `opening.aandelen` verwijzen naar slotkoers en aandelenstand op de peildatum, met reden `Nieuwe analyse op snapshot <peildatum>`. Andere verwijzingen blijven staan; krijgen ze een andere waarde of bron, dan krijgen ze die reden. Weggelaten normen vult de bestaande `los_op` uit het actuele beslisprofiel (`bron: beslisprofiel`). De beurswaarde is f × P0 × openingsaandelen met de macht van tien f die bij de ouder binnen A.13 (`projection.controle`) aansluit op `uitkeringen.beurswaarde`. Die moet een positief getal zijn met bron, op de handelsdatum en in de valuta van ouder-P0. Bewaard worden bedrag, factor, beide herkomsten, handelsdatum en valuta van de nieuwe P0. Zonder grondslag of f: `status: niet van toepassing` met `oorzaak`. Weigeringen (422, begrip en reden, niets opgeslagen): ongeldige verwijzing (`los_op`), geen positieve P0 of aandelenstand, aandelenstand buiten factor 2 (grenzen inbegrepen), valuta afwijkend of onbekend, notering onherleidbaar of van een ander aandeel. |
| 2 · Rapport | `rapport._lees` geeft zonder aanbeveling, of als de nieuwste geen onderbouwing heeft, geen aanbeveling door. `schema8` neemt dan het zonelabel als advies, met herkomst M (`advice_provenance`, getekend als ‘ADVIES · M’ en ‘Advies X (M)’) en ‘advies volgens modelzone, geen aanbeveling’. Kans, risico en de andere oordelen tonen `[ontbreekt: …]`. Zonder zonelabel staat er ‘GEEN ADVIES’ met ‘geen advies: <status>: <eerste reden>’; `report/validate.py` kent dat label. ONVOLDOENDE BASIS (O) met onderbouwing blijft ongewijzigd. |
| 3 · Analyse | `security-analyses.tsx` toont drie kaarten: de gekozen analyse, Aanbeveling en beslissing, en Alle analyses. Zonder analyse staat ‘Nog geen analyse’. **Nieuwe analyse** is primair bij een toegelaten snapshot dat later is vastgelegd dan dat van de nieuwste analyse (`later_dan_nieuwste_analyse` uit de API) of bij een run onder v5. Anders is **Rapport maken** primair; die knop staat er alleen vanaf v5. Het paneel kiest snapshot en ‘Aannames van’. Een weigering staat als `alert` in het paneel. Na **Analyse maken** opent de variant met ‘Analyse nr. N gemaakt · tijdstip’. Uitkomst, prijsladder, kerncijfers en ‘Beslissend’ tonen opgeslagen waarden. Het scherm kiest alleen schaal en positie van de ladder. De samenvatting kreeg `snapshot_id`, `snapshot_vastgelegd`, `rekenversie` en `modelzone` voor de groepering en de keuzes. |

## Controles

- `sh scripts/check.sh`: exit 0, ‘LAAG 1 GESLAAGD’ (616 tests zonder database; log `artifacts/check.log`).
- `docker compose run --build --rm test pytest -m integration -n 0 tests/test_nieuwe_analyse_integration.py tests/test_rapport_integration.py tests/test_runopslag_integration.py tests/test_security_delete_integration.py tests/test_snapshot_http_integration.py`: 47 geslaagd, exit 0 (`artifacts/it-3.log`).
- Unit: `tests/test_nieuwe_analyse.py` (verwijzingen en redenen, f en ‘niet van toepassing’, zes weigeringen, precies factor 2) en `test_zonder_onderbouwd_advies_volgt_het_rapport_de_modelzone` in `tests/test_rapport.py`.
- Integratie `test_nieuwe_analyse_via_http`: toegelaten snapshotlijst, 401/403/415, 404 voor ouder en snapshot van een ander aandeel, vijf weigeringen zonder extra run (koers van een ander effect van dezelfde onderneming, onherleidbare notering, stuks tegen miljoenen, USD, onbekende valuta), precies factor 2 geeft 201 en herhaling 200 met dezelfde run-ID, `herhaal` nul verschillen, opgeslagen herkomst en redenen, actuele profielnorm met bron, beurswaarde binnen A.13 met metadata, ‘niet van toepassing’ met oorzaak, ouderrij en `GET …/snapshots` ongewijzigd. Na elke POST zijn aanbeveling en gekoppelde beslissing in het analysedetail gelijk. `getaddrinfo` is geblokkeerd tijdens elke POST.
- `test_rapport_toegang_weigeringen_en_pdf` toetst nu de PDF-terugval bij geen advies, bij `{}` en bij weggelaten onderbouwing naast een ouder onderbouwd advies. Per download zijn runrij, aanbevelingen en beslissingen gelijk en is het netwerk geblokkeerd.
- Browserproef in een wegwerpproject met echte API en gesimuleerde EODHD-import (`artifacts/proef-ui.sh`, niet gecommit; log `artifacts/proef-ui-nieuwe-analyse-20261127T011514Z.log`). Gekozen run v4: alleen **Nieuwe analyse** (primair) en de snapshotmelding. De weigering staat in het paneel. **Analyse maken** opent nr. 2 met statusregel; daarna is **Rapport maken** primair. De download `rapport-analyse-2.pdf` toont ‘Rapport van nr. 2 gemaakt’. `scrollWidth` is 1280 op 1280 px en 375 op 375 px, licht en donker.

## Acceptatiescript

`scripts/verify-ahold-keten-live.sh` heeft na ‘API en toon exact vergelijken’ (na het sluiten van
de leverancierstoegang) een stap ‘Nieuwe analyse via HTTP op een later snapshot’. De stap maakt een
proefouder: de Ahold-aannames met een omzetverwijzing en beurswaarde P0 × aandelen, met
rekenversie teruggezet naar 4. Het snapshot van vandaag krijgt een proefkopie met aandelenstand
× 1,05 en netto-omzet 2025 × 1,01. De stap POST twee keer en toetst via HTTP: ouder- en
snapshot-ID, herkomst en reden van P0 en aandelen, de opnieuw opgeloste omzet, behouden
handmatige waarden, P0, aandelen en beurswaarde binnen A.13 met factor en metadata, en de
PDF-download. Daarna geeft `aimm analyse herhaal` 0 verschillen. In `--keep`/`--acceptatie` meldt
het script de run-URL. Het script is live niet gedraaid (EODHD-abonnement en Claude-documentlezing);
`sh -n` gaf exit 0.

## Open punten

- `verify-f2.6` en `verify-invoerbehoud` uit `verify-select.sh` eisen een gecommitte werkboom; ze zijn niet gedraaid.
- Bij ‘niet van toepassing’ zegt `uitkeringsrendement.beurswaarde.redenen` ‘Beurswaarde: een positief bedrag is vereist.’ De rekenkern bepaalt die reden en is beschermd. De oorzaak staat daarom in `oorzaak` naast de status.

## Herstel ronde 1 (R1-F1 tot en met R1-F8)

| Bevinding | Wijziging | Bewijs |
|---|---|---|
| R1-F1 · bron en handelsdatum beurswaarde | `analytics/snapshotvariant._factor` toetst de grondslag van de ouder nu met de bronregel van de rekenkern (`decision._beurswaarde`): positief JSON-getal, `_bron` (geen lege of witruimtebron), `_dag` (ISO-datum, ook `20261102`) gelijk aan de koersdatum van ouder-P0, valuta van P0. De oorzaak bij ‘niet van toepassing’ is de reden van de rekenkern. Rekenkern zelf ongewijzigd. | `test_beurswaarde_volgt_f_maal_p0_maal_aandelen_of_is_niet_van_toepassing`: `20261102` geeft 26.000.000 EUR; bron `"  "` en `["  "]` geven ‘niet van toepassing’. |
| R1-F2 · knop na nieuw snapshot | `SecurityAnalyses` krijgt `active` en leest de toegelaten snapshots opnieuw bij terugkeer naar Analyse. Het paneel hangt aan het nieuwste snapshot, zodat de keuze meeloopt. | Browserproef: na ‘Snapshot nieuw: peildatum 24 nov 2026’ op Snapshots en terug op Analyse zonder herladen: melding ‘Snapshot 24 nov 2026 is later vastgelegd …’, **Nieuwe analyse** primair, snapshotkeuze begint met ‘24 nov 2026 (nieuwste)’. |
| R1-F3 · ladderzone zonder grens | De zone VERKOPEN staat er alleen bij een bruikbare houdprijs. | Alleen codelezing; geen proefrun met ontbrekende houdprijs (presentatie, geen kerntest). |
| R1-F4 · herkomst in live-script | `verify-ahold-keten-live.sh` vergelijkt de opgeslagen herkomst van P0 en openingsaandelen exact met de proefinvoer (eenheid, valuta, oorsprong, elke bron met levering, vindplaats, waarde en datum), en de beurswaardemetadata (peildatum, valuta, factor, bron, beide herkomsten) ook. | `sh -n` exit 0; het script is live niet gedraaid. |
| R1-F5 · beslissing bij PDF-terugval | `test_rapport_toegang_weigeringen_en_pdf` legt vóór de terugvallen een beslissing vast: eerst zonder aanbeveling, daarna gekoppeld aan een bestaande aanbeveling. `terugval()` eist een beslissing en, bij aanbevelingen, een gekoppelde, en vergelijkt vóór en na exact. | Integratie: geslaagd (`artifacts/it-r1-v.log`). |
| R1-F6 · begrippenblok PDF | Het begrip Modelzone op pagina 5 volgt de herkomst van de voorpagina: oordeel (O) bij een aanbeveling, modelzone (M) zonder aanbeveling, ‘geen advies’ zonder zonelabel. | `test_zonder_onderbouwd_advies_volgt_het_rapport_de_modelzone` toetst beide terugvallen. |
| R1-F7 · hergebruikte run | `createAnalysis` geeft `created` (201 of 200) door. Bij 200 staat er ‘Geen nieuwe analyse: nr. N heeft dezelfde invoer en rekenversie (gemaakt …)’. Een nieuwe analyse vervangt een eerdere rapportstatus, zodat de nieuwste uitkomst zichtbaar is. | Browserproef: herhaling gaf ‘Geen nieuwe analyse: nr. 2 heeft dezelfde invoer en rekenversie (gemaakt 27 nov 2026, 01:32)’. |
| R1-F8 · klikdoel analyserij | De link vult de hele cel Nr. met ten minste 44 × 32 px en heeft de naam ‘Analyse nr. N’. | Browserproef op 1280 px: 79 × 37 en 72 × 37 px. |

Controles ronde 1:

- `sh scripts/check.sh`: exit 0, ‘LAAG 1 GESLAAGD’, 616 geslaagd (`artifacts/check-r1.log`).
- `docker compose run --build --rm test pytest -m integration -n 0 tests/test_nieuwe_analyse_integration.py tests/test_rapport_integration.py`: 2 geslaagd, exit 0 (`artifacts/it-r1.log`, `artifacts/it-r1-v.log`).
- Browserproef (`artifacts/proef-ui.sh`, niet gecommit): PROEF GESLAAGD, log `artifacts/proef-ui-nieuwe-analyse-20261127T013213Z.log`. `scrollWidth` 1280 op 1280 px en 375 op 375 px, licht en donker.

Nog open:

- `sh scripts/verify-ahold-keten-live.sh --acceptatie` is niet gedraaid (EODHD-abonnement); R1-F4 is daarom alleen syntactisch gecontroleerd.
- `verify-f2.6` en `verify-invoerbehoud` vragen een gecommitte werkboom en zijn niet gedraaid.
- R1-F3 heeft geen proefrun met een ontbrekende houdprijs gehad.

## Herstel ronde 2 (R2-F1 tot en met R2-F3)

| Bevinding | Wijziging en waarom de eis nu geldt | Bewijs |
|---|---|---|
| R2-F1 · snapshotlijst na opslag | `SecuritySnapshots` meldt elke geslaagde opslag via `onSaved`, ook als het onderdeel dan verborgen is. Het dossier telt die in `snapshotRevision` en geeft dat aan `SecurityAnalyses`. Analyse leest de toegelaten snapshots opnieuw bij terugkeer én bij elke nieuwe opslag. Elke lezing krijgt een volgnummer; alleen de laatst gestarte zet de lijst. Een ouder antwoord kan de lijst dus niet meer overschrijven. Knop, melding en paneelkeuze volgen de lijst, ook als de opslag pas afrondt nadat Analyse al in beeld is. | Browserproef (`artifacts/proef-ui.sh` en `proef-ui.mjs`, niet gecommit): de POST blijft vastgehouden (`page.route`) tot Analyse de oude lijst heeft gelezen. Die lijst bevat 21 nov en 3 nov, zonder later snapshot, en **Rapport maken** is primair. Daarna rondt de opslag af met 201. Analyse toont dan ‘Snapshot 24 nov 2026 is later vastgelegd …’, **Nieuwe analyse** primair en als eerste paneelkeuze ‘24 nov 2026 (nieuwste)’. PROEF GESLAAGD, log `artifacts/proef-ui-nieuwe-analyse-20261127T013932Z.log`. |
| R2-F2 · beurswaarde tegen de proefinvoer | In `verify-ahold-keten-live.sh` komt de verwachte beurswaarde nu uit proeffactor × proefkoers × proefaandelenstand: f = 1 en de snapshotwaarden van `koers` en `aandelen`. Eerder kwam ze uit de opgeslagen P0 en aandelen. De factor wordt ook met de proeffactor vergeleken. Een afwijking in P0 en een in de aandelen tellen zo samen mee. | De controle uit het script draait met de waarden uit Review (proef 40 EUR en 1.000.000.000 aandelen). Opgeslagen 40,00000036 EUR en 1.000.000.009 aandelen liggen elk binnen A.13, maar beurswaarde 40.000.000.720,00000324 wordt **geweigerd**. Exact 40 × 10⁹ wordt geaccepteerd. `sh -n` exit 0; het script is live niet gedraaid. |
| R2-F3 · PDF zonder zonelabel via HTTP | `test_rapport_toegang_weigeringen_en_pdf`: `besluit` en `terugval` nemen nu een run. Een tweede run op hetzelfde aandeel en snapshot krijgt een beslissende lacune, zodat de modelzone geen label heeft. Die run krijgt een opgeslagen aanbeveling zonder onderbouwing en een daaraan gekoppelde beslissing. `terugval(geblokkeerd, zonelabel=False)` downloadt via HTTP met `getaddrinfo` geblokkeerd. De proef eist een zone zonder label en ‘GEEN ADVIES’ met `geen advies: <opgeslagen status>: <opgeslagen eerste reden>` in de PDF. Runrij en, via het analysedetail vóór en na, aanbevelingen en beslissingen met hun koppeling blijven exact gelijk. De bestaande terugvallen eisen nu ook een zone met label. | `docker compose run --build --rm test pytest -m integration -n 0 tests/test_rapport_integration.py -k test_rapport_toegang_weigeringen_en_pdf`: 1 geslaagd, exit 0 (`artifacts/it-r2.log`). |

Controles ronde 2:

- `sh scripts/check.sh`: exit 0, ‘LAAG 1 GESLAAGD’, 616 geslaagd (`artifacts/check-r2.log`).
- Integratie `test_rapport_toegang_weigeringen_en_pdf`: geslaagd (`artifacts/it-r2.log`). Daarna is alleen een lege regel weggehaald voor `ruff format`.
- Browserproef: PROEF GESLAAGD. `scrollWidth` is 1280 op 1280 px en 375 op 375 px, licht en donker (`artifacts/proef-ui-nieuwe-analyse-20261127T013932Z.log`).

Nog open:

- `sh scripts/verify-ahold-keten-live.sh --acceptatie` is niet gedraaid (EODHD-abonnement). R1-F4 en R2-F2 zijn daarom alleen syntactisch en met de losse controle aangetoond.
- `verify-f2.6` en `verify-invoerbehoud` vragen een gecommitte werkboom en zijn niet gedraaid.
- R1-F3 heeft geen proefrun met een ontbrekende houdprijs gehad.

## Herstel ronde 3 (R3-F1 en R3-F2)

| Bevinding | Wijziging en waarom de eis nu geldt | Bewijs |
|---|---|---|
| R3-F1 · variant tijdens snapshotopslag | `NewAnalysisPanel` had `key={snapshots[0]?.id}`. Een verversing met een nieuwer snapshot monteerde het paneel daarom opnieuw, en de opruiming brak de lopende POST af. De key is weg; het paneel blijft gemonteerd en de aanvraag loopt door. De snapshotkeuze is nu afgeleid: een gekozen snapshot dat nog in de lijst staat, blijft gekozen. Zonder keuze, of als de keuze uit de lijst verdwijnt, volgt het paneel het nieuwste snapshot. Een nieuw snapshot verschijnt dus in de lijst (R1-F2 en R2-F1 blijven gelden). | Browserproef `artifacts/proef-ui.mjs` (niet gecommit), stap ‘R3-F1’: de snapshotopslag wordt vastgehouden. Analyse leest de oude lijst. In het paneel wordt 3 nov gekozen en **Analyse maken** geklikt; die POST wordt ook vastgehouden. Daarna rondt de opslag af. De proef eist vóór het POST-antwoord: lijst ververst met ‘24 nov 2026 (nieuwste)’, keuze 3 nov behouden, knop ‘Bezig…’. Daarna 201, statusregel ‘Analyse nr. N gemaakt ·’ en het adres `#analyse/<id van het antwoord>`. Uitkomst: zie Controles ronde 3. |
| R3-F2 · R2-rijtelling bij PDF-terugval | De R2-telling (`aantallen`: aanbevelingen, Evidence-citaten, analyseruns) staat nu vóór `terugval()` en wordt gebruikt. `terugval()` telt vóór en na elke HTTP-download, ook de download zonder zonelabel, en eist gelijke aantallen. Een extra Evidence-citaat laat de proef dus falen. De controles op nul webrequests (`getaddrinfo` geblokkeerd), op de runrij en op exacte aanbevelingen, beslissingen en koppelingen via het analysedetail zijn ongewijzigd. De latere R2-download gebruikt dezelfde telling. | `docker compose run --build --rm test pytest -m integration -n 0 tests/test_rapport_integration.py -k test_rapport_toegang_weigeringen_en_pdf`: 1 geslaagd, exit 0 (`artifacts/it-r3.log`). |

Controles ronde 3:

- `sh scripts/check.sh`: exit 0, ‘LAAG 1 GESLAAGD’, 616 geslaagd (`artifacts/check-r3.log`).
- Integratie `test_rapport_toegang_weigeringen_en_pdf`: 1 geslaagd, exit 0 (`artifacts/it-r3.log`).
- Browserproef (`artifacts/proef-ui.sh` en `proef-ui.mjs`, niet gecommit): PROEF GESLAAGD, exit 0, log `artifacts/proef-ui-nieuwe-analyse-20261127T014614Z.log`. Stap R3-F1: ‘aanvraag vastgehouden: true’. De lijst ververste vóór het POST-antwoord naar ‘24 nov 2026 (nieuwste)’, 21 nov, 21 nov, 3 nov. ‘gekozen 3 nov behouden: true’, knop ‘Bezig…’. Daarna 201 · nr. 3. De kaart opent ‘Analyse nr. 3’, ‘snapshot 3 nov 2026 · variant van nr. 2’, met statusregel ‘Analyse nr. 3 gemaakt · 27 nov 2026, 01:47’. Het adres eindigt op `#analyse/<id uit het antwoord>`. Daarna staan de melding over 24 nov en de snapshotkeuzes zoals in R2-F1. `scrollWidth` is 1280 op 1280 px en 375 op 375 px, licht en donker.

Nog open:

- De proef is alleen met de herstelde code gedraaid. Dat de oude `key` faalde, volgt uit codelezing (hermonteren → `abort()` in de opruiming) en is niet als tegenproef gedraaid.
- `sh scripts/verify-ahold-keten-live.sh --acceptatie` is niet gedraaid (EODHD-abonnement). R1-F4 en R2-F2 zijn daarom alleen syntactisch en met de losse controle aangetoond.
- `verify-f2.6` en `verify-invoerbehoud` vragen een gecommitte werkboom en zijn niet gedraaid.
- R1-F3 heeft geen proefrun met een ontbrekende houdprijs gehad.
- Mislukt een verversing van de snapshotlijst, dan vervangt de foutmelding van het onderdeel het paneel nog steeds. Dat breekt een lopende aanvraag af. De spec vraagt hiervoor geen terugval; daarom is dit niet veranderd. (Hersteld in ronde 4, R4-F1.)

## Herstel ronde 4 (R4-F1)

| Bevinding | Wijziging en waarom de eis nu geldt | Bewijs |
|---|---|---|
| R4-F1 · variant bij mislukte herlezing | Resultaat 3: de variant opent met aanmaakstatus. In `SecurityAnalyses` vervangt een mislukte lezing van de toegelaten snapshots niet langer een eerder geladen lijst (`keepSnapshots`). Dat geldt voor de herlezing bij terugkeer en na opslag, en voor de herlezing na een nieuwe analyse of beslissing. De fout staat apart als `alert` boven in Analyse, met **Opnieuw proberen**. Het paneel blijft dus gemonteerd en de lopende POST wordt niet afgebroken; bij het antwoord opent de variant via `onCreated`. **Opnieuw proberen** verhoogt alleen `snapshotRetry`, dat alleen `GET …/analyses/snapshots` opnieuw start. Zonder eerder geladen lijst blijft de bestaande foutweergave van het onderdeel gelden. Bij 401/403 roept de code zoals voorheen `onLocked` aan. | Browserproef stap ‘R4’ (`artifacts/proef-ui.mjs`, niet gecommit). De server slaat de variant op (`route.fetch`: 201 · nr. 4 op het eerder toegelaten snapshot 24 nov); het antwoord aan de browser wordt vastgehouden. Een snapshotopslag (25 nov, 201) laat Analyse herlezen; elke herlezing krijgt 503 (2 keer). Vóór het antwoord: melding ‘Toegelaten snapshots niet opnieuw gelezen: De API is niet bereikbaar.’, lijst gelijk aan die vóór de stap, keuze 24 nov behouden, knop ‘Bezig…’. Na vrijgave opent precies nr. 4: adres `#analyse/<id uit het opgeslagen antwoord>`, ‘Modelzone KOPEN q gehaald’, statusregel ‘Analyse nr. 4 gemaakt · 27 nov 2026, 01:53’. **Opnieuw proberen** gaf alleen `GET /analyses/snapshots` (200); daarna begint de keuze met ‘25 nov 2026 (nieuwste)’. |

Controles ronde 4:

- `npx tsc --noEmit -p .` en `npx eslint src/components/security-analyses.tsx` in `frontend/`: exit 0.
- Browserproef (`artifacts/proef-ui.sh` en `proef-ui.mjs`, niet gecommit): PROEF GESLAAGD, exit 0, log `artifacts/proef-ui-nieuwe-analyse-20261127T015241Z.log`. De geslaagde stap R3-F1 met een succesvolle herlezing is in dezelfde run opnieuw geslaagd (201 · nr. 3, keuze 3 nov behouden, statusregel ‘Analyse nr. 3 gemaakt ·’). `scrollWidth` is 1280 op 1280 px en 375 op 375 px, licht en donker.
- `sh scripts/check.sh` is in deze ronde niet zelf gedraaid; dat doet de server in de lus.

Nog open:

- De proef is alleen met de herstelde code gedraaid; dat de oude code faalde, volgt uit de bevinding en codelezing.
- `sh scripts/verify-ahold-keten-live.sh --acceptatie` is niet gedraaid (EODHD-abonnement).
- `verify-f2.6` en `verify-invoerbehoud` vragen een gecommitte werkboom en zijn niet gedraaid.
- R1-F3 heeft geen proefrun met een ontbrekende houdprijs gehad.

## Herstel ronde 5 (R5-F1)

| Bevinding | Wijziging en waarom de eis nu geldt | Bewijs |
|---|---|---|
| R5-F1 · variant op het nieuwste snapshot bij mislukte herlezing | Resultaat 3: **Nieuwe analyse** is alleen primair bij een toegelaten snapshot dat later is vastgelegd dan dat van de nieuwste analyse, of bij een run onder v5. De kaart las daarvoor de vlag `later_dan_nieuwste_analyse` uit de laatst geladen snapshotlijst. Faalde de herlezing na een nieuwe analyse, dan bleef die vlag van vóór de variant staan. Nu vergelijkt `AnalysisCard` de bestaande vastleggingstijden zelf: `vastgelegd` van elk toegelaten snapshot tegen `snapshot_vastgelegd` van de nieuwste analyse (`runs[0]`; de API levert de runs nieuwste eerst, `recorded_at DESC, id DESC`). De analyselijst wordt na een nieuwe analyse wel opnieuw gelezen, dus de referentie is altijd de nieuwe variant. Dezelfde uitkomst (`newer`) bepaalt de primaire knop en de melding. De referentie is ook de nieuwste analyse als een oudere analyse open staat. `recordedAfter` vergelijkt op volledige precisie: seconden via `Date.parse`, de fractie (microseconden) apart als tekst van gelijke lengte. Zonder vastleggingstijd van de nieuwste analyse geldt geen later snapshot, net als in de serverregel. De API, inclusief de vlag, is ongewijzigd. | Browserproef stap ‘R5’ (`artifacts/proef-ui.mjs`, niet gecommit), log `artifacts/proef-ui-nieuwe-analyse-20261127T015738Z.log`, zie hieronder. Tegenproef met de oude kaartcode (`git show HEAD:…security-analyses.tsx`, daarna teruggezet): de stap faalt, log `artifacts/proef-ui-nieuwe-analyse-20261127T015837Z.log`. |

Verloop van de proef (herstelde code):

1. **Werkelijk later snapshot.** Na R4 is nr. 4 (snapshot 24 nov) de nieuwste analyse en is 25 nov daarna vastgelegd. De proef eist **Nieuwe analyse** primair en de melding ‘Snapshot 25 nov 2026 is later vastgelegd …’. Geslaagd. De laatst geladen lijst bevat 25 nov met `vastgelegd` `2026-11-27T01:58:22.454094Z` en serververgelijking `true`.
2. **Variant op het nieuwste snapshot, herlezing 503.** Elke `GET …/analyses/snapshots` krijgt 503. Keuze ‘25 nov 2026 (nieuwste)’, **Analyse maken**: 201 · nr. 5. Eén 503-antwoord. Vóór **Opnieuw proberen**: adres `#analyse/<id uit het antwoord>`, statusregel ‘Analyse nr. 5 gemaakt · 27 nov 2026, 01:58’, **Rapport maken** primair, geen melding. De fout ‘Toegelaten snapshots niet opnieuw gelezen’ staat er wel. De kaart toont dus de oude lijst.
3. **Oudere analyse open.** Nr. 4 geopend via Alle analyses, lijst nog verouderd: **Rapport maken** primair, geen melding.
4. **Na Opnieuw proberen.** 200; **Rapport maken** blijft primair, geen melding.

Tegenproef (oude code, zelfde proef): bij stap 2 staat **Nieuwe analyse** primair met de melding ‘Snapshot 25 nov 2026 is later vastgelegd dan dat van de nieuwste analyse’. Dat is precies R5-F1. De proef stopt met ‘MISLUKT Error: variant op nieuwste snapshot: verkeerde primaire knop, melding of aanmaakstatus’ en ‘VERIFICATIE MISLUKT’, exit 1.

Controles ronde 5:

- `npx tsc --noEmit -p .` en `npx eslint src/components/security-analyses.tsx` in `frontend/`: exit 0.
- Vergelijkingsfunctie los met `node` getoetst: microseconde later, gelijk, met en zonder fractie in beide richtingen, `+01:00` tegen `Z`, en fracties van verschillende lengte. Alle zes ‘ok’.
- Browserproef (`artifacts/proef-ui.sh` en `proef-ui.mjs`, niet gecommit): PROEF GESLAAGD, exit 0, log `artifacts/proef-ui-nieuwe-analyse-20261127T015738Z.log`. R3-F1 en R4-F1 slaagden in dezelfde run opnieuw. Bij R4 gaven 2 herlezingen 503, lijst en keuze 24 nov bleven behouden en nr. 4 opende. **Opnieuw proberen** las alleen `/analyses/snapshots`. `scrollWidth` is 1280 op 1280 px en 375 op 375 px, licht en donker.
- `sh scripts/check.sh` is in deze ronde niet zelf gedraaid; dat doet de server in de lus.

Nog open:

- De schermregel vergelijkt nu zelf twee opgeslagen tijdstempels. Dat is geen berekening van een waarde, maar wel dezelfde vergelijking als `later_dan_nieuwste_analyse` in de API. Die vlag gebruikt het scherm niet meer; de API blijft ongewijzigd. (Vervangen in ronde 7: de vlag bepaalt knop en melding weer; de eigen vergelijking is weg.)
- `sh scripts/verify-ahold-keten-live.sh --acceptatie` is niet gedraaid (EODHD-abonnement).
- `verify-f2.6` en `verify-invoerbehoud` vragen een gecommitte werkboom en zijn niet gedraaid.
- R1-F3 heeft geen proefrun met een ontbrekende houdprijs gehad.

## Herstel ronde 6 (R6-F1)

| Bevinding | Wijziging en waarom de eis nu geldt | Bewijs |
|---|---|---|
| R6-F1 · primaire knop na een analyse uit een andere tab | Resultaat 3: **Rapport maken** is primair bij een v5-run zonder later toegelaten snapshot. De kaart vergeleek de nieuwe snapshotlijst met een analyselijst die alleen bij het laden en na een eigen handeling werd gelezen. `SecurityAnalyses` heeft nu één lezing die `GET …/analyses` en `GET …/analyses/snapshots` samen ophaalt en samen zet: bij het laden, na een nieuwe analyse of beslissing, bij terugkeer naar Analyse, na elke geslaagde snapshotopslag en bij **Opnieuw proberen**. De referentie van knop en melding (`runs[0].snapshot_vastgelegd`) is daardoor de actuele nieuwste analyse. De snapshotlijst wordt alleen vervangen samen met een gelezen analyselijst; de kaart vergelijkt dus nooit nieuwere snapshots met een oudere analyselijst. Een expliciet gekozen analyse (`#analyse/<id>`) blijft de getoonde; zonder gekozen run (`#analyse`) toont de kaart de nieuwste. (De referentie `runs[0].snapshot_vastgelegd` is in ronde 7 vervangen door de serververgelijking.) | Browserproef stap ‘R6’ met twee tabs, zie hieronder. Tegenproef met de oude kaartcode faalt op precies R6-F1. |
| Vertraagde antwoorden | Elke nieuwe lezing breekt de vorige af (`AbortController` in de opruiming van het ene effect) en een afgebroken lezing zet niets. De twee aparte lezingen met volgnummer zijn vervallen. | Stap ‘R6’: de eerste herlezing van de analyselijst krijgt het antwoord van vóór de variant pas na de latere herlezing; de lijst blijft nr. 5 tonen. |
| Leesfout tijdens een lopende aanmaak | Een mislukte herlezing houdt de geladen lijsten vast (`keep`) en staat apart als `alert` met **Opnieuw proberen**: ‘Analyses niet opnieuw gelezen: …’ of ‘Toegelaten snapshots niet opnieuw gelezen: …’. Paneel en POST blijven gemonteerd. Zolang het paneel **Nieuwe analyse** open staat, blijft de geopende analyse getoond (`held`), ook als een herlezing al een nieuwere analyse oplevert. Zonder dat verving de herlezing van de analyselijst de kaart zodra de server de variant had opgeslagen, en brak ze de lopende POST af; de bestaande R4-proef viel daarop. Is de gekozen analyse na een mislukte analyselezing niet in de geladen lijst, dan toont het onderdeel de fout met **Opnieuw proberen** in plaats van ‘bestaat niet’. | Stap ‘R4’ (ongewijzigd scenario, snapshotlezing 503) en de nieuwe stap ‘analyselijst 503 tijdens aanvraag’. |

Verloop van stap R6 (herstelde code; `artifacts/proef-ui.mjs`, niet gecommit; log `artifacts/proef-ui-nieuwe-analyse-20261127T021354Z.log`):

1. **Tab 1 vooraf.** Adres `#analyse/<id nr. 4>`, ‘Analyse nr. 4’, ‘snapshot 24 nov 2026 · variant van nr. 3’, v5. 25 nov is later vastgelegd: **Nieuwe analyse** primair, melding ‘Snapshot 25 nov 2026 is later vastgelegd …’.
2. **Tab 2.** Keuze ‘25 nov 2026 (nieuwste)’, **Analyse maken**: 201 · nr. 5 op snapshot 2026-11-25.
3. **Tab 1 terug naar Analyse zonder herladen** (Snapshots, daarna Terug naar `#analyse/<id nr. 4>`). Lezingen `/analyses` en `/analyses/snapshots`, 0 paginaladingen, de paginamarkering staat er nog. De kaart toont nog ‘Analyse nr. 4’ op 24 nov; **Rapport maken** primair, geen melding; Alle analyses toont 5, 4, 2, 3.
4. **Vertraagd oud antwoord.** Het vastgehouden antwoord met de nummers 4, 3, 2, 1 is daarna vrijgegeven; kaart en lijst zijn ongewijzigd (nr. 5 staat er nog, **Rapport maken** primair). Die oude lezing was al afgebroken bij het verlaten van Analyse; of de browser het antwoord nog heeft ontvangen is niet vastgesteld.
5. **Via het tabblad Analyse** (`#analyse`): ‘Analyse nr. 5’, ‘snapshot 25 nov 2026, de nieuwste · variant van nr. 4’, **Rapport maken** primair, geen melding.
6. **Analyselijst 503 tijdens een lopende aanmaak.** Snapshot 26 nov opgeslagen (201); melding over 26 nov en **Nieuwe analyse** primair. **Analyse maken** op ‘26 nov 2026 (nieuwste)’: de server slaat 201 · nr. 6 op, het antwoord wordt vastgehouden. Terugkeer naar Analyse geeft `GET …/analyses` 503: ‘Analyses niet opnieuw gelezen: De API is niet bereikbaar.’, keuze 26 nov behouden, knop ‘Bezig…’, kaart nog nr. 5. Na vrijgave: adres `#analyse/<id nr. 6>`, de lijst geeft nog 503 en het onderdeel toont ‘De API is niet bereikbaar.’ met **Opnieuw proberen**. Daarna opent ‘Analyse nr. 6’ met ‘Analyse nr. 6 gemaakt · 27 nov 2026, 02:14’, **Rapport maken** primair, geen melding.

De eerdere proeven slaagden in dezelfde run: weigering in het paneel, **Analyse maken** met statusregel, PDF-download, herhaling, R2-F1, R3-F1 (201 · nr. 3, keuze 3 nov behouden, ‘Bezig…’), R4-F1 (2 keer 503 op de snapshotlijst, lijst en keuze 24 nov behouden, nr. 4 opent) en R5-F1. R5-F1 loopt nu na R6 en gebruikt daarom snapshot 27 nov: melding over 27 nov bij nr. 6 als nieuwste, daarna 201 · nr. 7 met snapshotlijst 503, **Rapport maken** primair zonder melding, ook met nr. 4 open en na **Opnieuw proberen**. In R4 leest **Opnieuw proberen** nu beide lijsten (`/analyses` en `/analyses/snapshots`) en niet het analysedetail; de proef eist dat in plaats van alleen de snapshotlijst.

Tegenproef (oude kaartcode uit `git show HEAD:…security-analyses.tsx`, daarna teruggezet; log `artifacts/proef-ui-nieuwe-analyse-20261127T021248Z.log`): bij stap 3 leest tab 1 alleen `/analyses/snapshots`, houdt **Nieuwe analyse** primair en meldt ‘Snapshot 25 nov 2026 is later vastgelegd dan dat van de nieuwste analyse’. De proef stopt met ‘MISLUKT Error: R6-F1: na terugkeer geen Rapport maken primair, melding aanwezig, andere analyse of pagina herladen’, exit 1.

Controles ronde 6:

- `npx tsc --noEmit -p .` en `npx eslint src/components/security-analyses.tsx` in `frontend/`: exit 0.
- Browserproef (`artifacts/proef-ui.sh` en `proef-ui.mjs`, niet gecommit): PROEF GESLAAGD, exit 0, log `artifacts/proef-ui-nieuwe-analyse-20261127T021354Z.log`. `scrollWidth` is 1280 op 1280 px en 375 op 375 px, licht en donker.
- `sh scripts/check.sh` is in deze ronde niet zelf gedraaid; dat doet de server in de lus.

Nog open:

- Met het paneel open blijft de geopende analyse staan, ook als `#analyse` intussen een nieuwere analyse kent; na **Annuleren** toont `#analyse` de nieuwste. De spec noemt dit niet; het is nodig om paneel, weigering en lopende aanvraag te behouden.
- Analyse verlaten breekt een lopende lezing af; de terugkeer leest opnieuw. Een mislukte herlezing bij ‘Nog geen analyse’ heeft geen eigen melding.
- `sh scripts/verify-ahold-keten-live.sh --acceptatie` is niet gedraaid (EODHD-abonnement).
- `verify-f2.6` en `verify-invoerbehoud` vragen een gecommitte werkboom en zijn niet gedraaid.
- R1-F3 heeft geen proefrun met een ontbrekende houdprijs gehad.

## Herstel ronde 7 (R7-F1 en R7-F2, onderzoek #3398)

| Bevinding | Wijziging en waarom de eis nu geldt | Bewijs |
|---|---|---|
| R7-F1 · opslag in een andere tab tussen de twee lezingen | Resultaat 3: **Rapport maken** is primair bij een v5-run zonder later toegelaten snapshot. De kaart combineerde twee antwoorden: `runs[0].snapshot_vastgelegd` uit `GET …/analyses` tegen `vastgelegd` uit `GET …/analyses/snapshots`. Een opslag tussen die twee lezingen gaf een onjuiste uitkomst. Nu bepaalt alleen de snapshotlezing knop en melding, met de bestaande serververgelijking `later_dan_nieuwste_analyse`: `analyse_snapshots` leest de nieuwste analyse en de toegelaten snapshots in één transactie. De eigen tijdvergelijking (`instant`, `recordedAfter`) is weg; het scherm vergelijkt niets meer zelf. De lezing haalt eerst de analyselijst en daarna de snapshotlijst op en zet beide samen. De vergelijking is dus nooit ouder dan de getoonde analyselijst. API en backend zijn ongewijzigd. | Browserproef stap ‘R7-F1’, zie hieronder. Tegenproef met de kaartcode van ronde 6 faalt op precies R7-F1. |
| R7-F2 · variant openen bij 503 op de analyselijst | Resultaat 3: de variant opent met aanmaakstatus. De gekozen analyse moest in de geladen analyselijst staan; faalde de herlezing na HTTP 201, dan stond er alleen een foutmelding. Nu geldt een analyse die het POST-antwoord bevestigt (`created.id`) ook als bekend. `AnalysisRequest` haalt het detail op via die run-ID. De melding ‘Analyses niet opnieuw gelezen: …’ met **Opnieuw proberen** staat erboven; Alle analyses toont de laatst gelezen lijst. | Browserproef stap ‘R7-F2’, zie hieronder. |
| Mislukte snapshotlezing (R4-F1 en R5-F1 behouden) | Een mislukte snapshotlezing houdt de geladen lijst vast, met de melding en **Opnieuw proberen**; paneel en lopende aanvraag blijven staan. De vergelijking in die lijst is na een hier gemaakte analyse (HTTP 201) van vóór die analyse. `SecurityAnalyses` telt daarom de bevestigde nieuwe analyses (`additions`) en onthoudt bij welke telling de snapshotlijst is gelezen (`compared`). Zijn die ongelijk, dan toont de kaart geen later snapshot: geen melding en **Rapport maken** primair vanaf v5, tot een snapshotlezing slaagt. Een herhaalde POST (HTTP 200) verandert de telling niet. | Stappen ‘R4’ en ‘R5’ in dezelfde run, ongewijzigd scenario. |

Verloop (herstelde code; `artifacts/proef-ui.mjs`, niet gecommit; log `artifacts/proef-ui-nieuwe-analyse-20261127T081320Z.log`):

1. **Tab 1 vooraf.** `#analyse/<id nr. 4>`, v5 op snapshot 24 nov; 25 nov is later vastgelegd: **Nieuwe analyse** primair met de melding over 25 nov.
2. **Lezing 1 in tab 1** (Snapshots, daarna Terug). `GET …/analyses` is afgeleverd met de nummers 4, 3, 2, 1. De proef houdt `GET …/analyses/snapshots` vast vóór ze de server bereikt.
3. **Tab 2 tussen de twee lezingen.** Keuze ‘25 nov 2026 (nieuwste)’, **Analyse maken**: 201 · nr. 5 op snapshot 2026-11-25.
4. **Snapshotlezing vrijgegeven.** De server antwoordt voor alle vijf toegelaten snapshots `later_dan_nieuwste_analyse: false`. Tab 1 toont ‘Analyse nr. 4’ op 24 nov, **Rapport maken** primair, geen melding, 0 paginaladingen. Alle analyses toont nog 4, 2, 3 (en nr. 1 ingeklapt): de lijst van vóór de opslag.
5. **Vertraagd oud antwoord** (R6): het vastgehouden antwoord van een eerdere analyselezing is daarna afgeleverd; knop en lijst zijn ongewijzigd.
6. **Volgende terugkeer** (R6-F1): Alle analyses toont 5, 4, 2, 3; **Rapport maken** primair. Via het tabblad Analyse opent nr. 5 op ‘25 nov 2026, de nieuwste’.
7. **R7-F2.** Snapshot 26 nov opgeslagen; melding en **Nieuwe analyse** primair. **Analyse maken** op 26 nov: de server slaat 201 · nr. 6 op, het antwoord wordt vastgehouden en de analyselijst geeft 503 (‘Analyses niet opnieuw gelezen: …’, keuze behouden, ‘Bezig…’). Na vrijgave, zonder klik op **Opnieuw proberen**: lezingen `/analyses 503`, `/analyses/snapshots 200` en `/analyses/<nr. 6> 200`. Adres `#analyse/<id nr. 6>`, ‘Analyse nr. 6’, ‘Modelzone KOPEN q gehaald’, statusregel ‘Analyse nr. 6 gemaakt · 27 nov 2026, 08:14’, **Rapport maken** primair, geen melding over een later snapshot. De leesfout staat erboven; Alle analyses toont 5, 4, 2, 3. Na **Opnieuw proberen**: geen fout, lijst 6, 5, 4, 2, 3, statusregel staat er nog.
8. **R4 en R5 ongewijzigd.** R4: 2 keer 503 op de snapshotlijst, lijst en keuze 24 nov behouden, ‘Bezig…’, daarna opent nr. 4 met statusregel. R5: lijst met 27 nov `true`, 201 · nr. 7 op 27 nov met snapshotlijst 503: statusregel ‘Analyse nr. 7 gemaakt’, **Rapport maken** primair, geen melding, leesfout zichtbaar; ook met nr. 4 open en na **Opnieuw proberen** (200).

Tegenproef (kaartcode van ronde 6, daarna teruggezet en met `cmp` gelijk bevonden; log `artifacts/proef-ui-nieuwe-analyse-20261127T081650Z.log`): na stap 4 houdt tab 1 **Nieuwe analyse** primair met ‘Snapshot 25 nov 2026 is later vastgelegd dan dat van de nieuwste analyse’, terwijl het serverantwoord overal `false` geeft. De proef stopt met ‘MISLUKT Error: R7-F1: na opslag tussen de twee lezingen geen Rapport maken primair, …’, exit 1.

Controles ronde 7:

- `npx tsc --noEmit -p .` en `npx eslint src/components/security-analyses.tsx` in `frontend/`: exit 0.
- Browserproef (`artifacts/proef-ui.sh` en `proef-ui.mjs`, niet gecommit): PROEF GESLAAGD, exit 0, log `artifacts/proef-ui-nieuwe-analyse-20261127T081320Z.log`. De eerdere stappen (weigering, statusregel, PDF, herhaling, R2-F1, R3-F1) slaagden in dezelfde run. `scrollWidth` is 1280 op 1280 px en 375 op 375 px, licht en donker.
- `sh scripts/check.sh` en de volledige integratiesuite zijn in deze ronde niet zelf gedraaid; dat doet de server in de lus.

### Onderzoek #3398

De serverrun gaf 1 mislukt, 203 geslaagd: `test_a_limit_fails_the_extraction_and_stops_the_process[limited2-pdftotext]` op werker gw1, met `assert ['pdftotext -v '] == []`.

- **Oorzaak.** `_pdftotext_processes()` in `tests/test_document_text_integration.py` leest heel `/proc` van de container en telt elk proces waarvan het eerste argument op `pdftotext` eindigt. De suite draait met vier xdist-werkers in één container. Elke `PdfText`-instantie bepaalt haar versie één keer met `pdftotext -v`; elke test die een PDF uitleest, start dat proces dus. De scan telde zo'n versieproces van een ander proces. Het eigen proces van de test is het niet: de uitlezing onder de limiet heeft de argumenten `-enc UTF-8 -layout <pad> -`, en `subprocess.run` wacht op de eigen `pdftotext -v` vóór het terugkeert.
- **Bewijs.** `artifacts/it-3398.log`: `docker compose run --rm test pytest -m integration -n 0 <deze test>` gaf 3 geslaagd, exit 0. Dezelfde opdracht naast een los proces dat `pdftotext -v` herhaalt, gaf 2 mislukt en 1 geslaagd, exit 1, twee keer met precies `assert ['pdftotext -v '] == []`.
- **Wat ontbreekt.** Welke test op welke werker op dat moment `pdftotext -v` draaide, staat niet in het serverlog (geen tijden of volgorde per werker). Kandidaten zijn de andere tests in hetzelfde bestand en `test_documents_integration.py` en `test_document_delete_integration.py`.
- **Verband met deze opdracht.** Geen: het testbestand en de pdftotext-adapter zijn niet gewijzigd, en deze ronde raakt alleen `security-analyses.tsx`. De test is niet aangepast; de spec noemt het bestand niet. Een herstel zou de scan beperken tot kindprocessen van het eigen proces of tot opdrachtregels met het eigen documentpad.

Nog open:

- Mislukt de snapshotlezing na een hier gemaakte analyse op een ouder snapshot, dan staat **Rapport maken** primair tot **Opnieuw proberen** slaagt, ook als er een later toegelaten snapshot is. De leesfout staat dan in beeld. Het scherm heeft op dat moment geen serververgelijking voor de nieuwe nieuwste analyse en leidt er zelf geen af.
- De analyselijst kan één lezing achterlopen op de vergelijking (stap 4: geen melding, nr. 5 nog niet in de lijst). Een volgende lezing haalt dat in; het scherm vraagt de server niet uit zichzelf opnieuw.
- De lezing is nu twee aanvragen na elkaar in plaats van tegelijk.
- #3398 kan terugkomen zolang de scan processen van andere werkers telt.
- Met het paneel open blijft de geopende analyse staan, ook als `#analyse` intussen een nieuwere analyse kent.
- `sh scripts/verify-ahold-keten-live.sh --acceptatie` is niet gedraaid (EODHD-abonnement).
- `verify-f2.6` en `verify-invoerbehoud` vragen een gecommitte werkboom en zijn niet gedraaid.
- R1-F3 heeft geen proefrun met een ontbrekende houdprijs gehad.

<!-- promptmanager-loop-run-trace run=218 -->
## Runspoor looprun #218

Dit runspoor vat het opgeslagen bewijs van looprun #218 in PromptManager samen. Het detailbewijs staat bij die run in PromptManager, met het runnummer als sleutel, voor zover bewaard en toegankelijk. Het spoor bevat geen controlelogs, prompts of streamuitvoer, bevat geen nieuw AI-oordeel en beoordeelt of wijzigt eerdere tekst in dit verslag niet.

### Run

- Runnummer: 218
- Keten: `Implementation loop`
- Branch: `delivery/run-218-nieuwe-analyse` (bronbranch `main`)
- Gecontroleerde versie van de geaccepteerde release: inhoud `23a410d2ddc4`, spec `a3bf063f52b0`

### Release

- Releasecommit: `efaa30e8ebe3`
- Mergecommit: `65304fb970ee`
- Gedeployde commit: `65304fb970ee`
- Back-upverwijzing: `[pad weggelaten] (hostpad van de Docker Engine)`
- Eerdere releases, afwijzingen en terugdraaiingen in deze run: geen

### Controles

- Opdracht `sh scripts/check.sh`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `ac2ccf011b66`, spec `d7b7fd767cf3`
- Opdracht `docker compose run --build --rm test`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `ac2ccf011b66`, spec `d7b7fd767cf3`
- Eerdere controlerondes: 8

### Reviews

- Reviewronde 1: rol `Loop: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel FAIL, score 6, gecontroleerde versie inhoud `bf4fe487fc8f`, spec `d7b7fd767cf3`, bevindingen: 8
  - hoog: Resultaat 1 vereist een bruikbare bron en dezelfde handelsdatum: bij ouder-P0 12,34 EUR, één openingsaandeel en beurswaarde 12.340.000 EUR levert een bronlijst met alleen witruimte toch een bruikbare variantbeurswaarde van 26.000.000 EUR op, terwijl een geldige bron met '20261102' ten onrechte word…
  - hoog: Resultaat 3 vereist dat een later vastgelegd toegelaten snapshot Nieuwe analyse primair maakt, maar wie bij een v5-run eerst Rapport maken als primaire knop ziet, vervolgens in Snapshots zo’n snapshot maakt en terugkeert naar Analyse, houdt de oude knop, melding en snapshotkeuze totdat de pagina op…
  - hoog: Resultaat 3 en het ontwerp vereisen dat de prijsladder de opgeslagen grenzen volgt en de zone bij een ontbrekende grens weglaat, maar bij een bruikbare koopgrens van 100 en een uitgeschakelde houdgrens tekent de ladder toch VERKOPEN boven 100.
  - hoog: Meetbare acceptatie eist dat de herkomst van P0 en openingsaandelen exact tegen de proefinvoer wordt getoetst, maar de proef slaagt ook als beide opgeslagen leverings-ID’s verkeerd zijn en dezelfde verkeerde herkomsten in de beurswaardemetadata terugkomen.
  - hoog: Meetbare acceptatie eist bij PDF-terugval een exacte vergelijking van een bestaande aanbeveling en haar gekoppelde beslissing vóór en na de download, maar de proef slaat geen beslissing op en vergelijkt daardoor in elke terugvalsituatie twee lege beslissingslijsten.
  - middel: In een PDF zonder aanbeveling zet de voorpagina het advies bij modelzone KOPEN terecht onder M, terwijl het begrippenblok op pagina 5 hetzelfde advies als oordeel (O) omschrijft.
  - middel: Bij een herhaalde POST die HTTP 200 met een bestaande run teruggeeft, meldt Analyse opnieuw ‘Analyse nr. N gemaakt’ met het oorspronkelijke tijdstip, waardoor de aanmaakstatus de hergebruikte run als zojuist aangemaakt presenteert.
  - middel: Op 1280 px is in Alle analyses alleen het cijfer van het analyserijnummer klikbaar, waardoor het klikdoel zelfs de ondergrens van 32 px voor kleine rijbediening uit de vereiste UI-regels niet haalt.
  - Tegelijk met de controles (item #3356): controles green in 52 s, review in 222 s
- Reviewronde 2: rol `Loop: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel FAIL, score 7, gecontroleerde versie inhoud `26e76c815df8`, spec `d7b7fd767cf3`, bevindingen: 3
  - hoog: Volgens Resultaat 3 moet Nieuwe analyse primair zijn zodra een later toegelaten snapshot is vastgelegd, maar als de gebruiker tijdens het opslaan terugkeert naar Analyse en de snapshotlijst vóór de opslag wordt gelezen, blijven Rapport maken en de oude snapshotkeuze zichtbaar nadat de opslag is vol…
  - hoog: Meetbare acceptatie vereist een vergelijking van de beurswaarde met de proefinvoer binnen A.13, maar bij een proefkoers van 40 EUR en 1 miljard aandelen accepteert het script opgeslagen waarden van 40,00000036 EUR en 1.000.000.009 aandelen met een beurswaarde van circa 40.000.000.720 EUR, die buite…
  - hoog: Meetbare acceptatie vraagt bij PDF-terugval om rijbehoud, nul webrequests en een exacte vergelijking van aanbeveling en gekoppelde beslissing per download, maar het geblokkeerde proefgeval zonder zonelabel wordt alleen direct gerenderd in de unitproef en doorloopt die HTTP-controles niet.
  - Tegelijk met de controles (item #3363): controles green in 53 s, review in 136 s
- Reviewronde 3: rol `Loop: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel FAIL, score 8, gecontroleerde versie inhoud `048f95d81951`, spec `d7b7fd767cf3`, bevindingen: 2
  - hoog: Resultaat 3 vereist dat een geslaagde variant opent met aanmaakstatus, maar als de gebruiker tijdens een snapshotopslag terugkeert naar Analyse en op een reeds toegelaten snapshot een variant maakt, kan de daaropvolgende lijstverversing het paneel opnieuw monteren en de lopende POST afbreken, waard…
  - hoog: Meetbare acceptatie vereist de R2-controles op rijbehoud bij PDF-terugval, maar de nieuwe HTTP-proef zonder zonelabel zou ook slagen als de download een extra Evidence-citaat opslaat, omdat de bestaande R2-rijtelling ontbreekt in de terugvalcontrole.
  - Tegelijk met de controles (item #3370): controles green in 54 s, review in 75 s
- Reviewronde 4: rol `Loop: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel FAIL, score 8, gecontroleerde versie inhoud `ad3d0721e615`, spec `d7b7fd767cf3`, bevindingen: 2
  - hoog: Resultaat 3 eist dat een geslaagde variant opent met aanmaakstatus, maar als na een snapshotopslag de achtergrondlezing van de toegelaten snapshots HTTP 503 geeft terwijl de variant op een eerder toegelaten snapshot al is opgeslagen en het POST-antwoord nog onderweg is, vervangt de foutmelding het …
  - middel: Wie tijdens een snapshotopslag met het standaard geselecteerde snapshot van 21 november op Analyse maken klikt, ziet bij een geslaagde lijstverversing de uitgeschakelde keuzelijst naar 24 november springen terwijl de lopende POST nog het snapshot van 21 november gebruikt.
  - Tegelijk met de controles (item #3377): controles green in 53 s, review in 66 s
- Reviewronde 5: rol `Loop: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel FAIL, score 8, gecontroleerde versie inhoud `165dfbcfd289`, spec `d7b7fd767cf3`, bevindingen: 1
  - hoog: Resultaat 3 vereist Rapport maken als primaire knop voor een v5-run zonder later toegelaten snapshot, maar als de variant op het nieuwste toegelaten snapshot slaagt en de daaropvolgende snapshotlezing HTTP 503 geeft, blijft Nieuwe analyse primair en meldt de kaart ten onrechte dat het snapshot van …
  - Tegelijk met de controles (item #3384): controles green in 50 s, review in 64 s
- Reviewronde 6: rol `Loop: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel FAIL, score 8, gecontroleerde versie inhoud `06d03c418bf2`, spec `d7b7fd767cf3`, bevindingen: 1
  - hoog: Resultaat 3 vereist Rapport maken als primaire knop voor een v5-run zonder later toegelaten snapshot, terwijl na opslag van analyse nr. 5 op het nieuwste snapshot van 25 november in een tweede browsertab de eerste tab bij terugkeer naar Analyse Nieuwe analyse primair houdt en 25 november als later …
  - Tegelijk met de controles (item #3391): controles green in 55 s, review in 58 s
- Reviewronde 7: rol `Loop: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel FAIL, score 8, gecontroleerde versie inhoud `88034388d714`, spec `d7b7fd767cf3`, bevindingen: 2
  - hoog: Resultaat 3 vereist Rapport maken als primaire knop voor een v5-run zonder later toegelaten snapshot, maar als bij terugkeer naar Analyse de analyselijst nr. 4 leest vlak vóór tab 2 nr. 5 op het nieuwste snapshot van 25 november opslaat en de snapshotlijst vlak erna leest, tonen de twee succesvolle…
  - hoog: Resultaat 3 vereist dat de gemaakte variant opent met aanmaakstatus, maar in de browserproef geeft de POST voor nr. 6 HTTP 201 en blokkeert een 503 op alleen de analyselijst het ophalen van het analysedetail, waardoor tot een handmatige klik op Opnieuw proberen geen analysekaart, modelzone of aanma…
  - Tegelijk met de controles (item #3398): controles red in 51 s, review in 86 s
- Reviewronde 8: rol `Loop: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel FAIL, score 8, gecontroleerde versie inhoud `ac2ccf011b66`, spec `d7b7fd767cf3`, bevindingen: 3
  - hoog: Resultaat 1 vereist dat ‘Aannames van’ de ouder kiest, maar als nr. 6 na HTTP 201 opent terwijl de analyselijst HTTP 503 geeft en nog met nr. 5 begint, toont het opnieuw geopende paneel nr. 5 als geselecteerde ouder en verstuurt ‘Analyse maken’ zonder wijziging de ID van nr. 6.
  - hoog: Resultaat 3 vereist ‘Nieuwe analyse’ als primaire knop bij een later vastgelegd toegelaten snapshot, maar als de geladen lijst 27 november bevat, de gebruiker met succes een v5-variant op 25 november maakt en alleen de herlezing van de snapshots HTTP 503 geeft, verdwijnt de melding over 27 november…
  - laag: Vervolg: bugfix. De bestaande integratieproef telt alle pdftotext-processen in de container en kan daardoor falen op een versieopvraag uit een ander proces, zoals met 'pdftotext -v' is gereproduceerd in 'artifacts/it-3398.log'.
  - Tegelijk met de controles (item #3408): controles green in 64 s, review in 97 s
- Reviewronde 9: rol `Loop: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel PASS, score 9, gecontroleerde versie inhoud `23a410d2ddc4`, spec `a3bf063f52b0`, bevindingen: geen bevindingen

### Acceptatieproeven

- Versie `efaa30e8ebe3`: AKKOORD

### Eigenaarsbesluiten

- 2026-11-27 09:51:04: release geaccepteerd, archiveren gekozen

Onveilig detail, zoals een geheime waarde of een absoluut lokaal pad, is weggelaten.
