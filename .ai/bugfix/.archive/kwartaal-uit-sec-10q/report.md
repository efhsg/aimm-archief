# Nieuwste kwartaal uit de SEC-10-Q-feiten

**Status:** open
**Methode met bron:** Een waardering rekent met de laatst gepubliceerde cijfers op de peildatum (point-in-time). De
twaalf maanden tot het laatste kwartaal: TTM = laatste boekjaar + lopend boekjaar-tot-nu (YTD) − dezelfde YTD een jaar
eerder. Beide YTD-waarden komen uit hetzelfde bericht. Dit is de gangbare LTM-berekening (Damodaran, *Investment
Valuation*; CFA Institute, *Equity Asset Valuation*). Bij verschil beslist de bronvolgorde ESEF > SEC > document >
EODHD (besluit D2); het verschil is een melding.
**Doel:** Elk snapshot opent op het nieuwste gepubliceerde kwartaal met een complete balans volgens regel 2
en rekent de TTM tot dat kwartaal. Voor VS-filers gebruikt AIMM de al geïmporteerde 10-Q. Opening en TTM
volgen voor SEC, document en EODHD dezelfde regels. De analyse kent geen bron.
**Vereiste kwaliteit:** de [principes](../../../../CLAUDE.md#principes), [codestandaard](../../../../.claude/rules/coding-standards.md)
en [testing.md](../../../../.claude/rules/testing.md). Hergebruik de SEC-import
(`SEC_COMPANYFACTS_URL`), `OPENING_CONCEPTS`, `TTM_CONCEPTS` en `Q4_MARGE`.
Geen nieuwe bron, geen nieuw begrip, geen UI-wijziging.
**Vastgelegd:** 12 december 2026, [controle Lululemon ronde 3, H1](../../../../artifacts/controle/LULU-2026-12-12/verslag-ronde3.md)
(lokaal). Vervolg op [nieuwste-kwartaal-uit-kwartaalbericht](../nieuwste-kwartaal-uit-kwartaalbericht/report.md)
(run 500), dat 10-Q-XBRL buiten de opdracht liet.

## Symptoom

- Lululemon nr. 5 (snapshot `63fa8b77`) opent nog op 31 juli 2026, met TTM tot juli en 112,9 mln aandelen.
- Het 10-Q over Q3 (einde 1 november, ingediend 8 december) staat gelezen in het dossier. Van de vijf balansposten
  accepteerde de documentlezing alleen de kas. Daardoor vervalt ook de TTM uit het bericht.
- De melding noemt de kas als ontbrekend, terwijl die gelezen is.
- De SEC-levering van 9 december (CIK 0001397187) bevat dat 10-Q volledig, als getagde feiten:

  | Begrip | Tag | 1 nov 2026 (mln USD) |
  |---|---|---|
  | Kas inclusief geblokkeerde kas | `CashCashEquivalentsRestrictedCashAndRestrictedCashEquivalents` | 1.159,9 |
  | Handelsvorderingen | `ReceivablesNetCurrent` | 239,0 |
  | Voorraden | `InventoryNet` | 1.994,1 |
  | Leveranciersschulden | `AccountsPayableCurrent` | 335,6 |
  | Leases | `OperatingLeaseLiabilityCurrent` + `…Noncurrent` | 345,3 + 1.832,2 |
  | Aandelen | `CommonStockSharesOutstanding` | 104,01 mln |
  | YTD 2026 / 2025 | omzet, `OperatingIncomeLoss`, afschrijvingen, CFO, inkoop | beide jaren |

  Er is geen schuldtag (geen leningen).
- **Effect bij Lululemon:** aandelen 104,0 in plaats van 112,9 mln, nettoschuld 1.017,6 in plaats van 751,4, TTM-EBITDA
  2.366,8 in plaats van 2.509,6, EV/EBITDA bij P0 4,63× in plaats van 3,93×.

## Oorzaak

- `sec_filings` (`evidence/normalization.py:777`) laat alleen `form == "10-K"` door. De 10-Q-feiten staan lokaal, maar
  worden niet genormaliseerd.
- `opening_values` en `ttm_values` (`evidence/completeness.py:1323`, `:1749`) gaan uit van EODHD-kwartaalsleutels.
  Het bericht vult alleen aan of opent als terugval, en de TTM uit het bericht hangt aan die terugval. Er zijn zo drie
  bronspecifieke routes naar dezelfde begrippen.

## Gewenst gedrag

1. **SEC (10-K en 10-Q)**
   - `TaxonomyMapping("handelsvorderingen", ("AccountsReceivableNetCurrent", "ReceivablesNetCurrent"), "stand")`.
   - `liquide_middelen` gebruikt `CashAndCashEquivalentsAtCarryingValue`, anders
     `CashCashEquivalentsRestrictedCashAndRestrictedCashEquivalents` met melding "inclusief eventueel geblokkeerde kas".

   Alleen 10-Q aanvullen met `OPENING_CONCEPTS`, kortlopende beleggingen en `CommonStockSharesOutstanding`
   op kwartaaleinde en beide YTD’s per `TTM_CONCEPTS`-stroom met begin- en einddatum.
   Bruto schuld incl. leases als bij 10-K (AF-14, geen tag geeft nul met melding).
   Verhoog de normalisatieversie om lokale SEC-leveringen zonder opvraag te hernormaliseren.
2. **Alle bronnen.** Neem kwartaaleinden na het laatste boekjaareinde t/m de peildatum.
   Kwartaaleinden binnen `Q4_MARGE` gelden als hetzelfde kwartaal. De bronvolgorde beslist per post.
   - Kas en bruto schuld delen de openingsdatum. Vul ontbrekende werkkapitaalposten met melding aan
     uit de jaarbalans (`completeness.py:1419-1424`).
   - Open op het nieuwste kwartaal met alle vijf `OPENING_CONCEPTS` na aanvulling.
     Meld per overgeslagen kwartaal precies welke post ontbreekt.
   - Neem aandelenstand en kortlopende beleggingen op de openingsdatum als een bron die geeft.
3. **Eén TTM-regel.** Per `TTM_CONCEPTS`-stroom op het openingskwartaal geldt:
   - **YTD-route:** getelde boekjaarwaarde (D2) + YTD − vorige YTD als beide YTD-waarden
     uit hetzelfde bericht komen (SEC of document).
   - **EODHD-route:** anders vier EODHD-kwartalen, zoals nu.
   - **Melding:** wijken de routes meer dan 0,5% af, dan beslist de bronvolgorde en komt er een melding.
   - **Grondslag:** `_ttm_basis` (run 477) geldt alleen voor de EODHD-route.
   - **Ontbrekend:** zonder beide YTD-waarden en zonder vier kwartalen ontbreekt de TTM met reden.
4. **Volgmoment.** Dat volgt uit de opening. Het noemt dus het bericht na het openingskwartaal.
5. **Wat Erwin daarna ziet:** na "Snapshot maken" en een nieuwe analyse voor Lululemon:
   - opening op 1 november 2026, met de 10-Q als bron;
   - 104,0 mln aandelen;
   - TTM-omzet en TTM-bedrijfsresultaat tot en met Q3;
   - als volgmoment het Q4-bericht.

## Acceptatie

- `sh scripts/verify-kwartaal-uit-sec-10q-live.sh --acceptatie`
- Tests per regel, door bestaande tests aan te passen of aan te vullen: één normaal en één faalgeval.
  - **Regel 1:** een 10-Q-feit normaliseert met datum en accession. Een feit met dimensies telt niet.
  - **Regel 2:**
    - Een complete SEC-balans op een nieuwer kwartaal opent, ook als de EODHD-rij van dat kwartaal onbruikbaar is.
    - Met vier posten valt de hele opening terug, met een melding over de ene ontbrekende post.
  - **Regel 3:**
    - YTD uit één bericht geeft boekjaar + YTD − vorige YTD.
    - Wijkt EODHD meer dan 0,5% af, dan volgt een melding en wordt niets overschreven.
- `sh scripts/check.sh` slaagt, net als de integratietests die `sh scripts/verify-select.sh main` noemt.
- **Live-proef:**
  - Het script maakt in de acceptatieomgeving voor LULU.US een snapshot op peildatum 12 december 2026.
  - Het controleert dan: opening 2026-11-01 met bron `sec`; aandelen 104.013.000; TTM-omzet 10.871,4 mln (±0,5%,
    vindplaats 10-K 0001397187-26-000020 en 10-Q 0001397187-26-000150).
  - Het schrijft `artifacts/acceptatie/verify-kwartaal-uit-sec-10q-live.log`.
  - Het maakt ook een snapshot voor ASML.AS. Die opening blijft gelijk aan nu (30 september 2026, EODHD).

## Beschermde invarianten

- Bestaande snapshots en analyses veranderen niet.
- Zonder SEC-kwartaalfeiten (EU, buitenlandse filers) geeft een bruikbare EODHD-balans met vier kwartalen exact
  dezelfde opening en TTM als nu. De documentroute van run 500 blijft werken.
- 10-K blijft gelijk op handelsvorderingen, kas en de kasmelding na.
- Een ontbrekende of tegenstrijdige waarde wordt gemeld, nooit stil overschreven of weggegooid.
- Mislukt ophalen of lezen, dan komt er toch een snapshot (run 490).

## Buiten deze opdracht

- **De citaattoets van de documentlezing:** een kolomkop in een andere passage. Voor VS-filers niet meer nodig. Eerst
  een EU-controle die laat zien dat het oordeel ervan afhangt.
- **De aandelenstand van het voorblad (`dei`):** die is recenter, maar ligt na de balansdatum.
- **Exchangeable shares van Lulu Canadian Holding:** dat is een vraag van de volgende controle.
- **Getagde tussentijdse cijfers van buitenlandse filers (6-K):** ASML opent al op het nieuwste kwartaal via EODHD.

## Reparatie

**Oorzaak.**
- `sec_filings` las alleen `form == "10-K"`. De 10-Q-feiten stonden in de levering, maar kwamen niet in de extract.
- `_filled` vulde een EODHD-balans zonder geldige post alleen aan als het document alle vijf posten gaf. Anders bleven
  alle vijf oorzaken staan, ook die van de gelezen kas. Dat was de foute melding.
- `ttm_values` koos de route naar de bron van de opening. Bij EODHD rekende ze vier kwartalen, anders `_document_ttm`.
  Een SEC-route bestond niet.

**Wijziging.**
- Regel 1 (`normalization.py`, `contracts.py`, `adapters/postgres.py`, `api.py`):
  - `sec_filings(payload, form)` groepeert ook 10-Q's; de extract bewaart ze als `sec_quarters`.
  - `SEC_NORMALIZATION_VERSION` 4 → 5, zodat `renormalize_stored` lokale SEC-leveringen opnieuw afleidt.
  - `_SEC_MAPPINGS` krijgt `handelsvorderingen` en `liquide_middelen`. De tweede kastag zet
    "inclusief eventueel geblokkeerde kas" in het bronpad.
  - `sec_quarter_financials` levert per 10-Q de posten op de eigen balansdatum: de openingsposten, kortlopende
    beleggingen en `CommonStockSharesOutstanding`. Ook bruto schuld via `_sec_debt_total`, en per `TTM_CONCEPTS`-stroom
    elk getagd tijdvak van de eerste tag. Soort `kwartaal`, met begin, einde en accession.
  - Een 10-Q zonder leningtag telt de leningen als nul, met "geen tag voor leningen in het 10-Q" in het bronpad.
    Bij Lululemon geeft dat de leases als bruto schuld (2.177,5).
  - De 10-K-regel voor leningen blijft ongewijzigd: de invariant houdt de 10-K gelijk, behalve kas en handelsvorderingen.
- Regel 2 (`completeness.py`):
  - `opening_values` krijgt `quarterly`. Elk 10-Q-balanseinde is een kwartaal van de opening.
  - `_filled` kiest per post het 10-Q (`_opening_sec`), anders het document, anders EODHD. Dat geldt ook voor kortlopende
    beleggingen en de aandelenstand. Wijkt de EODHD-post meer dan 0,5% af, dan volgt een melding (`_by_source_order`).
  - Alle posten krijgen één openingsdatum. Komt de kas uit het 10-Q, dan is dat het einde van het 10-Q. Geeft EODHD een
    geldige post, dan de EODHD-sleutel. Anders het einde van het bericht.
  - De aanvulling uit de jaarbalans blijft zoals ze was. De melding bij een overgeslagen kwartaal noemt nu alleen de
    posten die na aanvulling ontbreken.
- Regel 3 (`completeness.py`):
  - `ttm_values` rekent per stroom de YTD-route uit het bericht dat de kas van de opening geeft. Bij een 10-Q is dat
    `_sec_ttm`: begin binnen een week van de kalender, even lang binnen een week. Bij een document `_document_ttm`.
  - Daarnaast de EODHD-route (`_eodhd_ttm`) op de EODHD-sleutel hooguit 31 dagen van de opening, met jaarsom- en
    grondslagtoets.
  - De YTD-route telt eerst. Bij meer dan 0,5% verschil volgt een melding. Zonder YTD-waarde telt EODHD, zonder beide de
    reden.
  - De omzet-TTM van een jaar eerder komt alleen uit de EODHD-route.
- Regel 4: het volgmoment volgt uit de opening. Daarvoor is geen code gewijzigd.
- `scripts/verify-kwartaal-uit-sec-10q-live.sh` voert de live-proef uit de Acceptatie uit (LULU.US en ASML.AS op
  2026-12-12).

**Bewijs** (`backend/tests/test_kwartaal_uit_sec_10q.py`):
- `test_regel1_10q_normaliseert_met_datum_en_accession_zonder_segmentfeit`:
  - Een 10-Q geeft voorraden met einde, accession en soort `kwartaal`, en de kasmelding.
  - Bruto schuld is gelijk aan de leases, met de leningnul, en de aandelenstand is 104.013.000.
  - De omzet-YTD heeft begin en einde. De vergelijkende jaarbalans telt niet.
  - Een feit met `segment` telt niet. De 10-K-selectie blijft leeg.
- `test_regel2_complete_10q_balans_opent_ook_bij_onbruikbare_eodhd_rij`:
  - Een EODHD-sleutel van 30 september zonder geldige post en een 10-Q van 27 september: opening uit `sec` op
    27 september, met de aandelenstand.
  - Zonder `AccountsPayableCurrent` valt de opening terug op 30 juni. De melding is dan precies
    "kwartaalbalans 2026-09-30 niet bruikbaar (schulden_aan_leveranciers ontbreekt)".
- `test_regel3_ytd_uit_een_10q_is_boekjaar_plus_ytd_min_vorige_ytd`: de TTM-omzet is boekjaar + YTD − vorige YTD uit
  één 10-Q, met bronnen sec, sec en document op het kwartaaleinde. Het losse kwartaalfeit telt niet.
- `test_regel3_afwijkende_eodhd_route_is_een_melding_en_overschrijft_niets`: de EODHD-route wijkt 1,2% af. De YTD-waarde
  telt, en de melding noemt EODHD 471098000000.
- Zonder de wijziging falen alle vier: `sec_quarter_financials` en het argument `quarterly` bestonden niet.
- De bestaande tests van run 490 en run 500 (`test_opening_peildatum.py`, `test_kwartaalopening_document.py`) slagen
  ongewijzigd.

Uitgevoerd:
- `sh scripts/check.sh`: exit 0 (LAAG 1 GESLAAGD).
- De integratietests uit `sh scripts/verify-select.sh main`: 130 passed, exit 0.
- Niet uitgevoerd: de live-proef. Hij gebruikt betaalde bronnen en draait bij de acceptatie. Onbekend is dus nog of
  Lululemon echte tags gebruikt die hiervan afwijken. Bijvoorbeeld een leningtag in het 10-Q of een andere omzettag.

### Herstel R1-F1, R1-F2, R1-F3 en R1-F5

**R1-F1 (methode: point-in-time).**
- **Oorzaak:** `sec_quarter_financials` nam elk 10-Q, ook een 10-Q dat na de peildatum was ingediend.
- **Wijziging:** `sec_quarter_financials(quarters, published_by)` slaat een 10-Q over dat na `published_by` is
  ingediend. `Evidence._sec_quarter_values` geeft de peildatum van het snapshot mee.

**R1-F2 (regel 3, YTD-route per stroom).**
- **Oorzaak:** `ttm_values` zocht de YTD-route alleen in het bericht dat de kas gaf. Een volledig YTD-paar in een ander
  bericht telde dan niet.
- **Wijziging:** per stroom telt het eerste bericht met beide YTD-waarden, een 10-Q vóór een document.
  - `_sec_ttm` zoekt in elk 10-Q met een YTD binnen `Q4_MARGE` van de openingsdatum, het nieuwste eerst.
  - `_document_ttm` zoekt in elk bericht, het laatst vastgelegde eerst.
  - Beide YTD-waarden komen nog steeds uit één bericht.
  - Een route geeft alleen een reden voor een stroom waarvan het bericht een YTD-waarde heeft. Anders blijft de reden
    van EODHD.

**R1-F3 (regel 2 en 3, één openingsdatum).**
- **Oorzaak:** de EODHD-TTM hield de EODHD-sleutel als bronsdatum, ook bij een opening uit het 10-Q op een andere dag
  binnen `Q4_MARGE`.
- **Wijziging:** `_eodhd_ttm` zet de bron van de TTM op de openingsdatum. De omzet-TTM van een jaar eerder houdt haar
  eigen datum. Bij een EODHD-opening zijn beide datums gelijk, dus daar verandert niets.

**R1-F5 (regel 1, schuld nul met melding).**
- **Oorzaak:** `_opening_sec` en `_sec_ttm` toetsten 10-Q-waarden als leverancierswaarde. Een gerapporteerde nul gold
  dan als "leveranciersnul zonder bevestiging".
- **Wijziging:** beide toetsen nu met bronsoort `sec`, zoals de 10-K in de volledigheidscontrole.

**Bewijs** (`backend/tests/test_kwartaal_uit_sec_10q.py`):
- R1-F1: in `test_regel1_…` telt het 10-Q niet op een peildatum vóór de indiening (4 november tegenover ingediend op
  5 november). De proefdata dienen het 10-Q nu in vóór de peildatum P.
- R1-F5: in `test_regel2_…` geeft een 10-Q zonder lening- en leasetag bruto schuld 0 uit `sec`. De opening blijft op
  27 september.
- R1-F3: `test_regel3_eodhd_route_draagt_de_openingsdatum_van_het_10q`: 10-Q-opening op 27 september zonder omzet-YTD.
  De EODHD-TTM van 471.098 mln staat op 27 september.
- R1-F2: `test_regel3_document_ytd_telt_bij_een_10q_opening_zonder_omzet_ytd`: een 10-Q-opening en een kwartaalbericht
  met beide YTD's geven 100 + 80 − 70 = 110, met bronnen document, document en esef.
- Met de `completeness.py` van vóór dit herstel falen de tests voor R1-F2, R1-F3 en R1-F5. De test voor R1-F1 faalt
  zonder het nieuwe argument `published_by`.

Uitgevoerd:
- `sh scripts/check.sh`: exit 0 (LAAG 1 GESLAAGD).
- De integratietests uit `sh scripts/verify-select.sh main`: 130 passed, exit 0.
- R1-F6 en R1-F7 (niet blokkerend) zijn in deze stap niet gewijzigd.

<!-- promptmanager-loop-run-trace run=505 -->
### Runspoor looprun #505

Dit runspoor vat het opgeslagen bewijs van looprun #505 in PromptManager samen. Het detailbewijs staat bij die run in PromptManager, met het runnummer als sleutel, voor zover bewaard en toegankelijk. Het spoor bevat geen controlelogs, prompts of streamuitvoer, bevat geen nieuw AI-oordeel en beoordeelt of wijzigt eerdere tekst in dit verslag niet.

#### Run

- Runnummer: 505
- Keten: `Bugfix`
- Branch: `delivery/run-505-kwartaal-uit-sec-10q` (bronbranch `main`)
- Gecontroleerde versie van de geaccepteerde release: inhoud `b44e35c5d9cb`, spec `555652df13b5`

#### Release

- Releasecommit: `bf137a9d17f5`
- Mergecommit: `f711f9c655b1`
- Gedeployde commit: `f711f9c655b1`
- Back-upverwijzing: `[pad weggelaten] (hostpad van de Docker Engine)`
- Eerdere releases, afwijzingen en terugdraaiingen in deze run: geen

#### Controles

- Testdienst gedraaid: `sh scripts/check.sh`, `tests/test_aanbevelingsopdracht_integration.py`, `tests/test_activiteit.py`, `tests/test_boekjaren_integration.py`, `tests/test_document_delete_integration.py`, `tests/test_document_text_integration.py`, `tests/test_document_url_integration.py`, `tests/test_document_volledig_verwijderen_integration.py`, `tests/test_documentcijfers_integration.py`, `tests/test_documents_integration.py`, `tests/test_eerste_analyse_integration.py`, `tests/test_esef_import_integration.py`, `tests/test_esef_leidend_integration.py`, `tests/test_evidence_integration.py`, `tests/test_identity_integration.py`, `tests/test_import_http_integration.py`, `tests/test_keuze_snapshot_integration.py`, `tests/test_kwartaalopening_document.py`, `tests/test_market_integration.py`, `tests/test_marktgegevens_integration.py`, `tests/test_marktinvoer_integration.py`, `tests/test_nieuwe_analyse_integration.py`, `tests/test_opening_peildatum.py`, `tests/test_reporting_identity_integration.py`, `tests/test_runopslag_integration.py`, `tests/test_sec_feiten_integration.py`, `tests/test_security_delete_integration.py`, `tests/test_seed_integration.py`, `tests/test_snapshot_analyse_verwijderen_integration.py`, `tests/test_snapshot_http_integration.py`, `tests/test_tekstbegrippen.py`, `tests/test_waarneming_integration.py`
- Testdienst hergebruikt van item #8855 (basis `8fba4064f6a4`): `tests/test_bevestiging_http_integration.py`, `tests/test_herstel.py`, `tests/test_migrations.py`, `tests/test_notes_integration.py`, `tests/test_onderbouwing_integration.py`, `tests/test_overzicht_integration.py`
- Opdracht `sh scripts/check.sh 8fba4064f6a4480d26730185ec7cee7d6cd3eb32`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `b44e35c5d9cb`, spec `555652df13b5`
- Opdracht `docker compose run --build --rm test pytest -m integration -n auto -p no:cacheprovider tests/test_aanbevelingsopdracht_integration.py tests/test_activiteit.py tests/test_boekjaren_integration.py tests/test_document_delete_integration.py tests/test_document_text_integration.py tests/test_document_ur…`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `b44e35c5d9cb`, spec `555652df13b5`
- Eerdere controlerondes: 1

#### Reviews

- Reviewronde 1: rol `Bugfix: Review`, provider `codex`, model aangevraagd `gpt-6.3-astra`, uitgevoerd gpt-6.3-astra, oordeel FAIL, score 4, gecontroleerde versie inhoud `13c91c511da2`, spec `555652df13b5`, bevindingen: 7
  - hoog: De reparatie verliest de indieningsdatum bij het normaliseren en gebruikt daardoor ongepubliceerde cijfers voor opening en TTM, zoals reproduceerbaar met de nieuwe test die op 28 november 2026 al de op 8 december ingediende 10-Q meetelt, terwijl alleen op de peildatum gepubliceerde cijfers mogen me…
  - hoog: De reparatie koppelt de YTD-route aan de kasbron, waardoor bij een SEC-opening zonder volledige omzet-YTD de bestaande documentroute verloren gaat, zoals gereproduceerd met de documenttest waarin 100 + 80 − 70 zonder SEC correct 110 geeft en met de SEC-balans ten onrechte ontbreekt, terwijl regel 3…
  - hoog: De EODHD-terugval behoudt de leveranciersdatum binnen Q4\_MARGE in plaats van de openingsdatum, waardoor bij de gereproduceerde SEC-opening van 27 september de berekende EODHD-omzet van 471.098 miljoen op 30 september door analytics/basislijn.py:189 wordt verworpen en de analyse een beschikbare TTM …
  - hoog: De nieuwe SEC-aandelenstand omzeilt de bestaande splitsingscontrole doordat \_document\_shares een door \_snapshot\_shares wegens een latere splitsing afgewezen stand en de bijbehorende melding zonder nieuwe controle vervangt door de stand uit de 10-Q van vóór de splitsing, waardoor de waardering per a…
  - hoog: De reparatie valideert SEC-feiten als onbevestigde leverancierswaarden, waardoor een 10-Q zonder lening- en leasetags wel de voorgeschreven bruto schuld van nul met bronvermelding oplevert maar die nul vervolgens aantoonbaar als ontbrekend wordt afgewezen en een verder complete kwartaalopening verv…
  - middel: Zonder EODHD-rij worden documenten met een onvolledige balans en SEC-balansen zonder kas niet als kandidaat onderzocht, waardoor ook een document met kas en schuld dat via de jaarbalans compleet kan worden ten onrechte wordt overgeslagen en bij volledige terugval alleen het nieuwste afgewezen kwart…
  - middel: De bronvergelijking slaat de documentwaarde over zodra SEC een post levert en verwijdert de afzonderlijke EODHD-aandelenstand zonder vergelijking, zodat afwijkingen boven 0,5% stil verdwijnen terwijl de hogere bron moet tellen mét een melding van het verschil.
  - Tegelijk met de controles (item #8855): controles green in 56 s, review in 112 s
- Reviewronde 2: rol `Bugfix: Review`, provider `codex`, model aangevraagd `gpt-6.3-astra`, uitgevoerd gpt-6.3-astra, oordeel PASS, score 7, gecontroleerde versie inhoud `b44e35c5d9cb`, spec `555652df13b5`, bevindingen: 2
  - middel: De reparatie slaat zonder EODHD-rij een aanvulbare documentbalans over doordat zij vooraf alle vijf posten vereist, waardoor de bestaande proef met vier documentposten en leveranciersschulden uit de jaarbalans op 30 juni opent in plaats van 27 september, terwijl dezelfde invoer met een lege EODHD-r…
  - middel: De reparatie kiest de hogere bron zonder alle afwijkingen te melden, zoals gereproduceerd met SEC-kas 3.559 miljoen tegenover documentkas 3.630,18 miljoen, SEC-TTM 115 tegenover document-TTM 110 en SEC-aandelen 104.013.000 tegenover EODHD 112.900.000, waarbij alle drie de gekozen waarden zonder mel…
  - Tegelijk met de controles (item #8863): controles green in 58 s, review in 60 s

#### Acceptatieproeven

- Versie `bf137a9d17f5`: AFKEUREN

#### Eigenaarsbesluiten

- 2026-12-12 19:36:27: release geaccepteerd

Onveilig detail, zoals een geheime waarde of een absoluut lokaal pad, is weggelaten.
