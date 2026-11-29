# Bouwverslag gevoeligheidsraster

De stap bouwt rekenversie 8 met een opgeslagen 5 × 5-raster, omslaggewicht en een laatste
rapportpagina. De spec is ongewijzigd.

| Eis | Implementatie en bewijs |
|---|---|
| Volledige rasterberekening | `analytics/sensitivity.py` rekent elke marge/multiplecombinatie opnieuw via `bereken`. P/FCFE schaalt de vaste referentiemultiple. `test_sensitivity.py` bewijst de middencel, 7,6% / HOUDEN / FCFE 1, de P/FCFE-factor en onbruikbare multiple met reden. |
| Omslaggewicht | Genormaliseerde gewichten verschuiven naar beide uiterste scenario's; de overige gewichten dalen evenredig. De bestaande A.10-zonepoort beslist. De kerntest bewijst +15 pp op Positief, geen omslag en uitgeschakelde houdgrens. |
| Verkoop versus economische waarde | De rapportadapter leest Basis `gekozen_verkoop`, `waardering.p_h`, de gebruikte multiple, gewogen IRR en omslag-kₑ uit de opgeslagen run. De HTTP-proef vergelijkt de PDF met de opgeslagen waarden in EUR en USD, inclusief status en reden zonder kₑ-interval. |
| Rapportpagina | Na de bestaande pagina's en kasbuffervervolg; 25 cellen met zonekleur en label, middenomlijning en FCFE per margerij. Onbruikbare cellen verwijzen naar hun volledige reden op dezelfde pagina. De HTTP-proef toetst ook vervolgpagina's, bronmarkering naar p. 5 en 409 zonder PDF bij rasteroverloop. |
| Oude runs en herhaling | Geen migratie of wijziging van opgeslagen productieruns. De HTTP-proef controleert dat een v6-proefrecord leesbaar blijft zonder rasterpagina, herhaling beide versies noemt en leesacties de rij niet wijzigen; v8-herhaling geeft 0 verschillen. |
| Ahold | De bestaande ketenproef heeft stap `raster`, afhankelijk van `verkoop`, voor de P/FCFE-variant, CLI-herhaling en PDF-tekst tegenover de run. |

Gewijzigd: Analytics API/runuitvoer en nieuwe `sensitivity.py`; Application leesprojectie,
CLI en rapportadapter; rapportrenderer en nieuwe rasterpagina; gegenereerde API-typen;
versiegebonden tests, kerntests, HTTP/PDF-proef en Ahold-ketenproef.

## Uitvoering

- `uv run --locked pytest tests/test_sensitivity.py tests/test_analytics.py tests/test_kasbrug.py -q`: exit 0, 94 geslaagd;
  `artifacts/gevoeligheidsraster-kern.log`.
- `uv run --locked pytest tests/test_rapport.py -q`: exit 0, 93 geslaagd;
  `artifacts/gevoeligheidsraster-rapport.log`.
- `docker compose run --rm test pytest tests/test_sensitivity_integration.py tests/test_runopslag_integration.py tests/test_nieuwe_analyse_integration.py -q -p no:cacheprovider`: exit 0, 27 geslaagd;
  `artifacts/gevoeligheidsraster-http.log`. EUR, USD, kasbuffervervolg, overloop, v6 en herhaling zijn hierin getoetst. Acht bestaande SQLAlchemy-deprecatiewaarschuwingen.
  Een eerdere herhaling werd onderbroken door de gelijktijdige herstart van de proefdatabase; de succesvolle herhaling draaide afzonderlijk.
- `uv run --locked lint-imports`: exit 0, 15 contracten intact;
  `artifacts/gevoeligheidsraster-imports.log`.
- `sh scripts/api-types.sh`: exit 0, OpenAPI en TypeScript opnieuw gegenereerd;
  `artifacts/gevoeligheidsraster-api-typen.log`.
- `uv run --locked mypy`: exit 0, 181 bestanden; `artifacts/gevoeligheidsraster-typen.log`.
- `uv run --locked ruff check .`: exit 0; `artifacts/gevoeligheidsraster-lint.log`.
- `uv run --locked ruff format --check .`: exit 0, 181 bestanden;
  `artifacts/gevoeligheidsraster-format.log`.
- `sh scripts/api-types.sh --check`: exit 0; `artifacts/gevoeligheidsraster-api-drift.log`.
- `pnpm exec tsc --noEmit`: exit 0; `artifacts/gevoeligheidsraster-frontend-typen.log`.
- `sh scripts/verify-select.sh --check`, `sh -n scripts/verify-ahold-keten-live.sh` en
  `git diff --check`: exit 0.
- `PROMPTMANAGER_TASK_PATH=.ai/features/.archive/gevoeligheidsraster sh scripts/verify-ahold-keten-live.sh --acceptatie`:
  exit 0, `artifacts/verify-ahold-keten-live-20261129T211206Z.log`.
  Broncode `ad186abcc35b651a179384868db950ce02662e2e`, schone werkboom aan begin en einde.
  De proef gebruikte een warme bronbasis en duurde 76,0 seconden. Twee eerdere pogingen
  legden fouten in de proefcode bloot: een lokaal gedefinieerde downloadfunctie en de
  afgesloten standaardinvoer van de testwrapper. Beide zijn in het bestaande script hersteld.
- Volgens `.claude/rules/testing.md` voert de server in deze lus `sh scripts/check.sh`
  en de volledige integratiesuite uit; die zijn in deze stap niet als geheel gedraaid.

## Waargenomen Ahold-uitvoer

De P/FCFE-run `b07b745e-54eb-49eb-948a-67971552a4dc` heeft H = 3 en N = 4.
`aimm analyse herhaal` geeft 0 verschillen. Alle 25 celteksten, alle vijf FCFE-rijwaarden,
de verkoopvergelijking en de rendementsregel staan op weergaveprecisie in de opgehaalde PDF.

| Onderdeel | Opgeslagen uitkomst | PDF |
|---|---|---|
| Middencel | IRR 0,037861235551333096941916548114232; VERKOPEN; FCFE J1 1.864.348.238,8 | 3,8%; VERKOPEN; €1,86 mrd |
| +1 pp en ×1,2 | IRR 0,227759644092182315720373471922449; KOPEN; FCFE J1 2.587.065.464,8 | 22,8%; KOPEN; €2,59 mrd |
| Omslaggewicht | 10,77650495231084171263852278244146 pp op Positief, naar HOUDEN | +10,78 pp op Positief |
| Basis op H | Gekozen verkoop tegenover economische P[H], opgeslagen referentiemultiple | verkoop €33,91 (P/FCFE 14,0×); economisch €55,92 |
| Omslag-kₑ | niet van toepassing; Geen k_e-zoekinterval opgegeven. | Dezelfde status en reden; aangeduid als economische verkoop bij K(q) = P0 |

[Run in de proefomgeving](http://pm36-wt274-f519ce.localhost:8505/aandelen/399ae9cd-07c4-4606-a3fa-f058cf1d66ef#analyse/b07b745e-54eb-49eb-948a-67971552a4dc).
De HTTP-proef toetst aanvullend een bronmarkering tot p. 5 en bedragen in USD.

## Beperkingen in de aangeleverde opdracht

`project/aimm_development_standards.md` bestaat niet in de worktree. De regels uit
`CLAUDE.md`, `.claude/rules/` en de bestaande implementaties zijn gevolgd.
De oorspronkelijke bouw gebruikte voor de compatibiliteitsproef een omgelabeld v8-record.
Dat bewijs is vervangen door de hieronder beschreven historische v6-proef.


## Herstel review #3956

| Bevinding / eis | Herstel en onderscheidend bewijs |
|---|---|
| R1-F1 / Resultaat 2 | `omslaggewicht` onderzoekt iedere scenariorol die het laagste of hoogste ongeronde rendement deelt. `test_ahold_gedeelde_uitersten` gebruikt Ahold-EV/EBITDA, met hetzelfde pad voor Negatief en Tegenvaller en hun eigen gewichten. Tegenvaller wint met circa +0,22038 pp; de test toetst de zone vlak vóór en na zowel die grens als +0,26445 pp voor Negatief. |
| R1-F2 / Resultaten 1 en 4 | De celopmaak toont een opgeslagen bruikbare IRR vóór de zonestatus wanneer het label ontbreekt; de voetnoot houdt de opgeslagen reden. `test_ahold_irr_zonder_zonelabel` maakt een Ahold-P/FCFE-run met houdgrens uit en toetst via HTTP de PDF: 3,8%, de zonestatus en de reden. |
| R1-F3 / v8-keten | Beide asserties op nieuw gemaakte analyses in `nieuweanalyse` verwachten 8. De opgeslagen ouder blijft expliciet versie 4. De stap is gekoppeld aan dit dossier zodat de acceptatieproef haar gericht meeneemt, met haar afhankelijkheden. |
| R1-F4 / PDF-proef | De HTTP-proef en live-rasterproef gebruiken de opgeslagen run voor hun verwachtingen, zonder `schema8`. De HTTP-proef toetst de buitencel en haar complete margerij inclusief Basis-FCFE; verkoop en economische waarde staan elk onder hun eigen label. EUR en USD, de opgeslagen omslag-kₑ-status en reden zonder interval, bronmarkering tot p. 5 en HTTP 409 zonder PDF blijven getoetst. |
| R1-F5 / historische compatibiliteit | Historische `voorpagina` op ongewijzigde code `bf8241a8fe6457919e1b41378b73b02c44526c63`, in eigen Compose-project `aimm-r3956-v6`, produceerde run `ee097197-9a08-4da1-9acc-462e8e177fb7`. De nieuwe integratietest importeert dat volledige record ongewijzigd, controleert de exporthash en rijgelijkheid, CLI-weigering met 6 én 8, HTTP-PDF met vijf pagina's zonder raster, en volledige rijgelijkheid vóór/na. De omgelabelde proef is verwijderd. |

Herkomst, opdracht, hashes en ondersteunende rijen staan in
[`ahold-raster-herkomst.md`](../../../../../backend/tests/fixtures/ahold-raster-herkomst.md).
De gzip bewaart de volledige historische rij en de noodzakelijke oorspronkelijke ouderrijen,
het snapshot, aandeel, onderneming en notering; geen veld van het runrecord is aangepast.

Gewijzigde bestanden: `analytics/sensitivity.py`, `application/rapport_schema.py`,
`tests/test_sensitivity.py`, `tests/test_sensitivity_integration.py`,
`tests/fixtures/ahold-raster-invoer.json`, `tests/fixtures/ahold-voorpagina-v6.json.gz`,
het herkomstdocument, `scripts/verify-ahold-keten-live.sh` en dit verslag.

Uitvoering van deze herstelronde:

- Historische `voorpagina`-acceptatie: exit 0, 139,2 s, werkboom bij begin/einde schoon op
  `bf8241a`; `artifacts/r3956-v6-console.log`. De database bevatte een daadwerkelijk door
  v6 opgeslagen run voordat de export werd gemaakt.
- `uv run --locked pytest tests/test_sensitivity.py tests/test_analytics.py tests/test_kasbrug.py -q`:
  exit 0, 95 geslaagd; `artifacts/r3956-kern.log`.
- `docker compose run --rm test pytest tests/test_sensitivity_integration.py tests/test_nieuwe_analyse_integration.py -q -p no:cacheprovider`:
  exit 0, 5 geslaagd; `artifacts/r3956-http.log`.
- `uv run --locked ruff format --check .`, `uv run --locked ruff check .`,
  `uv run --locked mypy`, `uv run --locked lint-imports`: exit 0;
  `artifacts/r3956-format.log`, `r3956-lint.log`, `r3956-typen.log`, `r3956-imports.log`.
  181 bronbestanden getypeerd, 15 importcontracten intact.
- `sh -n scripts/verify-ahold-keten-live.sh`, `sh scripts/verify-select.sh --check` en
  `git diff --check`: exit 0.
- `PROMPTMANAGER_TASK_PATH=.ai/features/.archive/gevoeligheidsraster sh scripts/verify-ahold-keten-live.sh --acceptatie`:
  exit 0, 118,2 s, warme bronbasis; `artifacts/verify-ahold-keten-live-20261129T212807Z.log`
  en `artifacts/r3956-live-console.log`. Geteste commit `aa41941`; begin- en eindcontrole
  tonen dezelfde HEAD met schone werkboom. Stappen `ouderrun`, `marge`, `verkoop`, `raster`,
  `apitoon` en `nieuweanalyse` geslaagd. `herhaal` geeft 0 verschillen. De live-PDF bevat
  25 cellen en de onafhankelijk aan de run getoetste bedragen, IRR en omslag-kₑ-status.
  `nieuweanalyse` bewijst nieuwe analyses onder v8 op zowel een later als het eigen
  snapshot van de v4-ouder, met ongewijzigde controle op die opgeslagen ouderversie.
- Na het bewaren van de exacte oorspronkelijke decimalen is de kerntest opnieuw uitgevoerd
  (95 geslaagd, 5,05 s) en de HTTP/integratieproef opnieuw uitgevoerd (5 geslaagd, 14,31 s).
  De bovengenoemde `r3956-kern.log` en `r3956-http.log` bevatten die laatste uitvoeringen.
- Het tijdelijke historische Compose-project is na export verwijderd inclusief eigen
  volumes; `artifacts/r3956-v6-cleanup.log`. De huidige acceptatieomgeving blijft beschikbaar.
- Laag 1 (`sh scripts/check.sh`) en de volledige integratiesuite blijven in deze serverlus
  servercontroles, volgens `.claude/rules/testing.md`; ze zijn hier niet als geheel gedraaid.
  De eigenaar moet de PDF nog lezen. Er zijn geen resterende codebevindingen uit #3956.

Actuele proefrun: [Ahold-raster, open Rapport](http://pm36-wt274-f519ce.localhost:8505/aandelen/399ae9cd-07c4-4606-a3fa-f058cf1d66ef#analyse/07787143-f4b7-46fb-80cf-85f5a801e0b4).
Middencel 3,8% / VERKOPEN; buitencel (+1 pp, ×1,2) 22,8% / KOPEN, Basis-FCFE J1
€2,59 mrd. Verkoop €33,91 (P/FCFE 14,0×), economisch €55,92.

## Herstel R2-F1 — Ahold-rasterproef

Alleen `scripts/verify-ahold-keten-live.sh`, stap `raster`, en dit verslag gewijzigd.
Geen productcode, spec of opgeslagen run gewijzigd.

- Resultaten 1 en 4: de vijf cellen tussen de opgeslagen marge-aslabels −1,0 en −0,5 pp
  worden als volledige rij in kolomvolgorde getoetst. Per cel komt de verwachte zone/IRR
  of status uit de opgeslagen uitvoer. Bij ontbrekende zone wordt de verwijzing uit de
  cel gevolgd naar de opgeslagen status en reden op dezelfde rasterpagina.
- Resultaten 2 en 4: één volledige PDF-tekstregel moet zowel het opgeslagen aantal
  procentpunten als de opgeslagen scenariorol bevatten: hier `+10,78 pp op Positief`.
- De onafhankelijke controles op Basis-FCFE voor alle vijf marges, verkoop/economische
  waarde, gewogen IRR en omslag-kₑ zijn behouden en slagen in de originele PDF.

Uitvoering: `python3 artifacts/r2-f1-proef.py`, exit 0;
log `artifacts/r2-f1-proef.log`. Deze proef voert de exacte ingebedde `PYRASTER`-controle
uit het gewijzigde shellscript uit tegen drie tekstvarianten:

| PDF-tekst | Uitkomst |
|---|---|
| Origineel, 25 cellen | Exit 0, `RASTER GETOETST` |
| Alleen de vijf statuslabels uit rij −1,0 pp verwijderd | Exit 1, afwijzing rasterrij |
| Alleen `op Positief` verwijderd, aantal pp behouden | Exit 1, afwijzing omslaggewichtregel |

De oude review-PDF-tekst was niet beschikbaar in de gebonden worktree. Daarom is de
HTTP-PDF van de bestaande acceptatierun `16853188-c359-4632-95b3-a58d82963f85` gelezen
(HTTP 200, application/pdf), zonder de live-keten opnieuw te draaien.
De proef vergelijkt de volledige opgeslagen uitvoer exact, met Decimal, met die van
reviewrun `07787143-f4b7-46fb-80cf-85f5a801e0b4` uit
`artifacts/verify-ahold-keten-live-20261129T212807Z.log`: gelijk.
PDF en tekst: `artifacts/r2-f1-raster.pdf` en `artifacts/r2-f1-raster.txt`;
de afzonderlijke tekstvarianten staan naast het proeflog.

`sh -n scripts/verify-ahold-keten-live.sh`, `sh scripts/verify-select.sh --check`
en `git diff --check`: alle exit 0; logs `artifacts/r2-f1-shell.log`,
`artifacts/r2-f1-selector.log` en `artifacts/r2-f1-diff.log`.
Laag 1 en de volledige integratiesuite blijven servercontroles in deze lus.
Geen open punt binnen R2-F1; de volledige live-keten is hier niet opnieuw uitgevoerd.

<!-- promptmanager-loop-run-trace run=243 -->
## Runspoor looprun #243

Dit runspoor vat het opgeslagen bewijs van looprun #243 in PromptManager samen. Het detailbewijs staat bij die run in PromptManager, met het runnummer als sleutel, voor zover bewaard en toegankelijk. Het spoor bevat geen controlelogs, prompts of streamuitvoer, bevat geen nieuw AI-oordeel en beoordeelt of wijzigt eerdere tekst in dit verslag niet.

### Run

- Runnummer: 243
- Keten: `Implementation loop`
- Branch: `delivery/run-243-gevoeligheidsraster` (bronbranch `main`)
- Gecontroleerde versie van de geaccepteerde release: inhoud `111cff0d7e24`, spec `a83d0d284c19`

### Release

- Releasecommit: `3e6c8c185617`
- Mergecommit: `a8f0659506b4`
- Gedeployde commit: `a8f0659506b4`
- Back-upverwijzing: `[pad weggelaten] (hostpad van de Docker Engine)`
- Eerdere releases, afwijzingen en terugdraaiingen in deze run: geen

### Controles

- Opdracht `sh scripts/check.sh`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `c33a7fe90925`, spec `5edab44d2f54`
- Opdracht `docker compose run --build --rm test`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `c33a7fe90925`, spec `5edab44d2f54`
- Eerdere controlerondes: 4

### Reviews

- Reviewronde 1: rol `Loop: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel FAIL, score 5, gecontroleerde versie inhoud `3097e295edf6`, spec `491112b68d0f`, bevindingen: 5
  - hoog: Bij de Ahold-EV/EBITDA-variant waarin Negatief en Tegenvaller hetzelfde negatieve kasstroompad volgen, meldt de code een omslag van +0,26445 pp op Negatief terwijl +0,22038 pp op Tegenvaller al volstaat voor dezelfde zonewisseling, in strijd met de kleinste verschuiving uit Resultaat 2.
  - hoog: Bij de Ahold-P/FCFE-run met uitgeschakelde houdgrens toont de middencel alleen ‘niet van toepassing’, hoewel de opgeslagen IRR bruikbaar is en Resultaten 1 en 4 vereisen dat de cel 3,8% toont.
  - hoog: De bestaande Ahold-ketenstap 'nieuweanalyse' faalt bij het aanmaken van een analyse op een nieuw snapshot doordat de assertie rekenversie 7 verwacht en de API de door de spec vereiste rekenversie 8 retourneert.
  - hoog: De voorgeschreven PDF-proef controleert Basis-FCFE en de verkoopvergelijking tegen teksten uit dezelfde rapportadapter, waardoor bijvoorbeeld een verwisseling van de opgeslagen Ahold-verkoopwaarde van €33,91 en economische waarde van €55,92 de proef zou doorstaan.
  - middel: De historische v6-run uit 'voorpagina' ontbreekt in de aangeleverde acceptatieomgeving, waardoor de proef de CLI-weigering en PDF alleen controleert op een als v6 gemarkeerde v8-run.
  - Tegelijk met de controles (item #3954): controles green in 92 s, review in 271 s
- Reviewronde 2: rol `Loop: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel FAIL, score 8, gecontroleerde versie inhoud `1141b3839494`, spec `5edab44d2f54`, bevindingen: 1
  - hoog: De aangepaste Ahold-acceptatie meldt voor P/FCFE-run 07787143-f4b7-46fb-80cf-85f5a801e0b4 ook ‘RASTER GETOETST’ als alle vijf statuslabels in rij −1,0 pp of de doelrol ‘op Positief’ ontbreken, terwijl de vorige proef beide weglatingen afwees en Resultaten 1, 2 en 4 deze informatie vereisen.
  - Tegelijk met de controles (item #3963): controles green in 105 s, review in 187 s
- Reviewronde 3: rol `Loop: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel PASS, score 10, gecontroleerde versie inhoud `c33a7fe90925`, spec `5edab44d2f54`, bevindingen: geen bevindingen
  - Tegelijk met de controles (item #3970): controles green in 98 s, review in 51 s
- Reviewronde 4: rol `Loop: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel PASS, score 9, gecontroleerde versie inhoud `111cff0d7e24`, spec `a83d0d284c19`, bevindingen: 1
  - laag: Het acceptatielog voor Ahold-run 32c321b3-ffe7-4a0e-bd9c-d89fec46d6fb vermeldt bij de run-URL nog ‘klik Rapport’, terwijl de knop en de geaccepteerde eigenaarstest beide ‘Rapport maken’ gebruiken.

### Acceptatieproeven

- Versie `84e90d001473`: AFKEUREN
  - P1-F1: Expected: De run biedt Rapport om de voorbereide PDF te openen. Observed: De run toont alleen Rapport maken. Evidence: Playwright vond op Analyse nr. 6 één zichtbare rapportactie met het label Rapport maken. De rapportlijst gaf HTTP 200.
- Versie `3e6c8c185617`: AKKOORD

### Eigenaarsbesluiten

- 2026-11-29 22:53:12: release geaccepteerd, archiveren gekozen

Onveilig detail, zoals een geheime waarde of een absoluut lokaal pad, is weggelaten.
