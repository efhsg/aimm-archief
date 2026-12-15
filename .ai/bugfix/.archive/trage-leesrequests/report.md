# Trage leesrequests

**Status:** open
**Doel:** Een dossier opent vlot, ook terwijl imports lopen en bij elk aantal aandelen, omdat een leesrequest alleen
leest wat de normalisatie al opsloeg.
**Vereiste kwaliteit:** de [principes](../../../../CLAUDE.md#principes): elke stap werkt op wat de vorige opsloeg. Eén
vaste regel in de structuur; geen cache, geen extra werkproces, geen nieuwe infrastructuur. Prestaties horen niet bij
de testkern ([testing.md](../../../../.claude/rules/testing.md)): het bewijs is een structuurcontrole en een meting.
**Vastgelegd:** 12 december 2026, na Erwins melding "wel wat traag" op de iPad. Metingen op aimm-dev (`fc7c620c`,
7 aandelen, 55 leveringen), alleen lezend: GET-requests, het API-log (`aimm.http`) en een profiel in het API-proces.
**Besluit Erwin, 12 december 2026:** opslaan bij normaliseren, niet onthouden in het proces.

## Symptoom

| Meting via HTTP | Uitkomst |
|---|---|
| Requests van één dossier tijdens een importreeks (125 stuks, waarvan 12 imports) | per minuut gemiddeld 2,3 tot 5,5 s; traagste GET 14,1 s |
| `securities/activiteit`, `<id>/confirmation`, `<id>/documents` in rust | 1,2 tot 1,8 s, 0,5 tot 0,7 s en 0,37 s |
| Zes keer `confirmation` tegelijk, zonder import | elk 2,3 tot 2,5 s; API 107 tot 130% van één kern, database 47% |

De private ingang voegt 20 tot 40 ms toe en is niet de oorzaak. Op de laptop is het even traag.

## Oorzaak

**Leesroutes normaliseren opnieuw.** Buiten de normalisatie opent `evidence/api.py` op dertien plekken een ruwe
levering (`delivery_payload`: `:2793`, `:2810`, `:3093`, `:3155`, `:3188`, `:3202`, `:3221`, `:3243`, `:3263`,
`:3281`, `:3312`, `:3566`, `:3645`) en leidt daar bij elk request opnieuw uit af wat de route nodig heeft. Een
levering is gemiddeld 443 kB JSON; een SEC-levering 3,6 tot 4,2 MB. Het zwaarst weegt `sec_filings`
(`evidence/normalization.py:687`).

| Route (profiel in het proces) | Totaal | Database | Python | Queries | Ruwe leveringen gelezen |
|---|---|---|---|---|---|
| `securities/activiteit` (7 aandelen) | 770 ms | 218 ms | 551 ms | 294 | 22 (141 ms) |
| `<id>/confirmation` | 327 ms | 93 ms | 234 ms | 42 | 7 (74 ms) |
| `<id>/documents` | 211 ms | 76 ms | 136 ms | 44 | 3 (32 ms) |

Onder de profiler zit 1,1 van de 1,2 s van de activiteitenlijst in de keten `_markt` → `market_values` →
`_fiscal_inputs` → `_sec_values`; bij `confirmation` 0,40 van 0,64 s in `sec_filings`, twee keer per request.

**Eén proces.** Dit rekenwerk draait in één Python-proces (`docker/backend.Dockerfile:130`); gelijktijdige requests
wachten op elkaar. Dat maakt van 0,5 s per request de 6 tot 14 s tijdens een importreeks.

**Niet de database.** Die is ruim 100 MB. De waarnemingstabellen worden via hun index gelezen (5.422 rijen in 10 ms);
volledige tabelscans alleen op tabellen onder 350 rijen. Niet verklaard: via HTTP duurde een request ongeveer twee
keer zo lang als in het profiel.

## Gewenst gedrag

1. **Vaste regel.** Alleen de normalisatiestap (import en `Evidence.renormalize`) leest een ruwe levering. Wat een
   leesroute of analyse uit een levering nodig heeft, slaat de normalisatie op in tabellen van Evidence, bij de
   levering en haar normalisatieversie. Dit geldt voor elke bron en elk aandeel.
2. **De structuur dwingt de regel af.** De opslaginterface van het leespad heeft geen methode die een payload
   teruggeeft; alleen de normalisatiestap krijgt die lezer. Een nieuwe leesroute kan de regel dus niet breken.
3. **Opslaan wat gelezen wordt.** De bouwer loopt de dertien plekken na en slaat per levering op wat nodig is,
   zoals bedrijfscontext en CIK, de reden buiten modelvorm, valuta per boekjaar, kwartaalbalansdata en
   10-K-feiten per filing met hun datum. SEC-meldingen die ook van EODHD of de boekjaren afhangen, leidt het
   leespad af uit opgeslagen gegevens. Geen tweede kopie van de ruwe levering in een andere vorm.
4. **Verhoog de normalisatieversie.** Bij elke verhoging hernormaliseert de release alle bewaarde leveringen
   die het leespad gebruikt, ook achter oudere snapshots (`:3645`), vóór de API verzoeken beantwoordt en
   zonder leveranciersrequest. Het releaselog noemt het aantal.
5. **Wat Erwin daarna ziet:** een dossier op de iPad opent merkbaar sneller en de panelen blijven binnenkomen terwijl
   imports lopen.

## Acceptatie

- `sh scripts/check.sh` slaagt, net als de integratietests die `sh scripts/verify-select.sh main` noemt.
- `grep -rn "delivery_payload" backend/src/aimm` vindt aanroepen alleen in de normalisatiestap en de opslagadapter.
- Onder Reparatie staat per route uit de tabel hierboven, op proefdata van de bouwer en vóór en na: aantal queries,
  aantal gelezen ruwe leveringen (na: 0) en duur, los en met zes tegelijk. De antwoorden zijn vóór en na gelijk.
- Geen live-proef: er verandert geen live-data en geen productgedrag.
- Eigenaar, proefgeval aimm-dev: Claude Code legt vóór de release de antwoorden van de drie routes vast en herhaalt
  na de release het lezende profiel. Verwacht: geen ruwe levering gelezen, antwoorden gelijk op tijdvelden en nieuwe
  imports na, en `securities/activiteit` en `confirmation` hoogstens half zo lang als in de tabel. Daarna opent Erwin
  op de iPad een dossier dat imports start; Claude Code leest het API-log over die minuten. Een GET boven 2 s is dan
  een nieuwe bevinding (rekenwerk van de import in hetzelfde proces), geen deel van deze opdracht.

## Beschermde invarianten

- Antwoorden, snapshots en berekeningen blijven gelijk: dezelfde waarden, bronvolgorde en herkomst.
- Ruwe leveringen blijven bewaard en ongewijzigd; opnieuw normaliseren zonder leveranciersrequest blijft werken.
- De API blijft één proces: opstartherstel (`application/herstel.py`) en het slot op modelbeurten
  (`application/use_cases.py:1100`) rekenen daarop.
- Geen leespad doet een webrequest. Toegang blijft gelijk.

## Buiten deze opdracht

- De vele kleine queries per aandeel in de activiteitenlijst (ongeveer 40). De bouwer meldt wat na deze reparatie
  overblijft; groeit dat hinderlijk mee met het aantal aandelen, dan is dat een nieuwe bevinding.
- Meer werkprocessen, een cache en hoe vaak de pagina herlaadt.
- De structuurspecs [07](../../../features/.archive/07-evidence-opslag-interfaces/spec.md) tot en met
  [11](../../../features/.archive/11-evidence-facades/spec.md): zij blijven gedragsneutraal en verplaatsen de code zoals die na
  deze reparatie staat.
- De private ingang, Tailscale en de duur van de imports zelf.

## Reparatie

**Oorzaak.** De opslaginterface van het leespad (`_EvidenceStore`) had `delivery_payload`. Dertien
leesplekken in `evidence/api.py` openden daarmee bij elk request de ruwe levering en leidden er opnieuw
uit af wat ze nodig hadden; voor SEC betekende dat per request meerdere keren 3 tot 4 MB JSON parsen.

**Wijziging.**
- *Vaste regel in de structuur.* `_EvidenceStore` heeft geen payloadmethode meer. De ruwe levering
  staat achter een eigen interface `_DeliveryPayloads` met adapter `PostgresDeliveryPayloads`;
  `Evidence` krijgt die alleen als `payloads` en gebruikt haar alleen in `_publish`,
  `_publish_report` en `renormalize_stored`. `grep -rn "delivery_payload" backend/src/aimm` vindt
  nog drie plekken: de interface, de adapter en `Evidence._payload` van de normalisatiestap.
- *Opslaan wat gelezen wordt.* Nieuw contract `DeliveryExtract` en tabel `evidence.delivery_extracts`
  (migratie 0051), per levering en normalisatieversie van haar dataset (`EXTRACT_VERSIONS`).
  `delivery_extract` in `normalization.py` gebruikt de bestaande afleidingen. Fundamentals: land,
  sector, industrie, CIK, reden buiten modelvorm, valuta per boekjaar, schulddelen, kwartaalbalansdata.
  ESEF: rekenvaluta, brutomargecontroles, schulddelen, contractsignalen. SEC: de 10-K-feiten per filing.
  De normalisatie slaat dit op bij publicatie; de dertien leesplekken lezen alleen deze afleiding.
  `SecFact` en `EsefDebt` zijn naar `contracts.py` verhuisd, `model_scope_reason` naar
  `normalization.py`. De adapter bewaart elke mapping als lijst van paren, omdat jsonb de
  sleutelvolgorde niet bewaart.
- *Release.* `aimm leveringen hernormaliseren` (`Evidence.renormalize_stored`, onder het importslot)
  doet drie dingen zonder leveranciersrequest. Het normaliseert de actuele fundamentals en
  ESEF-rapportages onder een oudere versie opnieuw met het bestaande `renormalize` en
  `_renormalize_reports`. Daarna leidt het af voor elke bewaarde levering van fundamentals, ESEF
  en SEC zonder afleiding onder de huidige versie, ook achter oudere snapshots. Het drukt de drie
  aantallen af. `scripts/deploy.sh` stopt na de migratie de oude API en draait deze opdracht in de
  nieuwe image vóór `up`, zodat het aantal in het deploy- en releaselog staat. Faalt deze stap,
  dan stopt de deploy met de API uit, net als bij een mislukte stap daarna.
- *Vervallen tweede route.* `_source_values` normaliseerde een oudere fundamentalsversie in het
  request opnieuw. Het leest nu de opgeslagen feiten van de importregel, want de releasestap
  brengt die naar de huidige versie. De brutomargecontrole rekent daarom altijd met de netto-omzet.
  `NET_REVENUE_VERSION` is weg: na `_renormalize_reports` staat elke actuele rapportage op versie 11.
- *Normalisatieversie niet verhoogd (afwijking van punt 4).* De tabel is nieuw. Daarom vult de
  releasestap haar nu voor alle bewaarde leveringen, en bij elke latere verhoging van een
  datasetversie opnieuw. Een verhoging van `NORMALIZATION_VERSION` zou ook alle koers-, dividend-,
  splitsings- en wisselkoersfeiten opnieuw normaliseren. Een verhoging van
  `REPORT_NORMALIZATION_VERSION` zou elke ESEF-rapportage verouderd maken. Geen van beide voegt hier
  iets toe aan het doel.

**Bewijs.** `test_releasestap_slaat_afleiding_van_bestaande_leveringen_verliesvrij_op`
(`tests/test_evidence_integration.py`) maakt een levering van fundamentals, ESEF en SEC zonder
afleiding, zoals vóór deze reparatie. De releasestap slaat dan voor elk precies op wat de ruwe
levering geeft: `(0, 0, 3)`, een tweede keer `(0, 0, 0)`, zonder leveranciersrequest. Zonder de
reparatie bestaat die stap niet. De unittests die een ruwe levering op de mockopslag zetten, zetten
nu de afleiding; hun verwachtingen zijn ongewijzigd. Lokaal geslaagd: `sh scripts/check.sh main`
(laag 1), alle 742 unittests en `tests/test_evidence_integration.py` met `tests/test_migrations.py`
in de testcontainer, en `sh scripts/verify-deploy.sh` (exit 0, "ALLE CONTROLES GESLAAGD"; de nieuwe
stap staat met haar aantallen in elk deploylog). `verify-release.sh` en `verify-f2.6.sh` heb ik niet
gedraaid.

**Meting.** Proefdata van de bouwer: 7 Amerikaanse aandelen met EODHD-fundamentals (met CIK), eod en
een synthetische SEC-levering van 3,2 MB elk, plus een afgeronde marktimporttaak, zodat de
activiteitenlijst marktwaarden rekent. Zonder ESEF. Gemeten via de HTTP-app (`TestClient`) op de
testdatabase van deze worktree, dezelfde proef op `main` (vóór) en op deze branch (na). Duur los is de
mediaan van vijf; zes tegelijk zijn zes gelijktijdige requests in één proces.

| Route | Queries vóór/na | Ruwe leveringen vóór/na | Los vóór/na | Zes tegelijk vóór/na |
|---|---|---|---|---|
| `securities/activiteit` | 190 / 190 | 21 / 0 | 952 / 432 ms | 5,6 / 2,3–2,7 s |
| `<id>/confirmation` | 25 / 25 | 7 / 0 | 313 / 113 ms | 2,0 / 1,1 s |
| `<id>/documents` | 18 / 18 | 3 / 0 | 143 / 69 ms | 1,3 / 0,8 s |

De antwoorden van de drie routes zijn vóór en na gelijk. Na het vervangen van de willekeurige ID's
geven ze nul verschilregels; het `confirmation`-antwoord bevat 30 SEC-waarden.

**Wat overblijft (buiten deze opdracht).** De activiteitenlijst doet op deze proefdata ongeveer 27
queries per aandeel en blijft daarmee lineair in het aantal aandelen. Een SEC-afleiding is nog
ongeveer even groot als haar 10-K-feiten. Zes gelijktijdige requests wachten nog op elkaar in het ene
proces, nu op Python-rekenwerk zonder parsen van ruwe leveringen.

### Herstelronde: R1-F1 en de rode integratietests

**Oorzaak R1-F1.** `Runtime.evidence()` en `Runtime.dossier()` gaven elke aanroeper een Evidence met
de lezer van ruwe leveringen (`payloads=PostgresDeliveryPayloads`). Een leesroute kon dus nog via
`Evidence._payload` een ruwe levering openen; de interface sloot dat niet uit.

**Wijziging.** `Runtime.evidence()` en `Runtime.dossier()` geven nu een Evidence zonder die lezer.
Alleen de nieuwe `Runtime.normalization()` sluit hem aan (`application/bootstrap.py`). De aanroepers
van de normalisatiestap gebruiken die ingang: `import_eodhd`, `import_exchange_rate` (via het nieuwe
veld `MarktBronnen.normalisatie`), `import_sec_facts`, `import_reports`, `renormalize_eodhd`,
`import_before_snapshot`, `renormalize_stored` en `make_snapshot` in `http.py`, `cli.py` en
`marktgegevens.py`. `make_snapshot` hoort erbij omdat het vóór het vastleggen een oudere versie
opnieuw normaliseert (`Evidence.renormalize`, `_renormalize_reports`); het is een schrijfactie, geen
leesroute. Een leesroute die toch een ruwe levering zou openen, faalt nu met "Ruwe leveringen niet
aangesloten". De tests en `scripts/aanbeveling-live-proef.py` volgen dezelfde verdeling.

**Rode integratietests.**
- `test_delete_removes_the_whole_dossier_and_leaves_the_other_untouched`: de nieuwe tabel
  `evidence.delivery_extracts` stond niet in de lijst met dossiertabellen. Die staat er nu, met een rij
  in de proefdata. Verwijderen neemt haar al mee via `ON DELETE CASCADE` op `evidence.deliveries`
  (migratie 0051); de test bevestigt dat.
- `test_bevestiging_leest_diageo_2022_in_gbp_zonder_opslag`: de test verwachtte dat `confirmation` een
  levering onder een oudere normalisatieversie bij elk request opnieuw uit de ruwe levering
  normaliseert. Dat is precies wat punt 1 verbiedt. De test draait nu eerst de releasestap
  (`renormalize_stored`) en controleert daarna ongewijzigd: 2022 in GBP met hetzelfde bronpad en
  dezelfde levering, de GET schrijft niets en er is geen extra leveranciersrequest.

**Bewijs.** `test_releasestap_slaat_afleiding_van_bestaande_leveringen_verliesvrij_op` controleert nu
eerst dat `runtime.evidence()` geen ruwe levering kan lezen (`RuntimeError`). Zonder deze herstelronde
slaagt die aanroep en faalt de test. Lokaal: `sh scripts/check.sh main` exit 0 ("LAAG 1 GESLAAGD") en
`docker compose run --build --rm test` exit 0 (130 geslaagd). Na de commit ook
`sh scripts/verify-release.sh` exit 0 ("ALLE CONTROLES GESLAAGD"). `grep -rn delivery_payload
backend/src/aimm` vindt alleen de adapter, de opslaginterface van de normalisatie en `Evidence._payload`.
R1-F2 (normalisatieversie) is in deze ronde niet gewijzigd; dat besluit ligt bij de eigenaar.

### Merge van `main` (`38a46beb`)

**Conflict.** `main` bracht `quarter_filing_dates` (bugfix nieuwste-kwartaal-uit-kwartaalbericht):
`_published_quarters` las via `_eodhd_payloads` per request de ruwe EODHD-levering. Dat is een
nieuwe leesplek die punt 1 breekt.

**Oplossing.** Beide kanten behouden. `quarter_filing_dates` staat nu in `DeliveryExtract` en wordt
door `delivery_extract` bij de normalisatie van fundamentals opgeslagen (adapter: lijst van paren).
`_eodhd_payloads` heet `_eodhd_extracts` en geeft de opgeslagen afleiding; `_balance_keys` en
`_published_quarters` lezen daaruit. Gedrag van `main` ongewijzigd. Bestaande afleidingen van deze
branch zonder het veld komen alleen uit testdatabases; de tabel is nieuw op deze branch.

**Bewijs.** `grep -rn "delivery_payload" backend/src/aimm` vindt alleen de interface, de adapter en
`Evidence._payload`. `sh scripts/check.sh main` exit 0 ("LAAG 1 GESLAAGD"); 747 unittests geslaagd;
`tests/test_kwartaalopening_document.py` en `tests/test_evidence_integration.py` in de testcontainer
exit 0 (9 geslaagd).

<!-- promptmanager-loop-run-trace run=498 -->
### Runspoor looprun #498

Dit runspoor vat het opgeslagen bewijs van looprun #498 in PromptManager samen. Het detailbewijs staat bij die run in PromptManager, met het runnummer als sleutel, voor zover bewaard en toegankelijk. Het spoor bevat geen controlelogs, prompts of streamuitvoer, bevat geen nieuw AI-oordeel en beoordeelt of wijzigt eerdere tekst in dit verslag niet.

#### Run

- Runnummer: 498
- Keten: `Bugfix`
- Branch: `delivery/run-498-trage-leesrequests` (bronbranch `main`)
- Gecontroleerde versie van de geaccepteerde release: inhoud `d691690e870a`, spec `da2c4627ba65`

#### Release

- Releasecommit: `5f0181a72c5e`
- Mergecommit: `8fb15334f32b`
- Gedeployde commit: `8fb15334f32b`
- Back-upverwijzing: `[pad weggelaten] (hostpad van de Docker Engine)`
- Eerdere releases, afwijzingen en terugdraaiingen in deze run: geen

#### Controles

- Testdienst gedraaid: `sh scripts/check.sh`, `docker compose run --build --rm test`, `sh scripts/verify-f2.6.sh`
- Testdienst hergebruikt van item #8800 (basis `923aa1c05114`): `sh scripts/verify-deploy.sh`, `sh scripts/verify-release.sh`
- Opdracht `sh scripts/check.sh 923aa1c05114dcc94249eb4ae8a623cf258bf950`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `d691690e870a`, spec `da2c4627ba65`
- Opdracht `docker compose run --build --rm test`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `d691690e870a`, spec `da2c4627ba65`
- Opdracht `sh scripts/verify-f2.6.sh`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `d691690e870a`, spec `da2c4627ba65`
- Eerdere controlerondes: 1

#### Hoofdbranch

- Hoofdbranch `9fd063078b45` samengevoegd vóór de review: merge `e52bf1594148`
- Controles op het samengevoegde resultaat (item #8800): uitkomst red
- Conflict met hoofdbranch `38a46beb8d82` vóór de review in `backend/src/aimm/evidence/api.py`, `backend/src/aimm/evidence/normalization.py`
- Hoofdbranch `b3d225badba6` samengevoegd na de acceptatie: merge `5f0181a72c5e`
- Controles op het samengevoegde resultaat (item #8819): overgenomen van item #8811, de hoofdbranch bracht alleen Markdown

#### Reviews

- Reviewronde 1: rol `Bugfix: Review`, provider `codex`, model aangevraagd `gpt-6.3-astra`, uitgevoerd gpt-6.3-astra, oordeel FAIL, score 7, gecontroleerde versie inhoud `307f67831701`, spec `da2c4627ba65`, bevindingen: 2
  - hoog: Ook de leesroutes krijgen via Runtime.evidence en Runtime.dossier een Evidence-instantie met de volledige payloadlezer, waardoor bijvoorbeeld confirmation rechtstreeks self.\_payload kan gebruiken en de vereiste structurele scheiding uit punt 2 ontbreekt ondanks de nulmetingen.
  - middel: De normalisatieversies blijven voor fundamentals, SEC en ESEF respectievelijk 7, 4 en 11, waardoor bestaande en nieuwe leveringen dezelfde versie dragen ondanks de gewijzigde normalisatie en de expliciet vereiste versieovergang uit punt 4 ontbreekt.
  - Tegelijk met de controles (item #8800): controles red in 167 s, review in 48 s
- Reviewronde 2: rol `Bugfix: Review`, provider `codex`, model aangevraagd `gpt-6.3-astra`, uitgevoerd gpt-6.3-astra, oordeel PASS, score 8, gecontroleerde versie inhoud `d691690e870a`, spec `da2c4627ba65`, bevindingen: 1
  - middel: De reparatie laat de normalisatieversies voor fundamentals, SEC en ESEF op 7, 4 en 11 staan, waardoor de release bestaande leveringen onder dezelfde versie aanvult en de expliciet vereiste versieovergang uit punt 4 nog steeds ontbreekt, zoals ook de integratietest met uitkomst (0, 0, 3) bevestigt.
  - Tegelijk met de controles (item #8811): controles green in 75 s, review in 32 s

#### Acceptatieproeven

- Versie `6f093a8d7511`: ONVOLLEDIG

#### Eigenaarsbesluiten

- 2026-12-12 12:54:58: beschermde paden geaccepteerd: `scripts/deploy.sh`
- 2026-12-12 17:19:35: release geaccepteerd

Onveilig detail, zoals een geheime waarde of een absoluut lokaal pad, is weggelaten.
