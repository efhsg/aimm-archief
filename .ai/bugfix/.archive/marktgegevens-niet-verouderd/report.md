# Marktgegevens niet verouderd

**Status:** open
**Doel:** kₑ en daarmee de koopgrens rusten op marktgegevens die passen bij de peildatum. Nu verloopt een marktwaarde nooit:
de Apple-analyse van 8 december 2026 rekent met een risicovrije rente van 3,95% van 1 februari 2026, terwijl de
10-jaars Amerikaanse staatsrente op 7 december 5,01% was (kₑ circa 10,9% in plaats van 9,9%).
**Vereiste kwaliteit:** de [principes](../../../../CLAUDE.md#principes); KISS en YAGNI; beste data die de bronnen
toelaten, goed genoeg voor het prijsoordeel. Bestaande mechanismen: de catalogus (`evidence/catalog.py`,
`MARKET_CONCEPTS`), `select_market` (`evidence/market.py`), `missing_market_concepts` (`evidence/api.py`) en de
marktimport (`application/marktgegevens.py`, `_bronvoorbeeld`). Geen nieuw begrip, geen nieuw scherm. Geen poort: een
te oude waarde blijft bruikbaar met een voorbehoud.
**Vastgelegd:** 8 december 2026, na de onafhankelijke controle van de Apple-analyse
(`/controleer-analyse`, bevinding M1; besluit Erwin: "Ja, schrijven").

## Symptoom

Snapshot `30c36272` van Apple: `risicovrije_rente` 0,0395 USD, datum 2026-02-01, bron "Damodaran Data Update 4 for
2026, passage 42". De marktimport van 8 december stond op "actueel" en vroeg niets op.

## Oorzaak

1. `select_market` kiest per marktbegrip de nieuwste waarneming op of vóór P, zonder maximale ouderdom.
2. `missing_market_concepts` telt een begrip daardoor als aanwezig, hoe oud ook; de marktimport vraagt alleen wat
   ontbreekt en zet de taak op "actueel".

## Publicatiecycli (nagezocht 8 december 2026)

| Bron | Begrip | Cyclus | Vindplaats |
|---|---|---|---|
| Damodaran, implied ERP S&P 500 (`ERPbymonth.xlsx`) | ERP met T-bond-rente op dezelfde datum (USD) | maandelijks, per de 1e | pages.stern.nyu.edu/~adamodar/pc/implprem/ERPbymonth.xlsx |
| Damodaran, country risk premium (`ctryprem.html`) | landenrisicopremie | jaarlijks, januari | pages.stern.nyu.edu/~adamodar/New_Home_Page/datafile/ctryprem.html |
| Damodaran, betas by sector (`Betas.html`) | ongeleverde sectorbèta | jaarlijks, januari | pages.stern.nyu.edu/~adamodar/New_Home_Page/datafile/Betas.html |
| ValueTrust European Capital Market Study | rf en ERP (EUR) als paar | halfjaarlijks (31 december, 30 juni), verschijnt 2–3 maanden later | value-trust.com/news/ |
| OECD Corporate Tax Statistics | wettelijk belastingtarief | jaarlijks, rond juli | oecd.org, Corporate Tax Statistics |
| Staatsobligatie 10 jaar (centrale bank) | rf (niet-EUR) | dagelijks | centrale bank of statistiekbureau |

## Gewenst gedrag

1. **Maximale ouderdom in de catalogus.** Elk marktbegrip in `MARKET_CONCEPTS` krijgt een maximale ouderdom op P,
   naar rekenvaluta (EUR of overig), afgestemd op de cyclus van de bron in `_bronvoorbeeld`:

   | Begrip | EUR (ValueTrust) | Overig |
   |---|---|---|
   | `risicovrije_rente` | 9 maanden | 45 dagen (staatsrente, dagelijks) |
   | `erp` | 9 maanden | 13 maanden (`ctryprem.html`, jaarlijks) |
   | `ongeleverde_sectorbeta` | 13 maanden | 13 maanden |
   | `wettelijk_belastingtarief` | 13 maanden | 13 maanden |

   De bronnen in `_bronvoorbeeld` blijven zoals ze zijn.
2. **Verouderd vraagt opnieuw, alleen in de import.** De marktimport vraagt naast ontbrekende begrippen ook elk
   begrip waarvan de nieuwste waarneming op P ouder is dan haar grens; de taak heet dan niet "actueel". Dat geldt
   alleen voor de vraag van de import: `missing_market_concepts` voor snapshot en Activiteit blijft "ontbrekend"
   betekenen.
3. **Geen poort, wel een melding.** Vindt de import geen nieuwere editie, dan kiest `select_market` zoals nu de
   nieuwste waarneming op of vóór P. Het snapshot en Activiteit melden haar als "verouderd" met datum en grens, niet
   als ontbrekend; de analyse gebruikt haar.
4. **Wat Erwin daarna ziet:** na een nieuwe marktimport voor Apple staat in Bedrijfsdata een rf van rond 7 december
   2026. Een nieuwe analyse rekent met een kₑ op die basis. Is een waarde toch verouderd, dan staat dat met datum in
   het snapshot.

## Acceptatie

- `backend/tests/` bij de bestaande marktselectietests:
  - normaal geval: een USD-rf van 50 dagen oud wordt door de marktimport opnieuw gevraagd en blijft door
    `select_market` gekozen, met een melding "verouderd" en zonder "ontbrekend";
  - faalgeval: een USD-rf van 20 dagen oud wordt niet opnieuw gevraagd.
- `sh scripts/verify-marktgegevens-niet-verouderd-live.sh --acceptatie`: importeert Apple (AAPL.US) met een
  bestaande USD-rf van 2026-02-01 en eist na de marktimport een rf met een datum binnen 45 dagen vóór P, met bron en
  vindplaats (tolerantie: datum, geen waarde). Het script noemt de Bedrijfsdata-pagina die Erwin opent.
- `sh scripts/check.sh` slaagt, net als de integratietests die `sh scripts/verify-select.sh main` noemt.

## Beschermde invarianten

- Bestaande snapshots en analyses veranderen niet.
- Een marktwaarde binnen haar grens wordt niet opnieuw gevraagd.
- Zonder nieuwere editie blijft een analyse mogelijk.
- Een verouderde waarde telt nergens als ontbrekend.

## Buiten deze opdracht

- Een maandelijkse ERP buiten EUR (Damodaran `ERPbymonth.xlsx` plus landenrisicopremie): vraagt een tweede
  bewijsroute (som van twee bronnen, xlsx); niet nodig zolang de ERP binnen 13 maanden valt.
- Rf en ERP uit verschillende maanden: geen melding; het effect op het oordeel is klein.
- Een mogelijk dubbele landenrisicopremie naast een lokale staatsrente met kredietopslag: bestaand gedrag.

- De andere bevindingen uit de Apple-controle (P/FCFE-toets met twee kasdefinities, terminale K/W achter "Boven
  waarde", bruto schuld 2026 zonder leases): eigen todo-items.

## Reparatie

De import gebruikte aanwezigheid als stopcriterium, ook bij het vastleggen onder de marktbegripslock.
De catalogus bevat nu per marktbegrip de maximale ouderdom in de rekenvaluta. De import vraagt
ontbrekende en verouderde begrippen op en kan voor een verouderd begrip een nieuwere editie opslaan.
De selectie blijft de nieuwste bruikbare waarneming op of vóór de peildatum gebruiken. Een nieuw
snapshot en Activiteit tonen bij een verouderde waarde de publicatiedag en de grens. Bedrijfsdata
toont de gekozen risicovrije rente met bron en publicatiedag.

`test_usd_rente_vernieuwen_met_behoud_van_snapshotwaarde` controleert de nieuwe zoekvraag bij een
USD-rente van 50 dagen, het gebruik en de melding zolang een nieuwere bron uitblijft, en het
overnemen van een nieuwere editie in een volgend snapshot. Bij 20 dagen verwacht de test geen
zoekvraag. De Apple-proef controleert een nieuwe USD-rente binnen 45 dagen vóór de peildatum met
bron en vindplaats.

### Datum van de dagrente

De bewijsroute controleerde het brongetal en de omzetting. De datum van de rentewaarneming kwam
uit het zoekvoorstel. Daardoor kon een oud brongetal onder een recentere datum worden vastgelegd.
Voor dagrente buiten EUR moeten datum en getal nu samen blijken uit dezelfde gedateerde bronrij
of uit de bijbehorende datumkolom in dezelfde tabel. De Apple-proef controleert die koppeling
opnieuw in het opgeslagen brondocument voordat zij de ouderdom toetst.

De bestaande USD-importtest biedt bij 50 dagen hetzelfde oude getal aan met de datum van een
andere rij. Het oude snapshotgegeven blijft beschikbaar met de melding. Een volgende import
slaat de rente uit een aantoonbaar nieuwere datumkolom op. De marktselectietest controleert ook
dat een datumkop alleen voor haar eigen kolom en tabel geldt en dat de publicatiedatum van de
pagina geen waarnemingsdatum bewijst.

### Datumlabel van FRED

De datumlezer wees een geldige FRED-regel zoals `#2026-12-04| 5.01` af doordat het hekje
aan het datumlabel vastzat. De datumlezer verwerkt nu één voorloophekje als onderdeel van de
bronnotatie. Het brongetal moet nog steeds bij de opgegeven datum op dezelfde rij of in de
juiste datumkolom staan.

De bestaande USD-importtests gebruiken de FRED-notatie voor een geldige regel en voor twee
regels waarbij het getal uit de oudere rij niet bij de recentere datum hoort.

<!-- promptmanager-loop-run-trace run=376 -->
### Runspoor looprun #376

Dit runspoor vat het opgeslagen bewijs van looprun #376 in PromptManager samen. Het detailbewijs staat bij die run in PromptManager, met het runnummer als sleutel, voor zover bewaard en toegankelijk. Het spoor bevat geen controlelogs, prompts of streamuitvoer, bevat geen nieuw AI-oordeel en beoordeelt of wijzigt eerdere tekst in dit verslag niet.

#### Run

- Runnummer: 376
- Keten: `Bugfixlus`
- Branch: `delivery/run-376-marktgegevens-niet-verouderd` (bronbranch `main`)
- Gecontroleerde versie van de geaccepteerde release: inhoud `a7924830dcd1`, spec `2f1665be953f`

#### Release

- Releasecommit: `99d50ebc4c83`
- Mergecommit: `89d1e821cbb8`
- Gedeployde commit: `89d1e821cbb8`
- Back-upverwijzing: `[pad weggelaten] (hostpad van de Docker Engine)`
- Eerdere releases, afwijzingen en terugdraaiingen in deze run: geen

#### Controles

- Testdienst gedraaid: `sh scripts/check.sh`, `tests/test_aanbevelingsopdracht_integration.py`, `tests/test_activiteit.py`, `tests/test_boekjaren_integration.py`, `tests/test_document_delete_integration.py`, `tests/test_document_text_integration.py`, `tests/test_document_url_integration.py`, `tests/test_document_volledig_verwijderen_integration.py`, `tests/test_documentcijfers_integration.py`, `tests/test_documents_integration.py`, `tests/test_eerste_analyse_integration.py`, `tests/test_esef_import_integration.py`, `tests/test_esef_leidend_integration.py`, `tests/test_evidence_integration.py`, `tests/test_identity_integration.py`, `tests/test_import_http_integration.py`, `tests/test_keuze_snapshot_integration.py`, `tests/test_market_integration.py`, `tests/test_marktgegevens_integration.py`, `tests/test_marktinvoer_integration.py`, `tests/test_nieuwe_analyse_integration.py`, `tests/test_reporting_identity_integration.py`, `tests/test_runopslag_integration.py`, `tests/test_sec_feiten_integration.py`, `tests/test_security_delete_integration.py`, `tests/test_seed_integration.py`, `tests/test_snapshot_analyse_verwijderen_integration.py`, `tests/test_snapshot_http_integration.py`, `tests/test_waarneming_integration.py`
- Testdienst hergebruikt van item #7035 (basis `5a1460421dd5`): `tests/test_bevestiging_http_integration.py`, `tests/test_herstel.py`, `tests/test_notes_integration.py`, `tests/test_onderbouwing_integration.py`, `sh scripts/verify-invoerbehoud.sh`
- Opdracht `sh scripts/check.sh 5a1460421dd53acbe934a09c9771f1290f05b4f7`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `a7924830dcd1`, spec `2f1665be953f`
- Opdracht `docker compose run --build --rm test pytest -m integration -n auto -p no:cacheprovider tests/test_aanbevelingsopdracht_integration.py tests/test_activiteit.py tests/test_boekjaren_integration.py tests/test_document_delete_integration.py tests/test_document_text_integration.py tests/test_document_ur…`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `a7924830dcd1`, spec `2f1665be953f`
- Eerdere controlerondes: 2

#### Hoofdbranch

- Hoofdbranch `9aabb6ef1b92` samengevoegd vóór de review: merge `5a1460421dd5`
- Controles op het samengevoegde resultaat (item #7035): uitkomst green
- Hoofdbranch `a307a3224492` samengevoegd na de acceptatie: merge `99d50ebc4c83`
- Controles op het samengevoegde resultaat (item #7049): overgenomen van item #7042, de hoofdbranch bracht alleen Markdown

#### Reviews

- Reviewronde 1: rol `Bugfix: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel FAIL, score 7, gecontroleerde versie inhoud `515f5cf1203a`, spec `2f1665be953f`, bevindingen: 2
  - hoog: De reparatie kan de oude Apple-rente als nieuw opslaan en de live-proef laten slagen als het zoekmodel bij dezelfde bronpassage een recentere datum opgeeft, omdat de import het getal in de passage controleert en de proef de opgeslagen modeldatum en een gevulde vindplaats controleert, terwijl de bro…
  - middel: Als bij vier aanwezige marktbegrippen alleen de USD-rente van 50 dagen oud verouderd is en de herimport geen nieuwe editie vindt, behandelt Bedrijfsdata de rij Marktgegevens als actueel en kan de kaart zelfs ‘Alle datasets actueel’ tonen, omdat de status alleen het aantal begrippen gebruikt terwijl…
  - Tegelijk met de controles (item #7027): controles green in 142 s, review in 227 s
- Reviewronde 2: rol `Bugfix: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel FAIL, score 7, gecontroleerde versie inhoud `e5afde4d5260`, spec `2f1665be953f`, bevindingen: 1
  - hoog: De reparatie blokkeert de FRED-bron waarmee de eerdere Apple-proef de USD-rente vernieuwde, want 'market\_source\_passage' geeft op het opgeslagen brondocument ‘Geen bronrij met het brongetal op de publicatiedag’, terwijl de letterlijke regel '#2026-12-04| 5.01' datum en rente samen staaft en de impo…
  - Tegelijk met de controles (item #7035): controles green in 124 s, review in 150 s
- Reviewronde 3: rol `Bugfix: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel PASS, score 9, gecontroleerde versie inhoud `a7924830dcd1`, spec `2f1665be953f`, bevindingen: geen bevindingen
  - Tegelijk met de controles (item #7042): controles green in 119 s, review in 80 s

#### Acceptatieproeven

- Versie `499381559416`: ONVOLLEDIG

#### Eigenaarsbesluiten

- 2026-12-08 20:50:01: release geaccepteerd

Onveilig detail, zoals een geheime waarde of een absoluut lokaal pad, is weggelaten.
