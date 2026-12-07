# Geen aandelenstand op de peildatum bij halfjaarrapporteerders

**Status:** open
**Doel:** een aandeel krijgt op de peildatum de nieuwste EODHD-aandelenstand, ook als de onderneming per halfjaar
rapporteert; een stand van vóór een splitsing of bonusuitgifte telt niet, zodat aantal en koers altijd bij elkaar
passen. Dat geldt voor
elk aandeel, zonder regel per land of bedrijf.
**Vereiste kwaliteit:** de [principes](../../../../CLAUDE.md#principes). Het bestaande
[besluit over de EODHD-kwartaalstand](../../../../project/aimm_canonical_validatie.md#datatypes-en-precisie) blijft: de
stand vult de peildatum aan, zonder marge en gedateerd op de kwartaaldatum die EODHD noemt. Alleen de toegestane
ouderdom past zich aan het ritme van de onderneming aan. De regel is een pure functie in Evidence; er komt geen nieuwe
module- of importgrens.
**Vastgelegd:** 7 december 2026, uit de [breedteproef Europa](../../../../project/evaluaties/breedteproef-europa.md),
bevinding 2 (besluit Erwin: "Bugfix aandelenstand"). Specreview 293: review 1 verwerkt.
**Git-basis bij onderzoek:** `3e59d210`; splitsingsblokkade toegevoegd op `b89f521d` (besluit Erwin: "Correctie toevoegen"); specreview 293 review 2
verwerkt

## Symptoom

In de breedteproef van 7 december mislukte de eerste analyse van Diageo en Air Liquide met "Marktinvoer boekjaar
2025: aandelen_uitstaand ontbreekt voor het laatste afgesloten boekjaar" (Air Liquide: boekjaar 2024). Het snapshot
meldde op de peildatum: "Geen kwartaalstand op of binnen 120 dagen vóór de peildatum; importeer fundamentals."

## Oorzaak

1. `Evidence` zoekt de stand op de peildatum met `latest_quarter_shares` tussen de peildatum min 120 dagen en de
   peildatum (`backend/src/aimm/evidence/api.py`). Dat past bij een onderneming die per kwartaal rapporteert. Diageo
   en Air Liquide rapporteren per halfjaar: EODHD (`outstandingShares.quarterly`) heeft voor beide alleen standen op
   30 juni en 31 december. Op 7 december 2026 is de nieuwste stand van 30 juni 2026, 160 dagen oud, terwijl er nog
   geen nieuwere bestaat.
2. De melding in `markt_uit_snapshot` (`backend/src/aimm/analytics/marktinvoer.py`) noemt "het laatste afgesloten
   boekjaar" ook voor slotkoers en aandelen, die op de peildatum worden gezocht. Daardoor wees de melding naar de
   verkeerde periode.

## Gewenst gedrag

1. **De ouderdom volgt het ritme van de onderneming.** De stand op de peildatum is de nieuwste EODHD-kwartaalstand
   op of vóór de peildatum die niet ouder is dan één rapportagecyclus plus 120 dagen. De cyclus is de grootste van de
   twee afstanden tussen de drie nieuwste standen op of vóór de peildatum, hooguit een jaar. Met minder dan drie
   standen telt alleen de afstand die er is; met minder dan twee geldt 120 dagen, zoals nu. Cyclus en keuze komen uit
   dezelfde standen: die van elke geslaagde fundamentalsimport van de notering.
   Dit verruimt de grens ook voor een kwartaalrapporteerder, van 120 naar ongeveer 210 dagen. Dat is bedoeld: ontbreekt
   bij EODHD één kwartaalstand, dan telt de vorige in plaats van dat de analyse weigert. Het commentaar in
   `scripts/verify-ahold-aanvullen-live.sh` (r. 119) en elke andere vermelding van "120 dagen" voor de peildatumstand
   gaan mee.
2. **Een splitsing na de stand blokkeert die stand.** Ligt er tussen de datum van de stand (exclusief) en de
   peildatum (inclusief) een splitsing van de notering, dan telt de stand niet. De melding noemt de splitsing met datum
   en verhouding, en dat de volgende EODHD-stand nodig is. De splitsingen komen uit de nieuwste geslaagde
   `splits`-import van de notering, gelezen met het bestaande mechanisme (`last_import(…, "splits",
   successful=True)` met `facts()`, zoals `_snapshot_currency` de wisselkoersen leest). Is die import niet op of na de
   peildatum opgehaald en ook niet meer actueel, of ontbreekt ze, dan telt alleen een stand van hooguit 120 dagen,
   zoals nu, en noemt de melding ook "importeer splitsingen".
   Waarom: Air Liquide keert om de twee jaar bonusaandelen uit (EODHD-splitsingen 11/10 op 6 juni 2022, 10 juni 2024
   en 8 juni 2026). Op een peildatum van 15 juni 2026 is de nieuwste stand die van 31 december 2025, van vóór de
   uitgifte; zonder blokkade is het aantal ongeveer 10% te laag en de waarde per aandeel 10% te hoog. Blokkeren is
   eenvoudiger en nooit fout; corrigeren zou vertrouwen op EODHD-verhoudingen, die koersfactoren zijn en niet altijd
   aandelenfactoren, en op standen die EODHD soms achteraf herrekent.
3. **De melding noemt de juiste periode.** Voor slotkoers en aandelen zegt de weigering "ontbreekt op de peildatum
   <datum>"; voor de andere begrippen blijft "voor het laatste afgesloten boekjaar". De melding in het snapshot noemt
   de toegestane ouderdom en houdt de stap "importeer fundamentals".

## Acceptatie

- Pure tests op de twee regels: standen op 31 december en 30 juni geven op 7 december de stand van 30 juni, en een
  stand die ouder is dan cyclus plus 120 dagen telt niet; een splitsing tussen stand en peildatum laat de stand
  niet tellen, een splitsing op of vóór de standdatum wel.
- `sh scripts/check.sh` slaagt, net als de integratietests die `sh scripts/verify-select.sh main` noemt.
- `sh scripts/verify-aandelenstand-halfjaar-live.sh --acceptatie` maakt Air Liquide (AI.PA) aan, importeert alleen
  EODHD-fundamentals en -splitsingen, en maakt twee snapshots op vaste peildatums, zonder ESEF of modelbeurt:
  - 1 december 2025: de stand van 30 juni 2025 (578.077.900; EODHD `outstandingShares.quarterly`, 154 dagen oud,
    dus vóór deze bugfix geweigerd);
  - 15 juni 2026: geen stand, want de nieuwste (31 december 2025) ligt vóór de EODHD-splitsing van 8 juni 2026; de
    melding noemt die splitsing.

  Erwin opent **Air Liquide → Snapshots** in de acceptatieomgeving en ziet bij 1 december 2025 de uitstaande aandelen
  met kwartaaldatum 30 juni 2025, en bij 15 juni 2026 de melding over de splitsing.
- **Wat Erwin daarna ziet** op aimm-dev: bij een aandeel dat per halfjaar rapporteert, staat in een nieuw snapshot
  de aandelenstand op de peildatum, en de eerste analyse weigert niet meer om die reden. Na een splitsing of
  bonusuitgifte telt geen stand van daarvóór; de melding zegt dat de volgende stand nodig is. Bij Ahold en ASML
  blijft de gekozen stand dezelfde zolang EODHD elk kwartaal levert.

## Beschermde invarianten

- Het besluit over de kwartaalstand (zonder marge, gedateerd op de kwartaaldatum, telt als één bron) blijft.
- Bestaande snapshots en de catalogus veranderen niet.
- Geen migratie, geen nieuw scherm.

## Buiten deze opdracht

- Een afwijkend nieuwste trio standen bij EODHD (een ontbrekende of extra stand) kan de grens verschuiven; de
  grootste afstand dempt dat, maar sluit het niet uit.
- De aandelenstand op een jaareinde dat niet op 31 december valt: EODHD dateert `outstandingShares.annual` altijd op
  31 december, ook bij Diageo (boekjaar tot 30 juni). Dat hoort bij de boekjaarlabels en de spec SEC-XBRL.
- `SharesStats.SharesOutstanding`: exact, maar zonder datum.
- Een stand corrigeren voor een splitsing: EODHD-verhoudingen zijn koersfactoren (Air Liquide 2010: 1,06828), en
  EODHD herrekent standen soms achteraf (Air Liquide 2022-03-31 en 2022-06-30 zijn gelijk, rond de splitsing van
  6 juni 2022).

## Reparatie

**Oorzaak.** `_snapshot_market` vroeg de opslag om een kwartaalstand binnen vast 120 dagen vóór de peildatum
(`latest_quarter_shares`); bij een halfjaarrapporteerder is de nieuwste stand vaak ouder. Een splitsing tussen stand
en peildatum werd niet bekeken. `markt_uit_snapshot` noemde voor elk ontbrekend begrip "het laatste afgesloten
boekjaar".

**Wijziging.**
- Opslag: `latest_quarter_shares(listing, start, end)` is vervangen door `recent_quarter_shares(listing, end)`: de
  drie nieuwste standen op of vóór de peildatum uit geslaagde fundamentalsimports, per kwartaaldatum die van de
  nieuwste import (`backend/src/aimm/evidence/adapters/postgres.py`).
- Pure regels in Evidence (`backend/src/aimm/evidence/api.py`): `shares_max_age` (grootste afstand tussen de drie
  nieuwste standen, hooguit 365 dagen, plus 120; met minder dan twee standen 120) en `blocking_split` (de nieuwste
  splitsing na de standdatum tot en met de peildatum).
- `Evidence._snapshot_shares` neemt de nieuwste stand als die binnen de toegestane ouderdom valt en geen splitsing
  haar blokkeert. De splitsingen komen uit `last_import(…, "splits", successful=True)` met `facts()`. Is die import
  niet op of na de peildatum opgehaald en niet meer actueel (`MAX_AGE["splits"]`), of ontbreekt ze, dan geldt
  120 dagen en noemt de melding ook "importeer splitsingen". De melding noemt de toegestane ouderdom, of de splitsing
  met datum en verhouding en dat de volgende EODHD-stand nodig is.
- `markt_uit_snapshot`: voor slotkoers en aandelen "ontbreekt op de peildatum <datum>".
- Commentaar in `scripts/verify-ahold-aanvullen-live.sh` bijgewerkt; nieuw
  `scripts/verify-aandelenstand-halfjaar-live.sh` voor Air Liquide op 1 december 2025 en 15 juni 2026.
- `backend/tests/test_schuldtotaal_onder_delen.py`: de nepopslag levert `recent_quarter_shares` in plaats van de
  vervallen methode.

**Bewijzende test.** `backend/tests/test_aandelenstand_peildatum.py`: standen op 30 juni en 31 december geven op
7 december 2026 een toegestane ouderdom die de stand van 30 juni (160 dagen) laat tellen, en een stand ouder dan
cyclus plus 120 dagen niet; met één stand geldt 120. Een splitsing op 8 juni 2026 blokkeert de stand van
31 december 2025 op 15 juni 2026; een splitsing op of vóór de standdatum niet. Zonder de wijziging bestaan
`shares_max_age` en `blocking_split` niet en faalt de test. Ruff (check en format) en mypy op de gewijzigde
Python-bestanden zijn groen; tests zijn niet gedraaid.

### Herstelronde 1

- Rapporttekst buiten Reparatie teruggezet naar de startversie (`b42479ef`); de samenvoeging met `main` had een
  extra punt onder "Buiten deze opdracht" meegebracht.
- **R1-F1** (regel: een stand ouder dan cyclus plus 120 dagen telt niet). De pure test toetste een stand van 216
  dagen tegen een grens van 304 en faalde. `test_halfjaarstand_telt_binnen_cyclus_plus_120_dagen` toetst nu de grens
  exact: cyclus 184 dagen (30 juni tot 31 december 2025) plus 120 is 304; de stand van 30 juni 2026 telt op
  30 april 2027 (304 dagen) nog en op 1 mei 2027 (305 dagen) niet.
- **R1-F2** (vindplaats: EODHD `outstandingShares.quarterly`, waarde 578.077.900). Het live-script eist nu exact die
  stand in plaats van een marge van 0,5%.
- **R1-F3** (regel: een splitsing na de stand blokkeert haar, de melding noemt datum en verhouding).
  `_snapshot_shares` toetst de splitsing nu vóór de ouderdom, zodat ook bij een verlopen splitsingenimport de melding
  de bekende splitsing noemt. De ouderdomsregel en de stap "importeer splitsingen" blijven gelijk.
- Ruff (check en format) en mypy op `api.py` en de test zijn groen; tests zijn niet gedraaid.

<!-- promptmanager-loop-run-trace run=345 -->
### Runspoor looprun #345

Dit runspoor vat het opgeslagen bewijs van looprun #345 in PromptManager samen. Het detailbewijs staat bij die run in PromptManager, met het runnummer als sleutel, voor zover bewaard en toegankelijk. Het spoor bevat geen controlelogs, prompts of streamuitvoer, bevat geen nieuw AI-oordeel en beoordeelt of wijzigt eerdere tekst in dit verslag niet.

#### Run

- Runnummer: 345
- Keten: `Bugfixlus`
- Branch: `delivery/run-345-aandelenstand-halfjaarrapporteerders` (bronbranch `main`)
- Gecontroleerde versie van de geaccepteerde release: inhoud `ea3664afc9b4`, spec `51b383e8dd5b`

#### Release

- Releasecommit: `0ca3605b5017`
- Mergecommit: `473b516bf5e5`
- Gedeployde commit: `473b516bf5e5`
- Back-upverwijzing: `[pad weggelaten] (hostpad van de Docker Engine)`
- Eerdere releases, afwijzingen en terugdraaiingen in deze run: geen

#### Controles

- Testdienst gedraaid: `sh scripts/check.sh`, `tests/test_aanbevelingsopdracht_integration.py`, `tests/test_boekjaren_integration.py`, `tests/test_document_delete_integration.py`, `tests/test_document_text_integration.py`, `tests/test_document_url_integration.py`, `tests/test_document_volledig_verwijderen_integration.py`, `tests/test_documentcijfers_integration.py`, `tests/test_documents_integration.py`, `tests/test_eerste_analyse_integration.py`, `tests/test_esef_import_integration.py`, `tests/test_esef_leidend_integration.py`, `tests/test_evidence_integration.py`, `tests/test_identity_integration.py`, `tests/test_import_http_integration.py`, `tests/test_keuze_snapshot_integration.py`, `tests/test_market_integration.py`, `tests/test_marktgegevens_integration.py`, `tests/test_marktinvoer_integration.py`, `tests/test_nieuwe_analyse_integration.py`, `tests/test_reporting_identity_integration.py`, `tests/test_runopslag_integration.py`, `tests/test_security_delete_integration.py`, `tests/test_seed_integration.py`, `tests/test_sensitivity_integration.py`, `tests/test_snapshot_analyse_verwijderen_integration.py`, `tests/test_snapshot_http_integration.py`, `tests/test_waarneming_integration.py`
- Opdracht `sh scripts/check.sh b42479efecfef0778723bd149e817832cd21341d`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `ea3664afc9b4`, spec `51b383e8dd5b`
- Opdracht `docker compose run --build --rm test pytest -m integration -n auto -p no:cacheprovider tests/test_aanbevelingsopdracht_integration.py tests/test_boekjaren_integration.py tests/test_document_delete_integration.py tests/test_document_text_integration.py tests/test_document_url_integration.py tests/te…`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `ea3664afc9b4`, spec `51b383e8dd5b`
- Eerdere controlerondes: 1

#### Hoofdbranch

- Hoofdbranch `af678d9124e2` samengevoegd vóór de review: merge `e32b4ac302cd`
- Controles op het samengevoegde resultaat (item #6400): uitkomst invalid

#### Reviews

- Reviewronde 1: rol `Bugfix: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel FAIL, score 5, gecontroleerde versie inhoud `862e8a9ae914`, spec `91966fba3043`, bevindingen: 3
  - hoog: De verplichte pure test faalt doordat de stand van 30 juni 2026 op 1 februari 2027 pas 216 dagen oud is bij een berekende grens van 304 dagen, terwijl de afwijzing pas vanaf dag 305 moet worden getoetst.
  - hoog: De acceptatieproef voor Air Liquide op 1 december 2025 moet de vastgelegde EODHD-stand van 578.077.900 aantonen, maar de toegevoegde marge van 0,5% laat bijvoorbeeld ook 575.200.000 aandelen slagen.
  - middel: Voor Air Liquide op peildatum 15 juni 2026 geeft een verlopen import van 9 juni met de bekende splitsing van 8 juni uitsluitend de 120-dagenmelding, doordat de reparatie vóór de splitsingscontrole terugkeert en daardoor de vereiste datum, verhouding 11/10 en instructie over de volgende EODHD-stand …
  - Tegelijk met de controles (item #6400): controles invalid in 3 s, review in 176 s
- Reviewronde 2: rol `Bugfix: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel PASS, score 8, gecontroleerde versie inhoud `ea3664afc9b4`, spec `51b383e8dd5b`, bevindingen: 1
  - middel: De acceptatietest moet aantonen dat de halfjaarstand van 30 juni op 7 december wordt gekozen en na 304 dagen wordt geweigerd, maar vergelijkt alleen vooraf ingevulde datums met de berekende grens, zodat hij ook slaagt als de ouderdomscontrole in backend/src/aimm/evidence/api.py:3115 wegvalt.
  - Tegelijk met de controles (item #6407): controles green in 97 s, review in 89 s

#### Acceptatieproeven

- Versie `0ca3605b5017`: ONVOLLEDIG

#### Eigenaarsbesluiten

- 2026-12-07 19:32:00: release geaccepteerd

Onveilig detail, zoals een geheime waarde of een absoluut lokaal pad, is weggelaten.
