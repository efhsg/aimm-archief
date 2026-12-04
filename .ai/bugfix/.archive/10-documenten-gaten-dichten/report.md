# Documenten: één antwoord, en een knop die echt iets anders probeert

**Status:** open
**Vastgelegd:** 4 december 2026 (Erwin, beoordeling van het periodenraster uit bugfix 09)
**Herkomst:** code op `main` na run 317 (bugfix 09), alleen gelezen; geldt voor elk aandeel.
**Git-basis bij onderzoek:** `4359cf6`
**Specreview:** 293 review_1 verwerkt (R1-01 tot en met R1-09)
**Besluiten Erwin, 4 december 2026:** het raster gebruikt de tekens van Dekking op Overzicht; na de UI-review
de actualiteit bovenaan en de knop bij het gat; daarna vereenvoudigd tot één antwoordblok, raster en
overige documenten; Alle cijfers opnieuw lezen blijft tot een leesversie het automatisch doet (eigen item).
Welke begrippen op een document wachten, toont Bevestiging later (eigen item).
**Ontwerp:** [design.md](design.md); [Schermen en huisstijl](../../../../.claude/rules/ui.md); vorige stap:
[bugfix 09](../09-documenten-taakgericht/report.md)

Doel: Erwin ziet in één blok of zijn documenten actueel genoeg zijn voor een advies, wat ontbreekt en
waarom, met één knop die echt iets anders probeert. Daaronder het raster om een bron te openen.
Vereiste kwaliteit: alleen opgeslagen waarden en bestaande mechanismen.

## Symptoom

Bij ASML staan jaarverslag 2022 en 2023 en de kwartalen 2026-Q2 en 2026-Q3 als `ontbreekt`, met als oorzaak
"www.sec.gov weigerde de toegang".

1. **De knop lost het gat niet op.** Een nieuwe zoekrun vraagt het model zonder de adressen die vorige keer
   weigerden. Het model noemt dan meestal dezelfde adressen opnieuw, en die weigeren opnieuw.
2. **De pagina zegt niet of Erwin verder kan.** Het advies weigert als de documenten niet actueel zijn;
   Documenten toont dat nergens.
3. **Te veel en in een eigen taal.** De antwoordzin, het raster en de oorzaakregel noemen dezelfde perioden.
   Het raster gebruikt eigen vlakken, iconen en breedtes naast de tekens van Dekking op Overzicht, scrollt op
   375 px (2026 valt weg), en "–" betekent er "niet gevraagd" waar het in Dekking "telt niet" is. Rapporten
   zoeken staat in de kop, ver van het gat. Vóór de eerste zoekrun lijkt een leeg raster in orde.

## Oorzaak

1. `run_report_search` bouwt `ReportSearchRequest(security.company_name, security.isin, search.periods)`
   zonder `excluded_urls` (`backend/src/aimm/application/use_cases.py:1240`). Het veld en de modelvraag
   bestaan al (`contracts.py`, `adapters/report_prompt.py:61`), maar niemand vult ze.
2. `document_actualiteit` (`backend/src/aimm/evidence/api.py`, `actualiteit()` in `actualiteit.py`) bestaat en
   blokkeert het advies (`analysis_decisions.py:56-62`), maar geen route levert het aan het scherm.
3. Bugfix 09 maakte een eigen raster (`.period-grid`, `min-width: 104px`, `globals.css:1581-1621`; badge
   `ontbreekt` in de cel, `security-documents.tsx:971`) naast `MARKS`, `MarkSign`
   (`dossier-overview.tsx:534-550`) en `.mark` (`globals.css:1418-1443`), en zette de lijst van ontbrekende
   perioden in antwoordzin, raster en oorzaakregel.

## Gewenst gedrag

Volgens [design.md](design.md):

1. **Uitsluiten wat de vorige keer overgeslagen werd.** Een nieuwe zoekrun geeft het model als
   `excluded_urls` de adressen die de direct vorige zoekrun van dit aandeel `overgeslagen` heeft, behalve
   die met een reden "periode … is niet gevraagd". AIMM slaat geen kandidaat zelf over omdat hij in die lijst
   staat: noemt het model zo'n adres toch, dan haalt AIMM het gewoon op. Zo probeert de volgende klik een
   herstelde bron (zoals `www.sec.gov` na de User-Agent-fix) weer. Eigenaar: Application
   (`run_report_search`); Evidence levert de adressen (`running_report_search` geeft ook de overgeslagen
   adressen van de zoekrun daarvóór). Geen migratie, geen nieuwe importgrens.
2. **Actualiteit (API).** `GET /api/v1/securities/{id}/report-searches/actualiteit` geeft
   `document_actualiteit` met peildatum vandaag: `status` (`actueel`, `verouderd`, `onbekend`), `reason`,
   `period` (een `ReportPeriodResponse` of leeg) en `missing` (labels). Eigenaar: Evidence (bestaat, zonder
   netwerk); Application voegt alleen de route toe; frontendtypen via `sh scripts/api-types.sh`.
3. **Antwoordblok.** Bovenaan de kaart Documenten (kop met alleen **Document toevoegen**, secundair) staat
   één blok met de vaste zinnen uit design.md, in deze volgorde:
   - de actualiteit: `actueel` "Actueel tot {label}."; `verouderd` badge `verouderd` en "Niet actueel voor
     een advies: {labels} ontbreekt." (meervoud "ontbreken"); `onbekend` "Actualiteit onbekend: nog geen
     periode gedekt." of "Actualiteit onbekend: geen periode verwacht in de laatste twaalf maanden.";
   - de overige open perioden (uit `open-periods`, zonder die van de actualiteit): "Ook {labels}
     ontbreken." na `verouderd`, anders "{labels} ontbreken." (enkelvoud bij één);
   - de oorzaak: bij één oorzaak voor alle open perioden "{oorzaak}."; bij meer "{oorzaak} ({labels})." per
     oorzaak. De vertaling van `HTTP <n>` en "niet gevonden" en "document ingetrokken" blijven zoals in 09.
     Een mislukte zoekrun: "Rapporten zoeken mislukt: {reden}.";
   - het gebruik: "Bron voor {w} waarnemingen in Bevestiging en voor de tekst van analyse en advies.", met
     "{w} waarnemingen in Bevestiging" als link naar `#bevestiging`; w is de som van `figures.accepted` van
     de actieve documenten (enkelvoud bij 1). Bij w = 0 of zonder figure-run: "Bron voor de tekst van
     analyse en advies." Geen nieuw API-veld;
   - **Opnieuw zoeken** (primair, de bestaande zoekrun met bevestiging en voortgang) als er een open periode
     of een mislukte zoekrun is; anders **Rapporten zoeken** (secundair).
   Zonder zoekrun bevat het blok alleen "Nog niet naar rapporten gezocht." en **Rapporten zoeken** (primair);
   dan is er geen raster en staan documenten bij Overige documenten. Een mislukte figure-run of extractie
   staat zoals in 09 als regel met **Opnieuw lezen** of **Opnieuw uitlezen** onder het blok.
4. **Raster met de tekens van Dekking.** `MARKS` en `MarkSign` verhuizen naar `ui.tsx`; Dekking blijft er
   gelijk uitzien. Het raster gebruikt `.mark` en de tabelopmaak van Dekking (`.coverage`), met de laatste
   vijf jaren met een gevraagde of gedekte periode; een document met een periode buiten die jaren staat bij
   Overige documenten. Cellen: ✓ (document; knop van minstens 32 × 32 px die de lezer opent), "!"
   (uitzondering, err-kleuren, ook een knop), "…" (bezig, info-kleuren, ook een knop), ✕ (ontbreekt,
   err-kleuren), leeg (niet gevraagd). Elke cel heeft een toegankelijke naam met soort, periode en
   toestand. Geen legenda; een cel met "!" of "…" krijgt daarom een `title` met de uitzondering in gewone
   taal ("{Soort} {label}: cijfers lezen mislukt", "…: uitlezen mislukt", "…: geen tekst", "…: extractie
   bezig", "…: wordt gelezen"), en de regel onder het antwoordblok noemt dezelfde soort en periode. `.period-grid` vervalt; op 375 px scrollen pagina en raster niet.
5. **Weg van de pagina.** De antwoordzin van 09, de aparte oorzaakregels voor open perioden en de legenda.
   **Alle cijfers opnieuw lezen** blijft als secundaire knop onderaan de kaart: na een release die de leescode
   wijzigt zonder nieuwe catalogusversie leest alleen die knop alle documenten opnieuw. Overige documenten,
   de lezer en Zoeken in documenten blijven zoals in 09. Te doen krijgt de open perioden zoals in 09.
6. **Wat Erwin ziet.** Na de release opent Erwin ASML → Documenten op aimm-dev:
   - bovenaan de actualiteit voor een advies (actueel tot een periode, of `verouderd` met wat ontbreekt),
     daarna de andere ontbrekende perioden, de oorzaak in één zin en **Opnieuw zoeken**;
   - daaronder het raster 2022–2026 in de tekens van Dekking (✓ en ✕), ook op zijn telefoon in één beeld;
   - in het antwoordblok waarvoor de documenten dienen: hoeveel waarnemingen ze aan Bevestiging leveren
     (link) en dat analyse en advies hun tekst lezen;
   - Overige documenten (Betas.html, file.pdf), onderaan Alle cijfers opnieuw lezen, en de ingeklapte
     zoekfunctie;
   - na een klik op Opnieuw zoeken een ✓ waar het model een andere bron vond, of hetzelfde blok als het geen
     andere vond. Dat de vorige adressen niet opnieuw zijn gevraagd, bewijst de ketenstap, niet het scherm.

## Acceptatie

- Pure test in `backend/tests/test_rapporten_zoeken.py` van de selectie van `excluded_urls`. Normaal geval:
  de `overgeslagen` adressen van de vorige zoekrun worden uitgesloten. Faalgeval: een adres dat de vorige
  zoekrun `toegevoegd` heeft, dat alleen een oudere zoekrun oversloeg, of met reden "periode … is niet
  gevraagd", wordt niet uitgesloten.
- `sh scripts/check.sh` slaagt.
- `sh scripts/verify-ahold-keten-live.sh --acceptatie` draait de stap `documententaak`; de tabelregel krijgt
  map `10-documenten-gaten-dichten` erbij. Na de bestaande zoekrun start de stap een tweede met een vaste
  vinder die controleert dat `request.excluded_urls` precies het `http://`-adres van de eerste bevat, en
  geen kandidaat noemt. De stap controleert via de API: de tweede zoekrun is `gereed`; de overgeslagen
  periode is nog open met de kandidaat van de eerste zoekrun; `report-searches/actualiteit` geeft een
  `status` uit `actueel`, `verouderd` of `onbekend`. Hij drukt de actualiteit en het aantal jaren in het
  raster af.
  Erwin opent Ahold → Documenten in de acceptatieomgeving op 375 en 1280 px. Bovenaan ziet hij de afgedrukte
  actualiteit, de overgeslagen periode met "geen https-adres" en Opnieuw zoeken; in het raster een ✕ bij die
  periode in de tekens van Dekking. Op 375 px scrollen pagina en raster niet horizontaal.

## Buiten deze opdracht

- Op Bevestiging per begrip met aandacht tonen op welk document het wacht (eigen item in de todo).
- De HTTP 403 van `www.sec.gov` zelf (andere sessie).
- Een ander soort document tonen per vinkje (persbericht of jaarverslag); dat staat in de lezer.

## Reparatie

**Ronde 1 (bouw).**

- **Oorzaak 1, uitsluiten.** `run_report_search` gaf `excluded_urls` niet mee. Nu geeft
  `Evidence.running_report_search` als derde element `skipped_urls(report_searches, run_id)`. Dat is een
  pure functie in `evidence/api.py`: de `overgeslagen` adressen van de zoekrun direct vóór deze, in
  startvolgorde, zonder die met reden "periode … is niet gevraagd" en zonder dubbele. `run_report_search`
  zet die in `ReportSearchRequest`. Een kandidaat uit die lijst haalt AIMM gewoon op; er is geen nieuwe
  weigerregel, geen migratie en geen nieuwe importgrens.
- **Oorzaak 2, actualiteit.** Nieuwe route `GET …/report-searches/actualiteit`
  (`DocumentActualiteitResponse`: `status`, `reason`, `period`, `missing`) via de use-case
  `document_actualiteit`, met peildatum `date.today()`. Frontendtypen zijn opnieuw gegenereerd met
  `sh scripts/api-types.sh`, met `getDocumentActualiteit` in `api-client.ts`.
- **Oorzaak 3, scherm.** `MARKS` en `MarkSign` staan nu in `ui.tsx`, aangevuld met ✕ (`missing`), "!"
  (`error`) en "…" (`busy`). `MarkSign` neemt een eigen verborgen tekst. Dekking toont alleen de tekens
  ✓ ? – en ziet er hetzelfde uit. `security-documents.tsx` heeft nu:
  - een kop met alleen Document toevoegen;
  - het antwoordblok met actualiteit, andere open perioden, oorzaak, mislukte zoekrun, gebruik (som van
    `figures.accepted`, link naar `#bevestiging`) en de knop;
  - de uitzonderingsregels, beginnend met soort en periode;
  - het raster als `table coverage` met de laatste vijf jaren met een gevraagde of gedekte periode;
    cellen als `.mark` met naam en `title`;
  - Overige documenten;
  - een voet met alleen Alle cijfers opnieuw lezen.

  Zonder zoekrun is er geen raster en staan documenten bij Overige documenten. De antwoordzin van 09,
  de oorzaakregels van de open perioden, de legenda, `.period-grid`, `.period-box`, `.period-doc` en
  `CheckIcon` zijn weg. Te doen is ongewijzigd.
- **Eigen keuze.** Tijdens een zoekrun staat de voortgang op de plek van de knop, maar
  **Opnieuw zoeken** blijft eronder staan, met bevestiging. Zonder die knop is een zoekrun die na het
  wegvallen van het API-proces op `bezig` bleef staan niet meer te vervangen (gedrag uit 09).
- **Ketenstap.** `documententaak` heeft nu map `10-documenten-gaten-dichten`. Na de eerste zoekrun
  start de stap een tweede met `TweedeVinder`. Die eist dat `excluded_urls == (http-adres van de
  eerste,)` en noemt geen kandidaat. Daarna controleert de stap via de API:
  - de tweede zoekrun is `gereed` en zonder kandidaten;
  - de periode is nog open met de kandidaat van de eerste zoekrun;
  - `actualiteit.status` is `actueel`, `verouderd` of `onbekend`.

  De stap drukt `ACTUALITEIT …` en `RASTER n jaren` af.
- **Bewijzende test.** `test_de_volgende_zoekrun_sluit_alleen_de_overgeslagen_adressen_van_de_vorige_uit`
  in `backend/tests/test_rapporten_zoeken.py`.
  - Normaal geval: het `overgeslagen` adres van de vorige zoekrun wordt uitgesloten.
  - Faalgeval: een adres dat de vorige zoekrun `toegevoegd` heeft, een adres met "periode … is niet
    gevraagd" en een adres dat alleen een oudere zoekrun oversloeg, worden niet uitgesloten. Zonder
    vorige zoekrun is de lijst leeg.
- **Gedraaid.**
  - Backend: `ruff format`, `ruff check`, `mypy` en `lint-imports` slagen.
  - Frontend: `tsc --noEmit` en `eslint` op de gewijzigde bestanden slagen.
  - `sh -n` op het ketenscript slaagt.
  - Tests heb ik niet gedraaid; dat doen de servercontroles.

**Ronde 2 (herstel).**

- **Rode controle `verify-invoerbehoud.sh` en R1-F1.** Geschonden regel: een fout raakt alleen het
  onderdeel waar hij zit. De fixture in `scripts/invoerbehoud.mjs` kent `…/actualiteit` niet en geeft
  404. Ronde 1 laadde de actualiteit in dezelfde `Promise.all` als documenten en open perioden. Daardoor
  ging de hele lijst op fout, stopte de poll op het bezige document en kwam de verwachte 401 nooit. De
  actualiteit laadt nu in een eigen effect (`ActualiteitState`, op `securityId` en `reload`). Bij een 401
  vergrendelt de pagina; bij een andere fout toont het blok alleen "Actualiteit lezen mislukt: {reden}".
  Lijst, lezer, raster en knop blijven staan. Zonder actualiteit krijgen de open perioden geen "Ook".
- **R1-F2.** Geschonden regel: de proef moet de eerste zoekrun als `gereed` bewijzen. `documententaak`
  eist nu uit de uitkomst van de eerste `run_report_search` dat die zoekrun `gereed` is met precies één
  kandidaat: het `http://`-adres, de periode, `overgeslagen` en "geen https-adres". Daarna volgt de
  tweede zoekrun.
- **R1-F4.** De uitzonderingsregel noemt soort en periode nu via `cellName`, met dezelfde
  `periodName` als de celtitel. Een Q4-bericht voor boekjaar 2025 heet in cel en regel dus allebei
  "Jaarverslag 2025". Te doen en de lezer houden `documentName`.
- **R1-F5.** Een leeg vakje heeft nu als verborgen tekst "{Jaarverslag {jaar} | Kwartaalbericht
  {jaar}-Q{n}} niet gevraagd" (`slotName`).
- **R1-F3, niet gewijzigd: conflict voor de eigenaar.**
  - Het rapport (Gewenst gedrag 3) wil **Opnieuw zoeken** "met bevestiging en voortgang". De
    bevestiging bestaat alleen om een lopende zoekrun te vervangen.
  - design.md wil dat de voortgang tijdens een zoekrun de plaats van de knop inneemt.
  - Haal ik de knop tijdens een zoekrun weg, dan is een zoekrun die na het wegvallen van het
    API-proces op `bezig` bleef staan niet meer te vervangen. Dat kon in 09 wel.
  - Eenvoudigste regel die beide doelen dient: de voortgang staat op de plek van de knop, en
    **Opnieuw zoeken** blijft eronder staan met de bestaande bevestiging. Zo staat het nu.
- **Bewijs.** Voor R1-F1 is de bestaande proef `scripts/invoerbehoud.mjs` het bewijs: met de 404 op
  `actualiteit` faalde die. De pure test uit ronde 1 blijft ongewijzigd. Gedraaid: `tsc --noEmit` en
  `eslint` op `security-documents.tsx` slagen, en `sh -n` op het ketenscript slaagt. Tests heb ik niet
  gedraaid.

**Ronde 3 (herstel).**

- **R2-F1.** Geschonden regel ([ui.md](../../../../.claude/rules/ui.md), Toestanden): een fout staat als
  `alert` binnen het onderdeel, met **Opnieuw proberen**. Ronde 2 toonde bij een fout van alleen de route
  `actualiteit` de melding zonder actie; die route werd pas weer gelezen na een andere verversing.
- **Wijziging.** De melding is nu een `alert` met "Actualiteit lezen mislukt: {reden}" en een knop
  **Opnieuw proberen**. De knop zet de actualiteit op laden en verhoogt `reload`. Dat is hetzelfde
  mechanisme als **Opnieuw proberen** bij een fout in de lijst. Het effect van de actualiteit hangt al
  aan `reload`, dus de route wordt opnieuw gelezen; lijst en open perioden verversen mee.
- **Bewijs.** Geen nieuwe test: presentatie valt buiten de essentiële tests (testing.md). `tsc --noEmit`
  en `eslint` op `security-documents.tsx` slagen. Tests heb ik niet gedraaid.

**Ronde 4 (herstel).**

- **R3-F1.** Geschonden regel ([ui.md](../../../../.claude/rules/ui.md), Toestanden): een fout staat binnen
  alleen het onderdeel; dus herstelt **Opnieuw proberen** alleen dat onderdeel. In ronde 3 verhoogde de knop
  bij de actualiteit de gedeelde `reload`. Daardoor laadden ook documenten en open perioden opnieuw, en een
  fout daarin zette de hele lijst op `error`.
- **Wijziging.** Een eigen teller `actualiteitRetry` staat nu in de afhankelijkheden van het
  actualiteitseffect, naast `securityId` en `reload`. De knop zet de actualiteit op laden en verhoogt alleen
  die teller. Lijst, open perioden, raster en lezer worden niet opnieuw gelezen. Andere verversingen
  (`reload`) lezen de actualiteit nog steeds mee.
- **Bewijs.** Geen nieuwe test: presentatie valt buiten de essentiële tests (testing.md). `tsc --noEmit`
  en `eslint` op `security-documents.tsx` slagen. Tests heb ik niet gedraaid.

<!-- promptmanager-loop-run-trace run=318 -->
### Runspoor looprun #318

Dit runspoor vat het opgeslagen bewijs van looprun #318 in PromptManager samen. Het detailbewijs staat bij die run in PromptManager, met het runnummer als sleutel, voor zover bewaard en toegankelijk. Het spoor bevat geen controlelogs, prompts of streamuitvoer, bevat geen nieuw AI-oordeel en beoordeelt of wijzigt eerdere tekst in dit verslag niet.

#### Run

- Runnummer: 318
- Keten: `Bugfixlus`
- Branch: `delivery/run-318-10-documenten-gaten-dichten` (bronbranch `main`)
- Gecontroleerde versie van de geaccepteerde release: inhoud `24c45ef10aec`, spec `afbbce86aa87`

#### Release

- Releasecommit: `1e3ad6faa96d`
- Mergecommit: `6405e3340294`
- Gedeployde commit: `6405e3340294`
- Back-upverwijzing: `[pad weggelaten] (hostpad van de Docker Engine)`
- Eerdere releases, afwijzingen en terugdraaiingen in deze run: geen

#### Controles

- Testdienst gedraaid: `sh scripts/check.sh`, `sh scripts/verify-invoerbehoud.sh`
- Testdienst hergebruikt van item #5858 (basis `3c7f3954ee6a`): `tests/test_aanbevelingsopdracht_integration.py`, `tests/test_boekjaren_integration.py`, `tests/test_document_delete_integration.py`, `tests/test_document_text_integration.py`, `tests/test_document_url_integration.py`, `tests/test_document_volledig_verwijderen_integration.py`, `tests/test_documentcijfers_integration.py`, `tests/test_documents_integration.py`, `tests/test_eerste_analyse_integration.py`, `tests/test_esef_import_integration.py`, `tests/test_esef_leidend_integration.py`, `tests/test_evidence_integration.py`, `tests/test_identity_integration.py`, `tests/test_import_http_integration.py`, `tests/test_keuze_snapshot_integration.py`, `tests/test_market_integration.py`, `tests/test_marktgegevens_integration.py`, `tests/test_marktinvoer_integration.py`, `tests/test_nieuwe_analyse_integration.py`, `tests/test_reporting_identity_integration.py`, `tests/test_runopslag_integration.py`, `tests/test_security_delete_integration.py`, `tests/test_seed_integration.py`, `tests/test_snapshot_analyse_verwijderen_integration.py`, `tests/test_snapshot_http_integration.py`, `tests/test_waarneming_integration.py`
- Opdracht `sh scripts/check.sh 3c7f3954ee6add909fb6b94c4de41a5aca6be01e`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `24c45ef10aec`, spec `afbbce86aa87`
- Opdracht `sh scripts/verify-invoerbehoud.sh`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `24c45ef10aec`, spec `afbbce86aa87`
- Eerdere controlerondes: 3

#### Reviews

- Reviewronde 1: rol `Bugfix: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel FAIL, score 6, gecontroleerde versie inhoud `becff43346de`, spec `afbbce86aa87`, bevindingen: 5
  - hoog: Bij een fout in alleen de nieuwe actualiteitsroute zet de gezamenlijke 'Promise.all' de hele documentenlijst op fout, waardoor zelfs zonder eerdere zoekrun succesvol geladen documenten, de geopende lezer en Rapporten zoeken verdwijnen terwijl alleen de actualiteitsregel onbeschikbaar hoort te zijn.
  - hoog: De Ahold-proef controleerde vóór de reparatie dat de eerste zoekrun 'gereed' was, maar leest nu alleen de status van de tweede run, waardoor de proef kan slagen als de eerste run na het opslaan van de overgeslagen kandidaat als 'mislukt' eindigt.
  - middel: Tijdens een lopende zoekrun toont het antwoordblok zowel de voortgang als een primaire knop Opnieuw zoeken, terwijl het ontwerp vraagt dat de voortgang op dat moment de plaats van de knop inneemt.
  - middel: Bij een mislukt Q4-bericht dat het boekjaar 2025 dekt, noemt de celtitel het toegestane document ‘Jaarverslag 2025’ en noemt de herstelregel het ‘Kwartaalbericht 2025’, terwijl beide dezelfde soort en periode moeten noemen om de herstelactie aan de cel te koppelen.
  - middel: Een leeg vakje heeft als verborgen tekst alleen ‘niet gevraagd’, waardoor de toegankelijke celnaam de vereiste soort en periode mist, bijvoorbeeld ‘Kwartaalbericht 2026-Q4 niet gevraagd’.
  - Tegelijk met de controles (item #5844): controles red in 76 s, review in 160 s
- Reviewronde 2: rol `Bugfix: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel FAIL, score 8, gecontroleerde versie inhoud `5814ca8ee7df`, spec `afbbce86aa87`, bevindingen: 2
  - hoog: Na een tijdelijke fout van alleen de actualiteitsroute bij een aandeel met een afgeronde zoekrun toont het herstel een melding zonder eigen actie ‘Opnieuw proberen’, waardoor de gebruiker de actualiteit voor advies pas terugkrijgt na een paginaverversing of een andere actie die de lijst herlaadt, t…
  - middel: Bij een zoekrun die na het wegvallen van het API-proces op 'bezig' blijft staan, toont het blok naast de voortgang nog ‘Opnieuw zoeken’, omdat de in 'report.md:74-75' vereiste bestaande bevestiging alleen via die knop bereikbaar is, terwijl 'design.md:45' de voortgang tijdens diezelfde run op de pl…
  - Tegelijk met de controles (item #5851): controles green in 44 s, review in 93 s
- Reviewronde 3: rol `Bugfix: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel FAIL, score 8, gecontroleerde versie inhoud `ca3c920e83bb`, spec `afbbce86aa87`, bevindingen: 1
  - hoog: Bij een afgeronde zoekrun hoort ‘Opnieuw proberen’ na een actualiteitsfout alleen die regel te herstellen, maar de knop verhoogt de gedeelde 'reload', waardoor een tijdelijke fout bij het ongevraagd herladen van documenten of open perioden 'list' op 'error' zet en het raster, de geopende lezer en z…
  - Tegelijk met de controles (item #5858): controles green in 47 s, review in 51 s
- Reviewronde 4: rol `Bugfix: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel PASS, score 10, gecontroleerde versie inhoud `24c45ef10aec`, spec `afbbce86aa87`, bevindingen: geen bevindingen
  - Tegelijk met de controles (item #5865): controles green in 49 s, review in 39 s

#### Acceptatieproeven

- Versie `1e3ad6faa96d`: AKKOORD

#### Eigenaarsbesluiten

- 2026-12-04 21:21:34: release geaccepteerd

Onveilig detail, zoals een geheime waarde of een absoluut lokaal pad, is weggelaten.
