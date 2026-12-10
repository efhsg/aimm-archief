<!-- promptmanager-loop-run-trace run=428 -->
## Runspoor looprun #428

Dit runspoor vat het opgeslagen bewijs van looprun #428 in PromptManager samen. Het detailbewijs staat bij die run in PromptManager, met het runnummer als sleutel, voor zover bewaard en toegankelijk. Het spoor bevat geen controlelogs, prompts of streamuitvoer, bevat geen nieuw AI-oordeel en beoordeelt of wijzigt eerdere tekst in dit verslag niet.

### Run

- Runnummer: 428
- Keten: `Implementation`
- Branch: `delivery/run-428-34-prompts-snoeien` (bronbranch `main`)
- Gecontroleerde versie van de geaccepteerde release: inhoud `cbfa24b1825e`, spec `cb98a543a2fd`

### Release

- Releasecommit: `c1bef9b9231f`
- Mergecommit: `2b6f5bfbcc00`
- Gedeployde commit: `2b6f5bfbcc00`
- Back-upverwijzing: `[pad weggelaten] (hostpad van de Docker Engine)`
- Eerdere releases, afwijzingen en terugdraaiingen in deze run: geen

### Controles

- Testdienst gedraaid: `sh scripts/check.sh`
- Testdienst hergebruikt van item #7864 (basis `01893832a346`): `tests/test_aanbevelingsopdracht_integration.py`, `tests/test_activiteit.py`, `tests/test_boekjaren_integration.py`, `tests/test_document_delete_integration.py`, `tests/test_document_text_integration.py`, `tests/test_document_url_integration.py`, `tests/test_document_volledig_verwijderen_integration.py`, `tests/test_documentcijfers_integration.py`, `tests/test_documents_integration.py`, `tests/test_eerste_analyse_integration.py`, `tests/test_esef_import_integration.py`, `tests/test_esef_leidend_integration.py`, `tests/test_evidence_integration.py`, `tests/test_herstel.py`, `tests/test_identity_integration.py`, `tests/test_import_http_integration.py`, `tests/test_keuze_snapshot_integration.py`, `tests/test_market_integration.py`, `tests/test_marktgegevens_integration.py`, `tests/test_marktinvoer_integration.py`, `tests/test_nieuwe_analyse_integration.py`, `tests/test_onderbouwing_integration.py`, `tests/test_opening_peildatum.py`, `tests/test_reporting_identity_integration.py`, `tests/test_runopslag_integration.py`, `tests/test_sec_feiten_integration.py`, `tests/test_security_delete_integration.py`, `tests/test_seed_integration.py`, `tests/test_sensitivity_integration.py`, `tests/test_snapshot_analyse_verwijderen_integration.py`, `tests/test_snapshot_http_integration.py`, `tests/test_waarneming_integration.py`, `sh scripts/verify-invoerbehoud.sh`
- Opdracht `sh scripts/check.sh 01893832a3460d9bb24fdf544920ba26500732bc`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `cbfa24b1825e`, spec `cb98a543a2fd`
- Eerdere controlerondes: 7

### Reviews

- Reviewronde 1: rol `Loop: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel FAIL, score 4, gecontroleerde versie inhoud `d0ab0d690b3f`, spec `756cfe3f982d`, bevindingen: 7
  - hoog: Resultaat 1 vereist beschikbaarheidsbewijs per documentbron, maar bij een gekozen dividendcijfer uit een jaarverslag bevat de snapshotbron alleen het waarnemings-ID, waardoor geen documentdatum wordt opgehaald en het rendement ondanks tijdige publicatie open blijft.
  - hoog: Resultaat 2 vereist een kasbasis met bewijs uiterlijk op de koersdatum van P0, maar bij P0 op 27 november en een leasepost gepubliceerd op 1 december berekent AIMM toch een gerealiseerde kasstroom en zes kasbrugregels.
  - hoog: Resultaat 2 vereist dat de indexrij open blijft bij afwijkende valuta, maar een GBP-notering met P0 omgerekend naar USD levert een bruikbare USD-indexrij op doordat de code de noteringsvaluta buiten het blok 'omrekening' zoekt.
  - hoog: Resultaat 2 vereist de aandelenstand bij P0 van het runsnapshot, maar via Nieuwe analyse op een snapshot met 890 miljoen aandelen blijft het dividend € 1,2145 per aandeel op basis van de 881 miljoen uit de ouderrun, waar het € 1,2022 moet zijn, en blijft ook de bronverwijzing naar het oude snapshot…
  - hoog: Bij de voorgeschreven € 1,070 miljard dividend, 881 miljoen aandelen en P0 van € 35,99 toont p. 1 +3,4% door afronding op één decimaal, circa 0,75% boven de berekende 3,3746% en daarmee buiten de acceptatietolerantie van ±0,5%.
  - hoog: In de PDF wordt het volledige indexlabel inclusief ‘beperkt vergelijkbaar’ vervangen door ‘…’ en de rij toont alleen ‘Verwacht kasrendement \[2\]’ naast het percentage, waardoor de vereiste beperking, rekenroute en peildatum ontbreken in de vergelijking.
  - middel: Resultaat 2 beschermt expliciet lege velden, maar een aannamebestand met '"uitkeringen": {}' krijgt bij voldoende snapshotbewijs alsnog een dividend en toont daardoor een rendement dat de invoer expliciet open liet.
  - Tegelijk met de controles (item #7829): controles green in 108 s, review in 268 s
- Reviewronde 2: rol `Loop: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel FAIL, score 6, gecontroleerde versie inhoud `3d9bfa9a3435`, spec `ae51acd927a7`, bevindingen: 4
  - hoog: Resultaat 2 vereist tijdig bewijs voor de kasbasis, maar een aannamebestand met een expliciete kasbasis en een ESEF-leasepost die op 1 december beschikbaar kwam, toont bij P0 op 27 november toch € 2,22 mrd gerealiseerde kasstroom en zes kasbrugregels.
  - hoog: De beschermde variantvalidatie vereist een reden voor gewijzigde invoer, maar 'analyse variant' accepteert zonder reden € 2 dividend per aandeel in plaats van de automatisch gevulde € 1,2145 doordat de ouderrun al een snapshotaanvulling had, waardoor het rendement stijgt van 3,37% naar 5,56%.
  - hoog: Resultaat 2 vereist aanvulling van een weggelaten dividend, maar een geldig 'uitkeringen'-object dat met 'waarde' en 'reden' is omhuld en alleen inkoop opgeeft, houdt het dividendrendement open ondanks tijdig bewijs voor 3,37%.
  - middel: Bij een GBP-notering met USD als rekenvaluta blijft de indexrij nu terecht open, maar het rapport meldt alleen ‘Alternatieven ontbreken’ en vertelt de belegger niet dat het valutaverschil de reden is, zoals resultaat 2 vereist.
  - Tegelijk met de controles (item #7838): controles green in 68 s, review in 207 s
- Reviewronde 3: rol `Loop: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel FAIL, score 8, gecontroleerde versie inhoud `84247ad15493`, spec `cb98a543a2fd`, bevindingen: 1
  - hoog: Resultaat 2 vereist dat AIMM een weggelaten dividend aanvult, maar bij een geldig 'uitkeringen'-object met 'waarde', 'reden' en 'bron' gelijk aan 'eigenaar' dat alleen inkoop opgeeft, plaatst AIMM het dividend buiten 'waarde' en weigert 'aimm analyse run' het hele aannamebestand met ‘uitkeringen ve…
  - Tegelijk met de controles (item #7847): controles green in 79 s, review in 266 s
- Reviewronde 4: rol `Loop: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel FAIL, score 8, gecontroleerde versie inhoud `d7961c168081`, spec `cb98a543a2fd`, bevindingen: 3
  - hoog: Resultaat 4 begrenst de hersteltekst tot 1.500 tekens, maar als bij Eerste analyse opstellen de eerste herstelpoging nog een ongeldige payout bevat, krijgt de tweede herstelbeurt dezelfde instructie tweemaal en ontvangt het model 2.346 tekens hersteltekst buiten de aannamecontext en JSON.
  - middel: Resultaat 2 vraagt een reden voor een open kasbasis, maar een rapport met een ongeclassificeerde leasepost of een financieringstag die pas na de koersdatum van P0 beschikbaar kwam, toont in beide gevallen alleen ‘Kasbasis van het boekjaar is onbewezen’, waardoor de belegger de oorzaak niet kan vast…
  - middel: Resultaat 2 vraagt dat bruto-inkoop en uitgifte met reden open blijven, maar bij een snapshot met alleen netto-inkoop toont p. 1 uitsluitend ‘Bruto inkoop: brongebonden invoer ontbreekt’, waardoor de belegger niet ziet dat het nettobedrag geen afzonderlijke bruto-inkoop of uitgifte onderbouwt.
- Extra review (overgang #7870): Extra review: Build #7868 voegde geen code toe; het is de vierde bouwronde op rij zonder nieuwe code (#7857, #7860, #7863, #7868). R3-F1 is op HEAD hersteld via één gedeelde herkenning: run\_contracts.py:215, gebruikt in \_run\_input.py:261 en rapportinvoer.py:179. Servercontrole #7864 is groen. De se…

### Acceptatieproeven

- Versie `01893832a346`: AKKOORD
- Versie `c1bef9b9231f`: AKKOORD

### Eigenaarsbesluiten

- 2026-12-10 04:17:26: release geaccepteerd, archiveren gekozen

Onveilig detail, zoals een geheime waarde of een absoluut lokaal pad, is weggelaten.
