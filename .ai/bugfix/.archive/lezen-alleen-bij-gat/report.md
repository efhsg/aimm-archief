# Documenten alleen als laatste middel voor een verplicht gat

**Status:** open
**Doel:** documenten zoeken, downloaden, bewaren en lezen is duur en ingewikkeld. AIMM doet het alleen nog
als de analyse een verplicht gegeven mist dat ESEF, SEC en EODHD niet leveren.
**Vereiste kwaliteit:** de [principes](../../../../CLAUDE.md#principes), [codestandaard](../../../../.claude/rules/coding-standards.md)
en [testing.md](../../../../.claude/rules/testing.md). KISS en YAGNI: eerst weghalen. Eén definitie van "gat"
voor zoeken en lezen; geen nieuwe UI, provider, tabel of instelling.
**Methode met bron:** geen rekenwerk. De bronvolgorde ESEF > SEC > document > EODHD (besluit D2) en de
0,5%-regel (`_confirms`, `evidence/completeness.py:717`) blijven gelden voor waarden die er zijn.
**Besluiten Erwin:** documenten zijn het laatste middel; alleen verplichte
gegevens tellen; geen automatisch nalezen, ook niet bij EODHD; een EODHD-waarde is genoeg.

## Symptoom

- Een gat telt nu voor elke leesregel in `LEESBEHOEFTE` (`analytics/leesbehoefte.py:30`), ook de niet-
  verplichte: rentelasten, leaserente, de tussentijdse opening op de peildatum en de tekstbegrippen
  `guidance`, `kapitaalbeleid` en `hoofdrisicos`. `open_requirements` krijgt `GELEZEN`
  (`application/bootstrap.py:165`), alle begrippen.
- Elk toegevoegd jaarverslag of kwartaalbericht krijgt na de extractie een AI-beurt. `Evidence.figure_request`
  (`evidence/api.py:4278`) vraagt ook nalezen (`single_source_requirements`, `completeness.py:2565`),
  verouderde eigen waarden, kwartaalopeningen (`_opening_questions`) en altijd de tekstbegrippen
  (`_text_questions`).
- Rapporten zoeken vraagt met peildatum ook perioden zonder document (`search_labels`,
  `evidence/actualiteit.py:229`) en eerder gevraagde perioden (`with_open_periods`), los van een gat.

## Resultaat

1. **Gat.** Bij een verplichte leesregel (begrip en periode, `verplicht=True`) is er een gat als een
   bruikbare waarde ontbreekt en een document die volgens de catalogus kan leveren. Eén waarde uit
   ESEF, SEC of EODHD volstaat. Eén functie bepaalt de gaten voor zoeken en lezen.
2. **Zoeken.** Rapporten zoeken vraagt alleen perioden met een gat; zonder gat eindigt het met "niets te
   zoeken". Het weegt de gestructureerde bronnen zoals ze op dat moment zijn opgeslagen.
3. **Lezen.** Elk document, ook een upload, krijgt alleen vragen over gaten in zijn perioden
   (bij onbekende periode alle gaten) plus de broncontrole (`extra`). Zonder vraag geen AI-beurt;
   het document blijft bewaard.
4. **Weghalen.** Nalezen, de lus voor verouderde eigen waarden, de kwartaalopeningsvragen, de automatische
   tekstvragen, `search_labels` en `with_open_periods` gaan weg met hun tests, voor zover ze alleen dit
   dienden. De broncontrole blijft.

**Wat Erwin daarna ziet:** bij een aandeel waarvan ESEF, SEC of EODHD de verplichte gegevens leveren, zoekt
en leest AIMM geen documenten. `aimm verbruik` toont minder `cijfers lezen` en `rapporten zoeken`. De
eerste analyse werkt zonder citaten uit tekstbegrippen.

## Meetbare acceptatie

Tests zonder database en zonder echte beurt, per regel één normaal en één faalgeval:

- **Gat:** een ontbrekend verplicht cijfer dat een document kan leveren telt mee. Slotkoers,
  optionele regels en cijfers met alleen een EODHD-waarde tellen niet mee.
- **Zoeken:** een periode met een gat wordt gezocht; een periode zonder gat niet, ook niet met peildatum.
- **Lezen:** een document over een periode zonder gat geeft een vraag zonder combinaties en teksten, dus
  geen beurt; met één gat bevat de vraag alleen dat gat.
- `sh scripts/check.sh` slaagt, net als de integratietests die `sh scripts/verify-select.sh main` noemt.

## Beoordeelbare acceptatie

- Het verslag noemt per weggehaalde vraagsoort welke code en tests verdwenen en waarom het oordeel niet
  verandert.

## Beschermde invarianten

- Een verplicht gat wordt nog steeds gezocht en gelezen; een snapshot wordt niet vaker onvolledig.
- Bronvolgorde, 0,5%-regel, broncontrole en het vastleggen van het verbruik (`evidence.ai_turns`) blijven.
- Bestaande waarnemingen, citaten en snapshots blijven staan; alleen een volgende run volgt de nieuwe regel.
- Geen AI-beurt binnen een open transactie; geen extra beurt, poging of wachttijd.

## Acceptatietest eigenaar

Erwin opent in de acceptatieomgeving Documenten van een seedaandeel zonder verplicht gat en klikt
Documenten zoeken. Hij ziet "niets te zoeken" en `aimm verbruik` telt geen nieuwe beurt.

## Reparatie

**Oorzaak.** De documentketen gebruikte alle gelezen begrippen en hun catalogusperioden.
Daardoor telde bijvoorbeeld ook de historische omzet mee. Het overzicht kent per combinatie
al de verplichting uit `LEESBEHOEFTE` en de bruikbaarheid voor een nieuw snapshot.

**Wijziging.** Zoeken, lezen en wachtredenen gebruiken nu `open_requirements` op dat overzicht.
Alleen een verplicht, onbruikbaar of ontbrekend cijfer in de kalender dat de catalogus uit een
document toestaat, staat open. De bekende periode-einden uit zoekruns en actieve waarnemingen
begrenzen de vraag. Zonder bekende periode gelden alle gaten. Zonder vraag haalt AIMM geen
passages op en slaat de bestaande lezer de modelbeurt over. De expliciete broncontrole blijft.

- **Nalezen.** `single_source_requirements` en de naleestests in `test_bevestiging.py` en
  `test_documentcijfers_integration.py` vervielen. Eén bruikbare bron volstaat. De bronvolgorde
  en de vergelijking binnen 0,5% blijven gelden voor aanwezige waarden.
- **Eigen waarden.** `without_active_figures` en de extra vragen voor verouderde waarnemingen
  vervielen. De herleestest toetst nu dat een bruikbare eigen waarde ook na een versiewijziging
  blijft staan. Een actief document verliest geen ongevraagde waarde door die wijziging.
  De tests voor herlevering gebruiken de expliciete extra vraag.
- **Kwartaalopening.** `_opening_questions`, `_document_questions`, `opening_gaps`,
  `document_opening` en de bijbehorende vraagtests in `test_kwartaalopening_document.py`
  vervielen. De tussentijdse opening is optioneel. De berekening met bewaarde standen en
  stromen blijft getest.
- **Tekst.** `_text_questions` en de automatische citaatlezing in `test_tekstbegrippen.py`
  vervielen. Citaten zijn optioneel voor de eerste analyse. De keuze van bestaande citaten
  voor het snapshot blijft getest.
- **Zoekperioden.** `search_labels`, `with_open_periods` en de tests voor vroeg gepubliceerde
  kwartalen en opnieuw zoeken in `test_kwartaalopening_document.py` en `test_documentperioden.py`
  vervielen. Publicatie en zoekgeschiedenis zeggen niets over ontbrekende verplichte cijfers.

**Bewijs.** `test_wachtende_begrippen.py` toetst zonder database of model dat alleen de
verplichte jaaromzet openstaat voor omzet, dat slotkoers en optionele posten afvallen en dat
zoeken en lezen hetzelfde gat volgen. Een ander verslag krijgt geen vraag, een upload zonder
bekende periode wel. Met alleen de EODHD-omzet blijven vragen en teksten leeg en eindigt de
zoekrun ook met peildatum en een eerder open periode met “niets te zoeken”.

### Aandelenstand en bewaarde citaten

**R1-F1.** Het jaaroverzicht laat de verplichte aandelenstand op de peildatum weg.
Zonder de optionele kwartaalvragen kon die stand ook buiten het snapshot blijven.
Zoeken en lezen gebruiken nu samen `_document_gaps`. Die functie toetst ook de
peildatumstand, met de bestaande keuze voor bevestigde standen, de EODHD-toets op
ouderdom en splitsingen en de stand uit een bruikbare opening. Ontbreekt de stand,
dan komt alleen voor dit gegeven het laatste afgesloten bruikbare kwartaal in beeld.

Een losse kwartaalstand uit SEC of een document kan het ontbrekende aantal in het
snapshot aanvullen zonder de vijf openingsposten. Voor zo'n losse stand gebruik ik
de bestaande grens voor één stand van 120 dagen en de splitsingscontrole.
`test_verplichte_aandelenstand_zonder_kwartaalopening` toetst de zoekperiode, de enige
vraag aan het kwartaalbericht en de bruikbare snapshotwaarde met haar bron. De test
dekt ook 120 en 121 dagen, SEC, intrekking, een oudere volledige opening en splitsingen.

**R1-F2.** Met de automatische tekstvragen waren ook twee controles op al bewaarde
citaten verdwenen. `test_tekstbegrippen.py` biedt die waarnemingen nu rechtstreeks aan
de opslagdubbel aan. Een citaat uit 2024 laat broncontrole over 2025 toe. Een cijfer
uit 2024 begrenst die controle wel. Na correctie van jaarverslag naar kwartaalbericht
vervallen de hoofdrisico's in Bevestiging en een nieuw snapshot, terwijl guidance
blijft meetellen. Hiervoor is geen modelbeurt nodig.

### Kwartaalkeuze en latere EODHD-import

**R2-F1.** `_quarter_shares` beperkte de vraag tot het nieuwste kwartaal, terwijl het
snapshot ook een eerdere stand kon gebruiken. Bij een ontbrekende peildatumstand geven
zoeken en lezen nu elk afgesloten kwartaal door dat aan dezelfde ouderdoms- en
splitsingsregel voldoet. De bekende perioden van het document begrenzen de leesvraag.
In `test_verplichte_aandelenstand_zonder_kwartaalopening` komen op 10 oktober zowel Q2
als Q3 in aanmerking. Q2 telt nog op dag 120 en valt af op dag 121 of na een splitsing.

**R2-F2.** Een EODHD-stand sloot de bronvergelijking voor losse kwartaalstanden uit.
Het snapshot vergelijkt nu ook bij een latere import de beschikbare standen van hetzelfde
kwartaal via `_by_source_order`. Een nieuwere kwartaalstand blijft apart van een oudere.
`test_losse_aandelenstand_blijft_leidend_na_import_voor_hetzelfde_kwartaal` toont dat
de documentwaarde 104 met haar bron behouden blijft. Bij EODHD 100 verschijnt een
afwijkingsmelding, bij 103,48 (precies 0,5%) niet. Een EODHD-stand uit Q3 blijft
leidend als het document alleen Q2 dekt.

### Bruikbaarheid van de aandelenstand

**R3-F1.** Een recente EODHD-rij sloot het gat al voordat het snapshot een
onbevestigde nul afkeurde. `_snapshot_shares` past nu de bestaande waardetoets
`_opening_value_problem` toe voor zoeken, lezen en het snapshot.
`test_verplichte_aandelenstand_zonder_kwartaalopening` toont dat een nul de
zoekperiode en de leesvraag openlaat. De snapshottest voor losse standen toont
dat een Q3-nul een nog bruikbare Q2-stand uit een document niet verdringt.

**R3-F2.** `_quarter_shares` las alleen de SEC-kwartaalfeiten. De functie neemt nu
ook de opgeslagen SEC-jaarstanden mee onder dezelfde ouderdoms-, splitsings- en
bronregels. `test_sec_jaarstand_vult_q4_en_gaat_voor_een_bewaard_kwartaalbericht`
toont dat de 10-K-stand van 31 december op 15 maart de zoek- en leesvraag wegneemt.
Bij een bewaarde documentstand van 100 kiest het snapshot de SEC-stand van 104
met balansdatum, indieningsdatum en een melding van het verschil.

### Jaarstand uit een document en opslag van een kwartaalstand

**R4-F1.** `_quarter_shares` sloot een bewaarde jaarstand uit op grond van het
periodelabel. Ik heb het filter op `period_kind` verwijderd. Voor een stand uit een
jaarverslag gelden nu dezelfde controles op balansdatum, ouderdom, splitsingen en
intrekking als voor een kwartaalstand. De test
`test_documentstand_op_jaareinde_dekt_q4_en_gaat_voor_eodhd` liet eerst zien dat
AIMM op 15 maart nog Q4 zocht. Met de jaarstand van 31 december blijven de zoekrun
en leesvraag nu leeg. Na een EODHD-import voor dezelfde datum telt de documentwaarde
104 en vermeldt het snapshot de afwijkende EODHD-waarde 100.

**R4-F2.** De tests voor de losse aandelenstand voerden de waarneming rechtstreeks
in en sloegen daardoor de validatie en opslag van het leesresultaat over. In
`test_documentcijfers_integration.py` volgt
`test_kwartaalbericht_levert_de_verplichte_aandelenstand_zonder_opening` een
geüpload Q3-bericht via de extractie en de testlezer. De test controleert de gevraagde
periode, de automatisch opgeslagen 104 miljoen aandelen in PostgreSQL en de verwijzing
naar diezelfde waarneming in het snapshot.

### Alleen positieve aandelenstanden

**R5-F1.** De tekencontrole wees negatieve standen af, maar liet een documentnul
meetellen. Daardoor bleef de Q4-vraag op 15 maart in de regressietest ten onrechte
leeg. De gedeelde broncontrole in `_source_problems` wijst nu ook nul af voor
`aandelen_uitstaand`. Valt de peildatum op de balansdatum, dan laat
`_snapshot_confirmations` een ongeldige aandelenstand de terugval op andere
bronnen en de controle op een gat niet meer blokkeren.

Ik heb `test_documentstand_op_jaareinde_dekt_q4_en_gaat_voor_eodhd` uitgebreid.
Bij nul of een negatieve stand zoekt en bevraagt AIMM Q4 zonder andere bron.
Met een EODHD-stand van 100 gebruikt het snapshot die waarde. De test dekt nul
ook op 31 december en controleert op 15 maart dat de positieve documentstand
van 104 voorrang houdt met een melding van het verschil.

### Terugval op een eerdere EODHD-stand

**R6-F1.** `_snapshot_shares` toetste alleen de nieuwste rij. Een nul in Q3
hield daardoor de bruikbare Q2-stand buiten de gatcontrole en het snapshot.
De functie doorloopt nu de al opgehaalde standen van nieuw naar oud en kiest
de eerste geldige waarde. De bestaande ouderdomsgrens en splitsingscontrole
gelden voor de datum van de kandidaat.

In `test_ongeldige_eodhd_stand_verdringt_geen_bruikbaar_kwartaal` vroeg AIMM
eerst ten onrechte Q2 op. Op 10 oktober blijven zoeken en lezen nu leeg en
neemt het snapshot de stand van 30 juni met de bijbehorende levering over.
Bij een grens van 120 dagen telt Q2 op 28 oktober nog mee. Op 29 oktober
of na een splitsing op 1 juli blijft het gat open.

### Jaaromzet en kwartaalomzet onderscheiden

**R7-F1.** De leesvraag vergeleek alleen einddatums. Daardoor vroeg AIMM een
document dat uitsluitend voor Q4 2025 was gevonden om de omzet van heel 2025.
`_document_spans` bewaart nu ook de periodesoort en begindatum uit zoekruns
en actieve cijfers. Voor een stroom vergelijkt `figure_request` de soort en
beide periodegrenzen. Bij een opgeslagen stand zonder begindatum geven soort
en balansdatum de periode aan. Voor een vraag naar een stand en voor de
expliciete broncontrole blijft de einddatum volstaan.

In `test_zoeken_en_lezen_volgen_hetzelfde_gat_ook_met_peildatum` kwam eerst
de jaaromzet terug voor Q4. De uitgebreide test controleert dat Q4 en een
afwijkende begindatum die vraag uitsluiten, dat een extra koppeling aan het
boekjaar de vraag toelaat en dat Q4 de voorraadstand op 31 december kan leveren.

### Een balansstand bewijst geen volledige verslagperiode

**R8-F1.** Bij een stroom accepteerde `figure_request` ook een ontbrekende
begindatum. Daardoor maakte een voorraadstand die als boekjaar zonder begindatum
was opgeslagen van een Q4-bericht alsnog een bron voor de jaaromzet. Voor een
stroom moeten nu zowel de begindatum als de einddatum en periodesoort overeenkomen.
Voor een stand blijft de balansdatum voldoende.

Ik heb `test_zoeken_en_lezen_volgen_hetzelfde_gat_ook_met_peildatum` uitgebreid.
Na de voorraadwaarneming vroeg AIMM eerst ten onrechte de jaaromzet op. Nu blijft
de tweede leesvraag voor Q4 leeg. Bij een koppeling aan het volledige boekjaar
vraagt AIMM nog wel de ontbrekende omzet.

<!-- promptmanager-loop-run-trace run=559 -->
### Runspoor looprun #559

Dit runspoor vat het opgeslagen bewijs van looprun #559 in PromptManager samen. Het detailbewijs staat bij die run in PromptManager, met het runnummer als sleutel, voor zover bewaard en toegankelijk. Het spoor bevat geen controlelogs, prompts of streamuitvoer, bevat geen nieuw AI-oordeel en beoordeelt of wijzigt eerdere tekst in dit verslag niet.

#### Run

- Runnummer: 559
- Keten: `Bugfix`
- Branch: `delivery/run-559-lezen-alleen-bij-gat` (bronbranch `main`)
- Gecontroleerde versie van de geaccepteerde release: inhoud `3b25c060864e`, spec `091f472d9d61`

#### Release

- Releasecommit: `d0fd48f99217`
- Mergecommit: `76762366c8a8`
- Gedeployde commit: `76762366c8a8`
- Back-upverwijzing: `[pad weggelaten] (hostpad van de Docker Engine)`
- Eerdere releases, afwijzingen en terugdraaiingen in deze run: geen

#### Controles

- Testdienst gedraaid: `sh scripts/check.sh`, `tests/test_aanbevelingsopdracht_integration.py`, `tests/test_activiteit.py`, `tests/test_boekjaren_integration.py`, `tests/test_document_delete_integration.py`, `tests/test_document_text_integration.py`, `tests/test_document_url_integration.py`, `tests/test_document_volledig_verwijderen_integration.py`, `tests/test_documentcijfers_integration.py`, `tests/test_documents_integration.py`, `tests/test_eerste_analyse_integration.py`, `tests/test_esef_import_integration.py`, `tests/test_esef_leidend_integration.py`, `tests/test_evidence_integration.py`, `tests/test_identity_integration.py`, `tests/test_import_http_integration.py`, `tests/test_keuze_snapshot_integration.py`, `tests/test_market_integration.py`, `tests/test_marktgegevens_integration.py`, `tests/test_marktinvoer_integration.py`, `tests/test_nieuwe_analyse_integration.py`, `tests/test_opening_peildatum.py`, `tests/test_reporting_identity_integration.py`, `tests/test_runopslag_integration.py`, `tests/test_sec_feiten_integration.py`, `tests/test_security_delete_integration.py`, `tests/test_seed_integration.py`, `tests/test_snapshot_analyse_verwijderen_integration.py`, `tests/test_snapshot_http_integration.py`, `tests/test_waarneming_integration.py`
- Testdienst hergebruikt van item #9560 (basis `74e4bf93ed7b`): `tests/test_bevestiging_http_integration.py`, `tests/test_herstel.py`, `tests/test_notes_integration.py`, `tests/test_onderbouwing_integration.py`, `tests/test_overzicht_integration.py`, `tests/test_sensitivity_integration.py`
- Opdracht `sh scripts/check.sh 74e4bf93ed7bc768b43b1b7e7eb4f03aeacf215d`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `3b25c060864e`, spec `091f472d9d61`
- Opdracht `docker compose run --build --rm test pytest -m integration -n auto -p no:cacheprovider tests/test_aanbevelingsopdracht_integration.py tests/test_activiteit.py tests/test_boekjaren_integration.py tests/test_document_delete_integration.py tests/test_document_text_integration.py tests/test_document_ur…`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `3b25c060864e`, spec `091f472d9d61`
- Eerdere controlerondes: 8

#### Hoofdbranch

- Hoofdbranch `4a4c7529bed9` samengevoegd vóór de review: merge `9d0029d16d3c`
- Controles op het samengevoegde resultaat (item #9529): uitkomst green
- Hoofdbranch `e6756d5456d7` samengevoegd na de acceptatie: merge `d0fd48f99217`
- Controles op het samengevoegde resultaat (item #9575): overgenomen van item #9568, de hoofdbranch bracht alleen Markdown

#### Reviews

- Reviewronde 1: rol `Bugfix: Review`, provider `codex`, model aangevraagd `gpt-6.3-astra`, uitgevoerd gpt-6.3-astra, oordeel FAIL, score 6, gecontroleerde versie inhoud `6057cc663740`, spec `091f472d9d61`, bevindingen: 2
  - hoog: Bij ontbrekende of verouderde EODHD-aandelen en een kwartaalbericht met een bruikbare aandelenstand blijft het snapshot voortaan onvolledig doordat het overzicht aandelen\_uitstaand op de peildatum uitsluit en de reparatie de kwartaalvragen verwijdert, terwijl analytics/leesbehoefte.py:72 die stand …
  - hoog: Met de automatische tekstvragen verdwijnen ook de onafhankelijke regressiecontroles voor bestaande citaten, waardoor onopgemerkt kan blijven dat een oud citaat de broncontrole tot een verkeerde periode beperkt of dat hoofdrisico’s na correctie van een jaarverslag naar kwartaalbericht in een nieuw s…
  - Tegelijk met de controles (item #9507): controles green in 86 s, review in 63 s
- Reviewronde 2: rol `Bugfix: Review`, provider `codex`, model aangevraagd `gpt-6.3-astra`, uitgevoerd gpt-6.3-astra, oordeel FAIL, score 7, gecontroleerde versie inhoud `0b77064e4475`, spec `091f472d9d61`, bevindingen: 2
  - hoog: Op 10 oktober zonder EODHD- of SEC-stand en met een gepubliceerd Q2-bericht maar nog geen Q3-bericht kiest de reparatie uitsluitend Q3, waardoor zoeken en lezen de bruikbare Q2-stand van 102 dagen oud overslaan en het snapshot onvolledig blijft, hoewel '\_quarter\_shares' diezelfde stand na opslag we…
  - hoog: Wanneer een document zonder volledige kwartaalopening 104 miljoen aandelen levert en EODHD later voor hetzelfde kwartaal 100 miljoen importeert, slaat de reparatie '\_quarter\_shares' over zodra de EODHD-stand beschikbaar is, waardoor het volgende snapshot stilzwijgend 100 miljoen gebruikt en de beur…
  - Tegelijk met de controles (item #9514): controles green in 85 s, review in 52 s
- Reviewronde 3: rol `Bugfix: Review`, provider `codex`, model aangevraagd `gpt-6.3-astra`, uitgevoerd gpt-6.3-astra, oordeel FAIL, score 7, gecontroleerde versie inhoud `dfb876f0035a`, spec `091f472d9d61`, bevindingen: 2
  - hoog: Bij een recente EODHD-kwartaalstand van nul zonder andere bruikbare aandelenstand sluit de reparatie het verplichte gat zodra '\_snapshot\_shares' een rij teruggeeft, terwijl 'unconfirmed\_supplier\_zero' diezelfde waarde uit het snapshot verwijdert, waardoor een beschikbaar kwartaalbericht niet wordt …
  - hoog: Bij een peildatum op 15 maart en een al opgeslagen SEC-jaarstand van 104 miljoen aandelen op 31 december zonder EODHD-kwartaalstand vraagt de reparatie alsnog Q4 op en kan zij een documentstand van 100 miljoen voor dezelfde balansdatum gebruiken, doordat '\_quarter\_shares' uitsluitend SEC-kwartaalfe…
  - Tegelijk met de controles (item #9521): controles green in 95 s, review in 70 s
- Reviewronde 4: rol `Bugfix: Review`, provider `codex`, model aangevraagd `gpt-6.3-astra`, uitgevoerd gpt-6.3-astra, oordeel FAIL, score 7, gecontroleerde versie inhoud `a442b81649e4`, spec `091f472d9d61`, bevindingen: 2
  - hoog: Op 15 maart met een al bewaarde documentstand van 104 miljoen aandelen voor het boekjaar tot 31 december sluit '\_quarter\_shares' die waarde uit door 'period\_kind == "kwartaal"', waardoor AIMM zonder leveranciersstand onnodig Q4 zoekt en leest en met een EODHD-stand van 100 miljoen voor dezelfde dat…
  - hoog: Met de optionele kwartaalopening verdwijnt ook de integratiecontrole die een daadwerkelijk gelezen kwartaalstand van 104 miljoen aandelen via validatie en opslag tot in het snapshot volgt, terwijl de vervangende tests de vraag afzonderlijk controleren en de waarneming rechtstreeks invoeren, zodat e…
  - Tegelijk met de controles (item #9529): controles green in 95 s, review in 70 s
- Reviewronde 5: rol `Bugfix: Review`, provider `codex`, model aangevraagd `gpt-6.3-astra`, uitgevoerd gpt-6.3-astra, oordeel FAIL, score 7, gecontroleerde versie inhoud `07da78c98c35`, spec `091f472d9d61`, bevindingen: 1
  - hoog: Bij een bewaarde jaarstand van nul aandelen op 31 december en een EODHD-stand van 100 miljoen voor dezelfde datum kiest de reparatie op 15 maart de documentnul doordat '\_opening\_value\_problem' die accepteert, waardoor de bètaberekening strandt op een niet-positieve beurswaarde ('analytics/api.py:11…
  - Tegelijk met de controles (item #9537): controles green in 94 s, review in 66 s
- Reviewronde 6: rol `Bugfix: Review`, provider `codex`, model aangevraagd `gpt-6.3-astra`, uitgevoerd gpt-6.3-astra, oordeel FAIL, score 7, gecontroleerde versie inhoud `5192cec43032`, spec `091f472d9d61`, bevindingen: 1
  - hoog: Op 10 oktober met een EODHD-stand van nul voor Q3 en 100 miljoen aandelen voor Q2 zonder splitsing controleert '\_snapshot\_shares' uitsluitend de nieuwste rij, waardoor AIMM blijkens reproductie beide kwartalen zoekt, het Q2-bericht bevraagt en het snapshot zonder aandelenstand opslaat, terwijl deze…
  - Tegelijk met de controles (item #9545): controles green in 101 s, review in 86 s
- Reviewronde 7: rol `Bugfix: Review`, provider `codex`, model aangevraagd `gpt-6.3-astra`, uitgevoerd gpt-6.3-astra, oordeel FAIL, score 7, gecontroleerde versie inhoud `8dcd9012f510`, spec `091f472d9d61`, bevindingen: 1
  - hoog: Bij een document dat uitsluitend voor Q4 2025 is gevonden en een ontbrekende jaaromzet over 2025 levert de gereproduceerde leesvraag toch netto\_omzet over 1 januari tot en met 31 december op, doordat de reparatie alleen de einddatum vergelijkt, waardoor AIMM een onnodige AI-beurt uitvoert terwijl v…
  - Tegelijk met de controles (item #9552): controles green in 112 s, review in 71 s
- Reviewronde 8: rol `Bugfix: Review`, provider `codex`, model aangevraagd `gpt-6.3-astra`, uitgevoerd gpt-6.3-astra, oordeel FAIL, score 7, gecontroleerde versie inhoud `82f0ae1ed78e`, spec `091f472d9d61`, bevindingen: 1
  - hoog: Bij een uitsluitend voor Q4 2025 gevonden kwartaalbericht vraagt AIMM na een geldige voorraadwaarneming alsnog de jaaromzet over 2025 op, doordat de reparatie de opgeslagen balansstand met periodesoort boekjaar en zonder begindatum als bewijs voor de volledige jaarperiode gebruikt, terwijl de gerep…
  - Tegelijk met de controles (item #9560): controles green in 103 s, review in 79 s
- Reviewronde 9: rol `Bugfix: Review`, provider `codex`, model aangevraagd `gpt-6.3-astra`, uitgevoerd gpt-6.3-astra, oordeel PASS, score 9, gecontroleerde versie inhoud `3b25c060864e`, spec `091f472d9d61`, bevindingen: geen bevindingen
  - Tegelijk met de controles (item #9568): controles green in 99 s, review in 78 s

#### Acceptatieproeven

- Versie `ec92179cc6ea`: AFKEUREN

#### Eigenaarsbesluiten

- 2026-12-15 02:25:33: release geaccepteerd

Onveilig detail, zoals een geheime waarde of een absoluut lokaal pad, is weggelaten.
