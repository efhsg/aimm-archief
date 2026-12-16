# Nieuwste editie is geen mislukte marktimport

**Status:** open
**Doel:** heeft de marktimport de nieuwste gevonden editie, dan is zij klaar, ook als die editie ouder is dan haar
grens. Erwin ziet dan een verouderde waarde met datum en grens, geen mislukking. Zoekbeurten zonder kans op een
andere uitkomst vervallen. Ahold is proefgeval; de regel geldt voor elk marktbegrip en elke valuta.
**Vereiste kwaliteit:** de [principes](../../../../CLAUDE.md#principes); KISS en YAGNI. Geen nieuwe status, tabel, bron
of ouderdomsgrens. Bestaande mechanismen: `_begrippen` (`application/marktgegevens.py`),
`market_concepts_to_refresh` en `record_market_update` (`application/evidence.py`), en `market_warnings`
(`normalization/market.py`). Dit maakt
[marktgegevens niet verouderd](../marktgegevens-niet-verouderd/report.md) af, punt 3: "geen poort, wel een
melding".
**Vastgelegd:** 16 december 2026, na de eerste marktimport van Ahold op `aimm-dev` (besluit Erwin: "Alleen
bugfixrapport"). Vereenvoudigd na lus 587: de eis om een afgewezen editie open te houden gaf in zes reviews telkens
een nieuw randgeval.

## Symptoom

Ahold (`7a0c11c7`), marktimport van 15 december 2026, 22:16:31 UTC, peildatum 15 december. De taak eindigde
`deels mislukt`: "Risicovrije rente: Geen waarde met bron geleverd; Aandelenrisicopremie: Geen waarde met bron
geleverd". Toch had beurt 1 alle vier begrippen met bron vastgelegd (22:17:44–22:17:47 UTC): rente 0,0326 en
risicopremie 0,046 uit de 17e editie van de ValueTrust-studie van 10 maart 2026, sectorbèta 0,65 en belastingtarief
0,258. Daarna volgden nog twee beurten (`evidence.ai_turns` 2 en 3), samen 278.281 invoertokens.

## Oorzaak

1. **Verouderd telt als niet geleverd.** `_begrippen` vraagt na elke beurt `market_concepts_to_refresh`: wat
   ontbreekt of verouderd is. Voor EUR is de grens van rente en risicopremie 9 maanden. Op 15 december was de editie
   van 10 maart vijf dagen te oud. De net vastgelegde waarden bleven daarom gevraagd, en wat na drie beurten
   overblijft maakt de taak `deels mislukt` of `mislukt`.
2. **De herhaling kan niets opleveren.** Op de nieuwspagina van ValueTrust (value-trust.com/news, gelezen op
   15 december) is de 17e editie de nieuwste. Levert de agent haar opnieuw, dan weigert `record_market_update`:
   "Publicatiedag is niet nieuwer dan de bestaande waarneming". Levert hij niets, dan wordt de reden "Geen waarde met
   bron geleverd".
3. **De reden misleidt.** Alleen de laatste reden per begrip blijft bewaard. Wat beurt 2 opleverde, is daarom
   onbekend.

Sinds 11 december 2026 treft dit elke marktimport met rekenvaluta EUR, tot er een nieuwere editie is. Het raakt elk
begrip waarvan de uitgever later publiceert dan de grens toelaat.

## Gewenst gedrag

1. **Is er een bruikbare waarde, dan volstaat één geslaagde zoekbeurt.** Een nieuwere editie met geldige bron wordt
   vastgelegd. Anders blijft de bestaande waarde gelden, ook als de agent niets leverde of zijn voorstel is
   afgewezen. Een waarde die deze import net vastlegde, volstaat meteen. Afwijzingen bij een bruikbare waarde
   gaan niet mee naar een volgende beurt.
2. **Alleen een ontbrekende waarde of een mislukte beurt krijgt een volgende beurt**, samen hooguit drie.
3. De taak is alleen `deels mislukt` of `mislukt` als een begrip ontbreekt of geen beurt voor dat begrip slaagde.
   Anders geldt intern `geslaagd` bij opslag en `actueel` zonder opslag.
   De verwerking van wisselkoersfouten blijft gelijk. De melding "Waarneming van … verouderd. Grens 9 maanden."
   blijft in Activiteit en snapshot staan.
4. Bij Ahold staat "Marktgegevens aanvullen" op `klaar`. Inrichten en Activiteit tonen geen fout of knop
   **Opnieuw proberen**. Bedrijfsdata noemt verouderde marktwaarden nergens actueel.

## Acceptatie

- Breid de bestaande [marktimportproeven](../../../../backend/tests/test_marktgegevens_integration.py) uit, zonder
  echte beurt of netwerk:
  - normaal geval: zonder opgeslagen waarden levert beurt 1 alle begrippen, met een EUR-rente en risicopremie ouder
    dan 9 maanden. Er is precies één beurt, de taak is `geslaagd` en de melding "verouderd" staat bij beide;
  - afgewezen editie: bij een verouderde waarde strandt een nieuwere editie op het citaat. Er is één beurt, de taak
    is `actueel` en de oude waarde blijft met de melding "verouderd" gelden;
  - faalgeval: een ontbrekend begrip krijgt drie beurten zonder geldige waarde. De taak is `mislukt` of
    `deels mislukt` met de laatste reden.
- `sh scripts/check.sh main` slaagt, net als de tests die `sh scripts/verify-select.sh main` noemt.

## Beschermde invarianten

- De ouderdomsgrenzen, de bronkeuze en de controle op bron, citaat en omzetting blijven gelijk.
- Een verouderde waarde blijft bruikbaar met voorbehoud; een ontbrekende waarde blijft ontbrekend.
- Een volgende import vraagt een verouderd begrip opnieuw, zodat een nieuwe editie vanzelf binnenkomt.
- Bestaande snapshots, analyses en taken veranderen niet.

## Buiten deze opdracht

- Afwijzingen over beurten heen bijhouden of bewaren. Strandt een nieuwere editie op haar citaat, dan volgt de
  volgende poging bij de volgende import. Dat nadeel is aanvaard (besluit Erwin, 16 december 2026).
- Nieuwe voorzieningen voor gelijktijdige imports, of voor een waarde die tijdens het zoeken wordt ingetrokken. De
  bestaande vergrendeling en hercontrole blijven.
- Een andere bron of grens voor rente en risicopremie in EUR.

## Acceptatietest eigenaar

Erwin importeert in de acceptatieomgeving bij **Ahold → Bedrijfsdata** Marktgegevens. Activiteit toont `klaar`
en meldt dat rente en risicopremie van 10 maart 2026 verouderd zijn. Bedrijfsdata toont bij Marktgegevens
geen `actueel` en in de statusregel geen "Alle datasets actueel".

## Reparatie

De import gebruikte na elke zoekbeurt dezelfde selectie als bij de start. Daardoor bleven ook
bruikbare, verouderde waarden op de zoeklijst. Bedrijfsdata bepaalde de actualiteit alleen
aan de hand van het aantal beschikbare begrippen.

Na een geslaagde beurt vraagt de import alleen nog ontbrekende begrippen. Bij een mislukte
beurt blijven de openstaande begrippen op de lijst. Een volgende import zoekt ook weer naar
verouderde waarden. Bedrijfsdata gebruikt de bestaande ouderdomsmeldingen voor de badge en
de statusregel en toont bij verouderde waarden de interne uitkomst `actueel` als `klaar`.

In `backend/tests/test_marktgegevens_integration.py` leverde de proef met vier waarden en
twee verouderde EUR-waarnemingen vóór de reparatie `deels mislukt` op. De proef controleert
nu één beurt, `geslaagd` en beide meldingen met datum en grens. De USD-proef controleert
bij een afgewezen citaat één beurt, `actueel`, behoud van de oude rente en vernieuwing bij
de volgende import. De faalproef controleert na drie beurten ook de reden per ontbrekend begrip.

### R1-F1 — Peildatum van de getoonde rente

Bedrijfsdata beoordeelde de marktwaarden op de leesdatum, terwijl Activiteit de rente op de
peildatum van de importtaak toonde. Een gedeelde rente van een dag later kon daardoor de
waarschuwing voor de getoonde rente wegnemen. `stand` gebruikt nu voor dekking en ouderdom
dezelfde taakpeildatum als Activiteit. Zonder taak blijft de leesdatum gelden.

De uitgebreide proef `test_marktimport_geldt_op_de_laatste_koersdatum` in
`backend/tests/test_marktgegevens.py` toont bij vier beschikbare begrippen het verschil.
Met de slotkoers van gisteren blijft de oude rente verouderd, ook als er vandaag een nieuwe
gedeelde rente is. Zonder slotkoers telt de rente van vandaag. Vóór de wijziging faalde
het eerste geval. Daarna slaagden beide.

### R2-F1 — Marktstand bij terugkeer naar het tabblad

Bij terugkeer las Activiteit de nieuwste taak, terwijl Bedrijfsdata de stand van de vorige
afgeronde import behield. Bedrijfsdata vergelijkt nu de starttijd van beide taken. Zodra
Activiteit een nieuwere taak meldt, leest Bedrijfsdata de marktstand opnieuw. De rente
verschijnt alleen als de starttijden overeenkomen.

De Chromium-proef `marketRefresh` in `scripts/invoerbehoud.mjs` bootst een afgeronde import
in een ander tabblad na. Bij vier beschikbare begrippen en dezelfde rente van 10 maart
verschuift de peildatum van 10 naar 15 december. Vóór de wijziging bleef de rij na terugkeer
op `actueel` staan. Daarna bleef de rente zichtbaar met `verouderd` en verdween de melding
‘Alle datasets actueel’.

### Browserproef na de notitiebronnen

`noteSources` en `marketRefresh` gebruikten hetzelfde dossier-ID. Daardoor wijzigde alleen
het fragment van de URL en hield Chromium de gegevens van Bronnentest in beeld.
`marketRefresh` heeft nu een eigen dossier-ID, zodat de browser Ahold laadt. Binnen die
proef blijft het dossier open tijdens de wisseling van peildatum.

De volledige Chromium-reeks in `scripts/invoerbehoud.mjs` slaagde op de webbuild uit deze
werkboom, met de marktproef direct na de notitiebronnen.

<!-- promptmanager-loop-run-trace run=592 -->
### Runspoor looprun #592

Dit runspoor vat het opgeslagen bewijs van looprun #592 in PromptManager samen. Het detailbewijs staat bij die run in PromptManager, met het runnummer als sleutel, voor zover bewaard en toegankelijk. Het spoor bevat geen controlelogs, prompts of streamuitvoer, bevat geen nieuw AI-oordeel en beoordeelt of wijzigt eerdere tekst in dit verslag niet.

#### Run

- Runnummer: 592
- Keten: `Bugfix`
- Branch: `delivery/run-592-marktimport-nieuwste-editie-verouderd` (bronbranch `main`)
- Gecontroleerde versie van de geaccepteerde release: inhoud `97bd7ac86568`, spec `476ec37c2794`

#### Release

- Releasecommit: `2680a9804af1`
- Mergecommit: `4549e6cf7367`
- Gedeployde commit: `4549e6cf7367`
- Back-upverwijzing: `[pad weggelaten] (hostpad van de Docker Engine)`
- Eerdere releases, afwijzingen en terugdraaiingen in deze run: geen

#### Controles

- Testdienst gedraaid: `sh scripts/check.sh`, `sh scripts/verify-invoerbehoud.sh`
- Testdienst hergebruikt van item #10003 (basis `4eb6f7f51f9c`): `tests/test_aanbevelingsopdracht_integration.py`, `tests/test_activiteit.py`, `tests/test_boekjaren_integration.py`, `tests/test_document_delete_integration.py`, `tests/test_document_text_integration.py`, `tests/test_document_url_integration.py`, `tests/test_document_volledig_verwijderen_integration.py`, `tests/test_documentcijfers_integration.py`, `tests/test_documents_integration.py`, `tests/test_eerste_analyse_integration.py`, `tests/test_esef_import_integration.py`, `tests/test_esef_leidend_integration.py`, `tests/test_evidence_integration.py`, `tests/test_identity_integration.py`, `tests/test_import_http_integration.py`, `tests/test_keuze_snapshot_integration.py`, `tests/test_market_integration.py`, `tests/test_marktgegevens_integration.py`, `tests/test_marktinvoer_integration.py`, `tests/test_nieuwe_analyse_integration.py`, `tests/test_opening_peildatum.py`, `tests/test_reporting_identity_integration.py`, `tests/test_runopslag_integration.py`, `tests/test_sec_feiten_integration.py`, `tests/test_security_delete_integration.py`, `tests/test_seed_integration.py`, `tests/test_snapshot_analyse_verwijderen_integration.py`, `tests/test_snapshot_http_integration.py`, `tests/test_waarneming_integration.py`
- Opdracht `sh scripts/check.sh 4eb6f7f51f9cfd5114a8a7e809510a77d753bd2e`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `97bd7ac86568`, spec `476ec37c2794`
- Opdracht `sh scripts/verify-invoerbehoud.sh`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `97bd7ac86568`, spec `476ec37c2794`
- Eerdere controlerondes: 3

#### Hoofdbranch

- Hoofdbranch `2e4ca02ad594` samengevoegd vóór de review: merge `63c6e0492830`
- Controles op het samengevoegde resultaat (item #10003): uitkomst red

#### Reviews

- Reviewronde 1: rol `Bugfix: Review`, provider `codex`, model aangevraagd `gpt-6.3-astra`, uitgevoerd gpt-6.3-astra, oordeel FAIL, score 8, gecontroleerde versie inhoud `f44d9f462741`, spec `476ec37c2794`, bevindingen: 1
  - hoog: Bij een laatste lokale slotkoers van 15 december en een nieuwere gedeelde rentewaarneming van 16 december bepaalt stand de actualiteit met now.date(), terwijl Activiteit de verouderde rente op taak.peildatum levert (activiteit.py:207-230 en security-dossier.tsx:194,316), waardoor Bedrijfsdata bij v…
  - Tegelijk met de controles (item #9986): controles green in 140 s, review in 42 s
- Reviewronde 2: rol `Bugfix: Review`, provider `codex`, model aangevraagd `gpt-6.3-astra`, uitgevoerd gpt-6.3-astra, oordeel FAIL, score 8, gecontroleerde versie inhoud `71525b4ca11b`, spec `476ec37c2794`, bevindingen: 1
  - hoog: Als Erwin Ahold met een actuele rente op peildatum 10 december open laat staan en in een tweede tabblad de marktimport op peildatum 15 december afrondt, vernieuwt het eerste tabblad bij terugkeer alleen Activiteit en blijft Bedrijfsdata de rente van 10 maart als actueel tonen doordat de eerder gela…
  - Tegelijk met de controles (item #9993): controles green in 46 s, review in 54 s
- Reviewronde 3: rol `Bugfix: Review`, provider `codex`, model aangevraagd `gpt-6.3-astra`, uitgevoerd gpt-6.3-astra, oordeel PASS, score 9, gecontroleerde versie inhoud `7ef668feb3c5`, spec `476ec37c2794`, bevindingen: geen bevindingen
  - Tegelijk met de controles (item #10003): controles red in 75 s, review in 36 s
- Reviewronde 4: rol `Bugfix: Review`, provider `codex`, model aangevraagd `gpt-6.3-astra`, uitgevoerd gpt-6.3-astra, oordeel PASS, score 9, gecontroleerde versie inhoud `97bd7ac86568`, spec `476ec37c2794`, bevindingen: geen bevindingen
  - Tegelijk met de controles (item #10010): controles green in 100 s, review in 25 s

#### Acceptatieproeven

- Versie `2680a9804af1`: AFKEUREN

#### Eigenaarsbesluiten

- 2026-12-16 02:22:57: release geaccepteerd

Onveilig detail, zoals een geheime waarde of een absoluut lokaal pad, is weggelaten.
