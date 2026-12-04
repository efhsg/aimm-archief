# Documenten zegt niet wat er ontbreekt en wat Erwin kan doen

**Status:** open
**Vastgelegd:** 4 december 2026 (Erwin, ASML op aimm-dev: "de pagina Documenten is erg onduidelijk")
**Herkomst:** aimm-dev alleen gelezen (documenten, zoekrun en figure-runs van ASML,
`00ec33a7-cf54-4a01-9658-0bc0328edebf`); code op `main`. Geldt voor elk aandeel.
**Git-basis bij onderzoek:** `2b7be13`
**Besluiten:** specreview 293 review_1 verwerkt. Erwin, 4 december 2026: open perioden komen uit alle
zoekruns (R1-03); de primaire knop is Rapporten zoeken (R1-04); het scherm wordt een periodenraster in
plaats van een documenttabel. Run 316 gestopt na zeven herstelrondes aan de live zoekrun in de proef;
de ketenstap draait nu op de basis, zonder live zoekrun.
**Ontwerp:** [design.md](design.md); [Schermen en huisstijl](../../../../.claude/rules/ui.md)

Doel: Erwin ziet op Documenten in één blik welke perioden gedekt zijn, wat ontbreekt en waarom, en welke
knop het oplost. Vereiste kwaliteit: alleen opgeslagen waarden, geen tweede route naast de bestaande zoekrun,
figure-run en extractie.

## Symptoom

Bevestiging van ASML meldt 6 begrippen met "aandacht nodig". Documenten toont niet waarom. Op aimm-dev:

- 10 documenten in kaarten, op toevoegmoment, zonder periode. 8 komen uit één zoekrun; 2 zijn statistiek.
- De zoekrun van 4 december 01:57 (Codex, `gpt-6.1-sol`) vroeg 12 perioden. 8 kandidaten zijn toegevoegd.
  4 zijn overgeslagen met "HTTP 403": 2026-Q3, 2026-Q2, 2023 en 2022, alle van `www.sec.gov`. Dat staat
  als volledige URL in een lijst van 12 regels; de jaarverslagen staan op regel 11 en 12.
- Elke kaart heeft de groene badge "extractie gereed". Vijf kwartaaldocumenten tonen "0 geaccepteerd,
  0 afgewezen". Het model las ze wel; het vond niets.
- De kop heeft drie gelijke knoppen: Alle cijfers opnieuw lezen, Document toevoegen en Rapporten zoeken.
  Zoeken in documenten staat er boven.
- Een mislukte figure-run ("onderbroken door een herstart", 13:54) stond als grijze tekstregel in een kaart.
  Een latere run van hetzelfde document is inmiddels `gereed`.

## Oorzaak

- `frontend/src/components/security-documents.tsx` toont elk gegeven even zwaar. Er is geen samenvatting, geen
  blok voor wat aandacht vraagt en geen ingeklapte sectie (ui.md, *Taakgericht* en *Ingeklapte secties*).
- `reportSearchLabel` en de kandidatenlijst tonen provider, model, volledige URL en de ruwe reden. Dat
  botst met ui.md, *Geen ruwe API-waarden*.
- `EXTRACTION_BADGE` geeft elke status een badge, ook `gereed`. `figuresLabel` gebruikt "geaccepteerd";
  de woordenlijst van ui.md verbiedt dat woord.
- `DocumentResponse` heeft geen periode. Alleen de laatste zoekrun koppelt een periode aan een
  `document_id`. `coverage()` in `backend/src/aimm/evidence/actualiteit.py` leidt de periode af over
  alle zoekruns, maar de API levert die niet. Ook welke gevraagde perioden nog zonder document zijn, staat
  alleen in die functie.

## Gewenst gedrag

Volgens [design.md](design.md):

1. **Periode per document (API).** `DocumentResponse.periods` is een lijst van `ReportPeriodResponse`
   (`kind`, `label`, `start`, `end`). De lijst bevat elke periode waarvoor een zoekrun van dit aandeel het
   document `toegevoegd` of `al aanwezig` vond, met een label uit de gevraagde perioden van die zoekrun.
   Dat is dezelfde selectie als `coverage()`; beide gebruiken één functie. Een ingetrokken document en
   een upload die geen zoekrun vond, krijgen een lege lijst. Eigenaar: Evidence. Application geeft het
   veld door. De frontendtypen komen uit `sh scripts/api-types.sh`; `api-client.ts` leest het veld.
   Er komt geen migratie en geen importgrens wijzigt.
2. **Open perioden (API).** `GET /api/v1/securities/{id}/report-searches/open-periods` geeft elke periode
   die een zoekrun van dit aandeel ooit vroeg en die geen actief document dekt (dezelfde selectie als
   `coverage()`), met `kind`, `label`, `start`, `end` en `candidate`: de laatste kandidaat voor dat label
   over alle zoekruns (nieuwste zoekrun, laatste in de volgorde), als `ReportCandidateResponse`, of leeg.
   Nieuwste periode-eind eerst. Eigenaar: Evidence, zonder netwerk; Application geeft het door.
3. **Kop.** Kop "Documenten" met één zin die het antwoord geeft (vaste teksten in design.md): welke
   perioden ontbreken, of dat alle gevraagde perioden een document hebben. Twee knoppen: **Rapporten
   zoeken** primair (de bestaande knop, met "Opnieuw zoeken" en de bestaande bevestiging bij een lopende
   zoekrun) en **Document toevoegen** secundair.
4. **Periodenraster.** Het beeld van de pagina vervangt de documentkaarten. Kolommen zijn boekjaren, rijen
   zijn Jaarverslag en Kwartaal 1 tot en met 4. Het raster loopt van het oudste tot het nieuwste jaar met
   een gevraagde of gedekte periode. Een vakje heeft één van vier toestanden:
   - **Document:** een vinkje dat het nieuwste actieve document met die periode in `periods` opent in de
     lezer; toegankelijke naam "{Jaarverslag | Kwartaalbericht} {label} openen".
   - **Ontbreekt:** badge `ontbreekt`, voor een open periode uit regel 2.
   - **Uitzondering:** het vinkje krijgt een badge als het document een uitzondering heeft: `mislukt`
     (extractie of laatste figure-run), `geen tekst`, `extractie bezig` of `wordt gelezen`.
   - **Niet gevraagd:** "–".
   Het scherm leest jaar en rij uit het label: "2025" is een boekjaar, "2025-Q2" kwartaal 2 van 2025.
5. **Oorzaken.** Onder het raster staat één regel per oorzaak, met de perioden of documenten erachter:
   - een open periode: "Niet opgehaald: {oorzaak}", gebundeld per oorzaak. De oorzaak komt van
     `candidate`; zonder kandidaat "niet gevonden"; is de kandidaat `toegevoegd` of `al aanwezig`,
     "document ingetrokken". Is de reden precies `HTTP <n>`, dan vertaalt het scherm haar: 401 en 403
     worden "{domein} weigerde de toegang", 404 en 410 "{domein} heeft het document niet (meer)", elke
     andere code "{domein} gaf foutcode {n}". Andere redenen komen er ongewijzigd te staan.
   - een mislukte zoekrun: "Rapporten zoeken mislukt: {reden}".
   - een mislukte figure-run of extractie: "Cijfers lezen mislukt: {reden}" of "Uitlezen mislukt:
     {reden}", met de knop **Opnieuw lezen** of **Opnieuw uitlezen** (de bestaande `startFigures` en
     `startExtraction`).
   Dezelfde punten gaan via `report()` naar Te doen, in plaats van alleen mislukte extracties.
6. **Overige documenten.** Eén regel onder de oorzaken: elk actief document zonder periode, en elk
   document dat in zijn vakje niet het nieuwste is, als link naar de lezer met zijn soort (en periode als
   die er is). Ingetrokken documenten staan hier met "ingetrokken".
7. **Lezer.** Een klik op een vinkje of een overig document opent de bestaande lezer onder het raster, over
   de volle breedte. Boven de tekst staan bestandsnaam, bron (domein als link naar de volledige URL, alleen
   bij een http(s)-adres, met het moment van ophalen), type, grootte en pagina's, de cijfers ("{a}
   waarnemingen · {r} afgewezen"; "niets gevraagd" bij een run zonder modelbeurt; "geen waarden gevonden"
   bij 0 en 0 met modelbeurt), de afgewezen waarden en de bestaande acties.
8. **Rest.** Zoeken in documenten staat ingeklapt onder het raster (titelregel "{n} documenten met
   tekst"); `Fold` verhuist van `security-analyses.tsx` naar `ui.tsx`. **Alle cijfers opnieuw lezen** is
   een secundaire knop in de voet van het raster. Tijdens een lopende zoekrun staat de bestaande voortgang
   onder de kop. Het blok Aandacht, de documenttabel, de kandidatenlijst van de zoekrun en provider en model
   komen niet op het scherm; de API houdt ze. Gegevens is volgens ui.md alleen voor aandeel en
   rapportage-identiteit. De badgetabel van ui.md krijgt `wordt gelezen` onder `badge-info`.
9. **Wat Erwin ziet.** Na de release opent Erwin ASML → Documenten op aimm-dev. Hij ziet:
   - de zin "Jaarverslagen 2022 en 2023 en kwartalen 2026-Q2 en 2026-Q3 ontbreken." met Rapporten zoeken
     als primaire knop;
   - het raster 2022–2026: vinkjes bij jaarverslag 2024 en 2025, 2024-Q4, de vier kwartalen van 2025 en
     2026-Q1; `ontbreekt` bij 2022, 2023, 2026-Q2 en 2026-Q3; de rest "–";
   - eronder "Niet opgehaald: www.sec.gov weigerde de toegang · 2022, 2023, 2026-Q2, 2026-Q3";
   - bij Overige documenten Betas.html en file.pdf (Statistiek);
   - geen URL, geen model en geen badge "extractie gereed".
   Een klik op het vinkje bij jaarverslag 2025 opent de lezer met "9 waarnemingen · 11 afgewezen". In Te
   doen staan de vier ontbrekende perioden met "Naar Documenten". De stand is die van 4 december; de
   andere sessie kan haar veranderen.

## Acceptatie

- Pure test van de periodeselectie in een nieuw `backend/tests/test_documentperioden.py`. Normaal geval: een
  kandidaat `toegevoegd` voor de gevraagde periode 2024 geeft het document periode 2024, en 2024 is geen
  open periode. Faalgeval: een kandidaat `overgeslagen` voor 2024 geeft geen periode, en 2024 is open met
  die kandidaat; een label dat niet gevraagd is, geeft geen periode en geen open periode.
- `sh scripts/check.sh` slaagt (die controleert ook de gegenereerde typen).
- `sh scripts/verify-ahold-keten-live.sh --acceptatie` draait de stap `documententaak`. Die stap komt in
  de stappentabel met map `09-documenten-taakgericht`, keep `ja` en geen afhankelijkheid (`-`): ze draait
  op de basis, die nog geen zoekrun heeft. De functie `stap_documententaak` staat ná `stap_aanbeveling`
  (`test_actualiteit_proeftoegang.py` knipt het script tussen die twee). De stap start één zoekrun met
  peildatum 28 november 2026 en een vaste vinder, zoals `stap_actualiteit`. Die vinder noemt één kandidaat:
  een `http://`-adres voor de eerste periode die Evidence vraagt. Vraagt Evidence geen periode, dan faalt
  de stap met "geen gevraagde periode". De stap controleert via de API:
  - de zoekrun is `gereed` met die ene kandidaat `overgeslagen` en reden "geen https-adres";
  - geen document heeft die periode in `periods`, en `open-periods` noemt haar met die kandidaat;
  - de Q4-berichten die de basis via een URL toevoegde, hebben een lege `periods`.
  De stap start, leest en controleert geen live zoekrun; regel 1 (periode per document) bewijst de pure
  test. Erwin opent Ahold → Documenten in de acceptatieomgeving. De overgeslagen periode staat als
  `ontbreekt` in het raster, met eronder "Niet opgehaald: geen https-adres"; de Q4-berichten van de basis
  staan bij Overige documenten. In Te doen staat dezelfde periode met "Naar Documenten". Hij vergelijkt
  het scherm met design.md op 375 en 1280 px.

## Buiten deze opdracht

- De ontbrekende ASML-gegevens en de HTTP 403 van `www.sec.gov` (andere sessie).
- Een live zoekrun of de documenten van `actualiteit` in de ketenproef; wat een echte vinder teruggeeft,
  ligt niet vast.
- Een periode voor een upload. Die blijft "–" tot een zoekrun het document vindt (`al aanwezig`).
- De tekstweergave van de lezer, het verwijderblok, het brontypeformulier en de teksten van redenen uit
  de backend.

## Reparatie

**Ronde 1 (bouw).**

- **Oorzaak.** De periode van een document en de open perioden bestonden alleen binnen
  `coverage()`; de API leverde ze niet, dus het scherm kon geen periode tonen en zette elk gegeven
  even zwaar in een documentkaart, met ruwe zoekrunwaarden (provider, model, URL, reden).
- **Backend.** `actualiteit.py` heeft één selectie `_covering()` (gevraagde periode met actief
  document uit `toegevoegd` of `al aanwezig`); `coverage()`, het nieuwe `document_periods()` en
  `open_periods()` gebruiken haar. `open_periods()` geeft elke ooit gevraagde periode zonder actief
  document (per soort en label), met de laatste kandidaat voor dat label over alle zoekruns, nieuwste
  periode-eind eerst (contract `OpenPeriod`). Evidence heeft `document_periods` en `open_periods`
  (zonder netwerk); use cases `document_periods` en `open_report_periods` geven ze door.
  `DocumentResponse.periods` (lijst van `ReportPeriodResponse`) wordt in de documentenlijst gevuld;
  nieuwe route `GET …/report-searches/open-periods` (`OpenPeriodResponse` met `candidate`). Geen
  migratie; frontendtypen via `sh scripts/api-types.sh`.
- **Scherm.** `security-documents.tsx` is een kaart Documenten met antwoordzin, **Rapporten zoeken**
  (primair, met de bestaande bevestiging en voortgang, nu als hook `useReportSearch`) en **Document
  toevoegen**; daaronder het periodenraster (jaren × Jaarverslag/Kwartaal 1–4; vinkje, uitzonderings-
  badge, `ontbreekt` of "–"), de oorzaken (open perioden per oorzaak met vertaling van `HTTP <n>`,
  mislukte zoekrun, mislukte figure-run of extractie met **Opnieuw lezen**/**Opnieuw uitlezen**),
  Overige documenten, en een voet met **Alle cijfers opnieuw lezen**. De lezer is een kaart onder de
  kaart met bron (domein als link), type, grootte, cijfers ("{a} waarnemingen · {r} afgewezen",
  "niets gevraagd", "geen waarden gevonden"), afgewezen waarden en de bestaande acties. Zoeken in
  documenten staat ingeklapt in `Fold` ("{n} documenten met tekst"); `Fold` verhuisde naar `ui.tsx`.
  `report()` geeft dezelfde oorzaken aan Te doen. Kandidatenlijst, provider, model, URL en de badge
  "extractie gereed" zijn van het scherm. `wordt gelezen` staat onder `badge-info` in ui.md en
  `ui.tsx`. Oude CSS van de documentkaarten is weg.
- **Ketenproef.** `stap_documententaak` (na `stap_aanbeveling`) en de tabelregel
  `documententaak ja 09-documenten-taakgericht -`: één zoekrun op 28 november 2026 met een vaste
  vinder die één `http://`-kandidaat noemt voor de eerste gevraagde periode (anders faalt de stap met
  "geen gevraagde periode"), en via de API de controles uit Acceptatie. De fixture van
  `scripts/invoerbehoud.mjs` levert `periods` en `open-periods`, zodat de Documenten-poll blijft lopen.
- **Bewijzende test.** `backend/tests/test_documentperioden.py`: `toegevoegd` voor 2024 geeft
  periode 2024 en geen open periode; `overgeslagen` geeft geen periode en 2024 open met die
  kandidaat; een ongevraagd label geeft geen periode en geen open periode. Zonder `document_periods`
  en `open_periods` faalt de import.
- **Gedraaid.** `ruff format`, `ruff check`, `mypy`, `lint-imports` (backend), `tsc --noEmit` en
  `eslint .` (frontend), `sh scripts/api-types.sh --check`, `sh scripts/verify-select.sh --check`,
  `sh -n` op het ketenscript: alle met exit 0. Geen tests gedraaid.

**Ronde 2 (herstel R1-F1 tot en met R1-F5).**

- **R1-F1 (de knop lost het getoonde gat niet op).** Oorzaak: `start_report_search` verzamelde alleen
  open cijfervereisten en actualiteitsperioden; een open periode van Documenten zonder zo'n vereiste
  (zoals jaarverslag 2022) kwam niet meer in een zoekrun. Wijziging: nieuwe pure functie
  `with_open_periods()` in `actualiteit.py` vult de beschikbare perioden aan met elke open periode
  uit `open_periods()` en voegt hun labels toe; `Evidence.start_report_search` gebruikt haar voor de
  gewone zoekrun (niet voor `alleen_actualiteit`). De bestaande volgorde en grens van
  `report_periods` blijven gelden. Test: `test_rapporten_zoeken_vraagt_een_open_periode_opnieuw`.
- **R1-F2 (andere selectie dan `coverage()`).** Oorzaak: `open_periods()` en `document_periods()`
  vergeleken op soort en label, `coverage()` op de hele periode met grenzen. Wijziging: beide werken
  nu op de hele `ReportPeriod`: een interval dat `coverage()` niet dekt blijft open, en een document
  houdt elk interval waarvoor een zoekrun het vond. Test:
  `test_een_ander_interval_met_hetzelfde_label_blijft_apart`.
- **R1-F3 (mislukte extractie van een ingetrokken document verdwijnt).** Oorzaak: `failures()` filterde
  vooraf op actieve documenten. Wijziging: elke mislukte extractie telt, ook van een ingetrokken
  document; een mislukte figure-run telt alleen bij een brontype waarvan de API cijfers leest
  (`readsFigures`), zodat **Opnieuw lezen** niet bij een geweigerd brontype staat.
- **R1-F4 (proef bewijst niet alle vijf Q4-berichten).** Oorzaak: de stap koos documenten op "q4" in
  de bestandsnaam en eiste minstens één treffer. Wijziging: `stap_documententaak` leest de vijf URL's
  uit het `DOCUMENTS`-blok van de basis in hetzelfde script, eist er precies vijf en per URL precies
  één document met die `requested_url` en een lege `periods`.
- **R1-F5 (lange bestandsnaam verbreedt de pagina op 375 px).** Oorzaak: de lezerkop (`h3`) en de
  links bij Overige documenten hadden geen afbreekregel. Wijziging: `.reader-title` met `min-width: 0`
  en `overflow-wrap: anywhere`, de knop Sluiten krimpt niet, en de items van Overige documenten
  mogen krimpen tot de breedte.
- **Niet in deze ronde.** R1-F6 tot en met R1-F9 (niet blokkerend) zijn niet gewijzigd, behalve dat
  R1-F8 meeloopt met het herstel van R1-F3.
- **Gedraaid.** `ruff format`, `ruff check`, `mypy` (backend), `tsc --noEmit`, `eslint` (frontend) en
  `sh -n` op het ketenscript: alle met exit 0. Geen tests gedraaid.

**Ronde 3 (herstel R2-F3).**

- **R2-F3 (mislukte cijferrun verdwijnt na wijziging naar een ander brontype).** Geschonden regel:
  Gewenst gedrag 5, "een mislukte figure-run … Cijfers lezen mislukt: {reden}", ook via `report()`
  naar Te doen. Oorzaak: ronde 2 liet `failures()` een mislukte figure-run alleen meetellen bij een
  jaarverslag of kwartaalbericht, dus na een wijziging naar bijvoorbeeld Statistiek viel het hele punt
  weg, terwijl het raster nog `mislukt` toonde. Wijziging: `failures()` neemt weer elke mislukte
  figure-run en extractie op, ook van een ingetrokken document, met de opgeslagen reden; alleen de
  knop **Opnieuw lezen** staat er bij een brontype waarvan de API cijfers leest (`readsFigures`), zoals
  in de lezer. **Opnieuw uitlezen** blijft bij elke mislukte extractie. Geen nieuwe test: het is
  presentatie (testing.md).
- **Gedraaid.** `tsc --noEmit` en `eslint` op `security-documents.tsx`: exit 0. Geen tests gedraaid.

<!-- promptmanager-loop-run-trace run=317 -->
### Runspoor looprun #317

Dit runspoor vat het opgeslagen bewijs van looprun #317 in PromptManager samen. Het detailbewijs staat bij die run in PromptManager, met het runnummer als sleutel, voor zover bewaard en toegankelijk. Het spoor bevat geen controlelogs, prompts of streamuitvoer, bevat geen nieuw AI-oordeel en beoordeelt of wijzigt eerdere tekst in dit verslag niet.

#### Run

- Runnummer: 317
- Keten: `Bugfixlus`
- Branch: `delivery/run-317-09-documenten-taakgericht` (bronbranch `main`)
- Gecontroleerde versie van de geaccepteerde release: inhoud `b8d8cee2010b`, spec `fcfe97eaa226`

#### Release

- Releasecommit: `4609b2e19526`
- Mergecommit: `3ef5566659c4`
- Gedeployde commit: `3ef5566659c4`
- Back-upverwijzing: `[pad weggelaten] (hostpad van de Docker Engine)`
- Eerdere releases, afwijzingen en terugdraaiingen in deze run: geen

#### Controles

- Testdienst gedraaid: `sh scripts/check.sh`, `sh scripts/verify-invoerbehoud.sh`
- Testdienst hergebruikt van item #5827 (basis `00daeca27ce5`): `tests/test_aanbevelingsopdracht_integration.py`, `tests/test_bevestiging_http_integration.py`, `tests/test_boekjaren_integration.py`, `tests/test_document_delete_integration.py`, `tests/test_document_text_integration.py`, `tests/test_document_url_integration.py`, `tests/test_document_volledig_verwijderen_integration.py`, `tests/test_documentcijfers_integration.py`, `tests/test_documents_integration.py`, `tests/test_eerste_analyse_integration.py`, `tests/test_esef_import_integration.py`, `tests/test_esef_leidend_integration.py`, `tests/test_evidence_integration.py`, `tests/test_identity_integration.py`, `tests/test_import_http_integration.py`, `tests/test_keuze_snapshot_integration.py`, `tests/test_market_integration.py`, `tests/test_marktgegevens_integration.py`, `tests/test_marktinvoer_integration.py`, `tests/test_nieuwe_analyse_integration.py`, `tests/test_notes_integration.py`, `tests/test_onderbouwing_integration.py`, `tests/test_reporting_identity_integration.py`, `tests/test_runopslag_integration.py`, `tests/test_security_delete_integration.py`, `tests/test_seed_integration.py`, `tests/test_snapshot_analyse_verwijderen_integration.py`, `tests/test_snapshot_http_integration.py`, `tests/test_waarneming_integration.py`
- Opdracht `sh scripts/check.sh 00daeca27ce580bf2d0dcb84d6603c81f00d29dd`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `b8d8cee2010b`, spec `fcfe97eaa226`
- Opdracht `sh scripts/verify-invoerbehoud.sh`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `b8d8cee2010b`, spec `fcfe97eaa226`
- Eerdere controlerondes: 2

#### Reviews

- Reviewronde 1: rol `Bugfix: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel FAIL, score 5, gecontroleerde versie inhoud `bdd1161ae0fa`, spec `fcfe97eaa226`, bevindingen: 9
  - hoog: Rapporten zoeken kan een zichtbaar gat zoals jaarverslag 2022 niet opnieuw zoeken zodra daarvoor geen vereiste cijfercombinatie meer openstaat, omdat de bestaande zoekrun alleen actuele cijfervereisten en actualiteitsperioden verzamelt terwijl het nieuwe scherm ook historische open perioden toont.
  - hoog: Als twee zoekruns hetzelfde kwartaal met verschillende grensdatums vragen en alleen de eerste een document vindt, moet het tweede interval open blijven volgens 'coverage()', maar 'open\_periods()' onderdrukt het via '(kind, label)' en 'document\_periods()' verliest via dezelfde sleutel een interval w…
  - hoog: Een ingetrokken document met een mislukte extractie verdwijnt uit Oorzaken en Te doen doordat 'failures()' vooraf op actief filtert, terwijl de vorige versie elke mislukte extractie doorgaf en de bestaande extractieroute ook voor ingetrokken documenten opnieuw kan uitlezen.
  - hoog: De acceptatiestap moet de lege 'periods' van alle vijf via URL toegevoegde Q4-berichten bewijzen, maar de selectie op 'q4' in de opgeslagen bestandsnaam en de eis van één treffer laten de proef slagen als een verwacht basisdocument ontbreekt of onder een andere naam buiten de controle valt.
  - hoog: Een bestand zonder periode met een geldige lange bestandsnaam zonder spaties maakt de pagina op 375 px horizontaal schuifbaar zodra Erwin het opent, omdat de nieuwe 'h3' de bestandsnaam zonder afbreekregel toont terwijl de vorige lezerkop deze wel afbrak.
  - middel: Een document dat een zoekrun aan een periode koppelde, moet die periode in elke 'DocumentResponse' behouden, maar na een brontypewijziging of een dubbele toevoeging via bestand of URL geeft de standaardwaarde '()' een lege lijst terwijl 'GET \[pad weggelaten\]' voor hetzelfde document wel perioden le…
  - middel: Tijdens de zoekbeurt moet de bestaande voortgang zichtbaar zijn zonder providernaam, maar 'ReportSearchProgress' toont vóór de eerste kandidaat nog ‘Codex zoekt rapporten’ of ‘Claude zoekt rapporten’.
  - middel: Na wijziging van een jaarverslag met een mislukte cijferrun naar Statistiek blijft ‘Opnieuw lezen’ onder Oorzaken actief, hoewel de API dat brontype weigert en de lezer dezelfde actie al terecht verbergt.
  - middel: Als de laatste zoekrun niet geladen kan worden en Documenten geen andere punten heeft, kan Te doen ‘Niets vraagt nu een handeling’ melden terwijl een mislukte zoekrun onbekend is, omdat 'searchFailed' als voldoende geldt om een gereed rapport zonder zoekrun door te geven.
  - Tegelijk met de controles (item #5820): controles green in 76 s, review in 167 s
- Reviewronde 2: rol `Bugfix: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel FAIL, score 5, gecontroleerde versie inhoud `049de08a055b`, spec `fcfe97eaa226`, bevindingen: 6
  - hoog: Rapporten zoeken moet het open interval van 2024-Q2 opnieuw aanvragen, maar als de kalender onder dat label al het gedekte interval bevat, filtert 'with\_open\_periods()' het open interval weg en krijgt de vinder via 'report\_periods()' opnieuw de gedekte datums, een pad dat de nieuwe test met identie…
  - hoog: Bij het geteste 2024-Q2 met één gedekt en één open interval moet Erwin beide kunnen zien, maar punten 1–2 onderscheiden de intervallen op datum terwijl punt 4 één toestand per label voorschrijft, waardoor het vinkje de badge ‘ontbreekt’ verdringt en punt 5 bij de succesvolle kandidaat voor het ande…
  - hoog: Na wijziging van een gekoppeld jaarverslag met een mislukte cijferrun naar Statistiek hoort de opgeslagen reden zichtbaar te blijven in Oorzaken en Te doen zonder een uitvoerbare herstart, maar het herstel filtert het hele punt weg terwijl het raster nog ‘mislukt’ toont.
  - middel: Een actief document dat een zoekrun aan een periode koppelde moet die periode in elke 'DocumentResponse' behouden, maar na een brontypewijziging of dubbele toevoeging via bestand of URL gebruikt 'from\_contract()' de lege standaardlijst terwijl 'GET \[pad weggelaten\]' voor hetzelfde document wel de p…
  - middel: De voortgang hoort tijdens de hele zoekrun zonder providernaam zichtbaar te zijn, maar vóór de eerste kandidaat toont 'ReportSearchProgress' nog ‘Codex zoekt rapporten’ of ‘Claude zoekt rapporten’.
  - middel: Als '\[pad weggelaten\]' bij de eerste lezing faalt en er verder geen punten zijn, hoort Te doen aan te geven dat de stand onbekend is, maar 'searchFailed' laat 'report()' met 'search = null' als gereed door en Te doen meldt ‘Niets vraagt nu een handeling’.
  - Tegelijk met de controles (item #5827): controles green in 77 s, review in 125 s
- Reviewronde 3: rol `Bugfix: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel PASS, score 8, gecontroleerde versie inhoud `b8d8cee2010b`, spec `fcfe97eaa226`, bevindingen: 3
  - middel: Een actief document dat een zoekrun aan een periode koppelde, moet die periode in elke DocumentResponse behouden, maar na een brontypewijziging of dubbele toevoeging via bestand of URL geeft from\_contract() de lege standaardlijst terug, zodat API-cliënten voor hetzelfde document andere perioden kri…
  - middel: Tijdens een lopende zoekrun hoort de voortgang zonder providernaam zichtbaar te zijn, maar zolang er geen kandidaten zijn toont ReportSearchProgress via PROVIDER\_NAMES nog ‘Codex zoekt rapporten’ of ‘Claude zoekt rapporten’.
  - middel: Als de eerste lezing van \[pad weggelaten\] faalt, hoort Te doen aan te geven dat de stand van Documenten onbekend is, maar searchFailed laat report() met search = null een gereed resultaat doorgeven, waardoor Te doen bij afwezigheid van andere punten ‘Niets vraagt nu een handeling’ meldt terwijl een…
  - Tegelijk met de controles (item #5834): controles green in 48 s, review in 55 s

#### Acceptatieproeven

- Versie `4609b2e19526`: AKKOORD

#### Eigenaarsbesluiten

- 2026-12-04 19:01:02: release geaccepteerd

Onveilig detail, zoals een geheime waarde of een absoluut lokaal pad, is weggelaten.
