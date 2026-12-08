# Marktgegevens buiten EUR

**Status:** open
**Doel:** een aandeel met een andere rekenvaluta dan EUR of USD krijgt marktgegevens, zodat de eerste analyse een
prijsoordeel geeft. Nu weigert die voor Novo Nordisk (DKK): "Marktgegevens ontbreken: Risicovrije rente,
Aandelenrisicopremie, Impliciet indexrendement". Dat geldt voor elke valuta, niet alleen DKK.
**Vereiste kwaliteit:** de [principes](../../../../CLAUDE.md#principes); KISS en YAGNI (besluit Erwin). Bestaande
mechanismen: `_bronvoorbeeld`, `vraag` en `DEFINITIES` in `backend/src/aimm/application/marktgegevens.py`, de
marktinvoer in `backend/src/aimm/analytics/marktinvoer.py` en `MARKET_CONCEPTS`. Geen nieuwe bron in code, geen
nieuwe module, geen nieuw scherm. Specreview 293 review_1 verwerkt.
**Vastgelegd:** 8 december 2026, na de proef met Novo Nordisk (besluit Erwin: "Bugfix zo schrijven").

## Symptoom

De marktimport van Novo vulde belastingtarief (0,22) en sectorbèta (0,96), maar niet de drie begrippen per valuta.
Codex stelde voor risicovrije rente en aandelenrisicopremie een PwC-studie over de Finse markt voor
(`https://www.pwc.fi/fi/tiedostot/equity-market-risk-premium-on-the-finnish-stock-market-2026-10.pdf`): HTTP 403 van
de CDN (Akamai), ook met `AIMM_CONTACT`, en bovendien een EUR-markt. Voor het impliciete indexrendement leverde
Codex niets.

## Oorzaak

1. `_bronvoorbeeld` geeft alleen bij EUR een voorbeeld (ValueTrust); bij elke andere valuta zoekt Codex zonder
   houvast.
2. De vraag zegt niet dat een host die met 403 of 401 weigert AIMM blokkeert, en niet dat markt en index van de bron
   bij de gevraagde valuta moeten horen.
3. Het impliciete indexrendement is een eigen zoekbegrip, terwijl het volgens de gangbare definitie (Damodaran,
   `histimpl.html`: impliciete premie = impliciet rendement − staatsobligatierente) volgt uit risicovrije rente en
   aandelenrisicopremie.

## Gewenst gedrag

1. **Impliciet indexrendement afgeleid.** `impliciet_indexrendement` gaat uit `MARKET_CONCEPTS`: de marktimport zoekt
   het niet meer, het telt niet meer als ontbrekend en een nieuw snapshot selecteert het niet meer. De marktinvoer
   gebruikt een waarde alleen als een bestaand snapshot haar al bevat (herhaalbaarheid); anders leidt ze het af als
   risicovrije rente + aandelenrisicopremie uit hetzelfde snapshot, met als reden "verwacht marktrendement =
   risicovrije rente + impliciete aandelenrisicopremie", beide bronnen en de laatste van hun twee peildata. De
   zoekvraag en de definitie van het indexrendement in `marktgegevens.py` (ValueTrust-zoekvraag en `DEFINITIES`)
   gaan weg, en de rij van het begrip in MVP A.8 noemt de afleiding.
2. **Impliciete aandelenrisicopremie.** `DEFINITIES["erp"]` eist een impliciete premie op dezelfde basis als de
   risicovrije rente, geen historische of enquêtepremie; alleen dan is rf + ERP het impliciete marktrendement.
3. **Bronvoorbeeld voor elke valuta behalve EUR (ook USD).** `_bronvoorbeeld` noemt voor de aandelenrisicopremie
   Damodarans landentabel `https://pages.stern.nyu.edu/~adamodar/New_Home_Page/datafile/ctryprem.html` (kolom Equity
   Risk Premium, rij van het land van de valuta) en voor de risicovrije rente het rendement van de 10-jaars
   staatsobligatie in die valuta bij de centrale bank of het statistiekbureau van het land. EUR houdt ValueTrust.
4. **Twee zinnen in de vraag:** een weigering met HTTP 403 of 401 betekent dat de host AIMM blokkeert, kies dan een
   andere host; markt en index van de bron horen bij de gevraagde valuta.
5. **Wat Erwin daarna ziet:** de marktimport vraagt vier begrippen in plaats van vijf; bij een aandeel buiten EUR kan
   ze risicovrije rente en aandelenrisicopremie vullen, en de analyse toont het indexrendement met de reden
   "verwacht marktrendement = risicovrije rente + impliciete aandelenrisicopremie".

## Acceptatie

- Eén rekenkerntest: zonder indexrendement in het snapshot geeft de marktinvoer rf + ERP met die reden; met een
  opgeslagen waarde blijft die staan.
- Bestaande tests in `backend/tests/test_marktgegevens.py` tonen dat de import het begrip niet meer vraagt (de
  importtest telt vier begrippen) en dat het in de weigering niet meer als ontbrekend staat; geen nieuwe test.
- `sh scripts/check.sh` slaagt, net als de integratietests die `sh scripts/verify-select.sh main` noemt.

## Beschermde invarianten

- EUR houdt zijn bronvoorbeeld (ValueTrust).
- Bestaande snapshots en analyses geven dezelfde uitkomst bij herhalen.
- Belastingtarief en sectorbèta veranderen niet.

## Buiten deze opdracht

- Een vaste rentebron per valuta in code (bijvoorbeeld ECB of OECD).
- Een aparte bron voor het impliciete indexrendement.
- De marktimport van Novo Nordisk na de release: die draait Claude Code daarna los, als waarneming; een bron die Codex
  kiest, kan alsnog weigeren.

## Reparatie

- De gedeelde marktbegrippenlijst maakte het impliciete indexrendement een aparte zoekopdracht en een
  vereiste snapshotwaarde. Buiten EUR miste de zoekvraag bronvoorbeelden voor rente en premie en
  aanwijzingen over geblokkeerde hosts en de vereiste valuta van markt en index.
- Marktimport en nieuwe snapshots gebruiken vier marktbegrippen. Bij de analyse blijft een opgeslagen
  indexrendement gelden. Anders telt de marktinvoer rente en impliciete premie uit hetzelfde snapshot
  op, met de afleidingsreden, beide bronnen en de laatste peildatum. De zoekvraag gebruikt ValueTrust
  voor EUR en de landentabel en 10-jaars staatsobligatie als voorbeelden voor andere valuta. Ze vraagt
  om een impliciete premie op dezelfde basis als de rente en om een andere host na HTTP 403 of 401.
- De toegevoegde rekenkerntest controleert de som, reden, beide bronnen en peildatum. De bestaande
  rekenkerntest controleert de opgeslagen waarde. De aangepaste importtests controleren vier
  marktbegrippen en de weigering zonder ontbrekend indexrendement.

- Bedrijfsdata vergeleek het aantal beschikbare marktbegrippen nog met vijf. De status en de
  teller gebruiken nu beide vier als totaal. De bestaande browserproef voor Bedrijfsdata
  controleert na de import dat de rij vier van vier begrippen toont en het label ‘ontbreekt’
  weglaat.
- De Ahold-ketenproef verwachtte naast de juiste set sleutels nog vijf waarnemingen. De
  bestaande assert gebruikt nu de grootte van `MARKET_KEYS` en vergelijkt de sleutels met
  die set. Zo geldt precies één waarneming per marktbegrip. De stapteksten noemen vier
  marktbegrippen.

<!-- promptmanager-loop-run-trace run=359 -->
### Runspoor looprun #359

Dit runspoor vat het opgeslagen bewijs van looprun #359 in PromptManager samen. Het detailbewijs staat bij die run in PromptManager, met het runnummer als sleutel, voor zover bewaard en toegankelijk. Het spoor bevat geen controlelogs, prompts of streamuitvoer, bevat geen nieuw AI-oordeel en beoordeelt of wijzigt eerdere tekst in dit verslag niet.

#### Run

- Runnummer: 359
- Keten: `Bugfixlus`
- Branch: `delivery/run-359-marktgegevens-buiten-eur` (bronbranch `main`)
- Gecontroleerde versie van de geaccepteerde release: inhoud `2453c845c3d9`, spec `9d4fa23104f1`

#### Release

- Releasecommit: `87cb8da2a4e3`
- Mergecommit: `92ba65c2695b`
- Gedeployde commit: `92ba65c2695b`
- Back-upverwijzing: `[pad weggelaten] (hostpad van de Docker Engine)`
- Eerdere releases, afwijzingen en terugdraaiingen in deze run: geen

#### Controles

- Testdienst gedraaid: `sh scripts/check.sh`, `sh scripts/verify-invoerbehoud.sh`
- Testdienst hergebruikt van item #6718 (basis `61ee2a672596`): `tests/test_aanbevelingsopdracht_integration.py`, `tests/test_boekjaren_integration.py`, `tests/test_document_delete_integration.py`, `tests/test_document_text_integration.py`, `tests/test_document_url_integration.py`, `tests/test_document_volledig_verwijderen_integration.py`, `tests/test_documentcijfers_integration.py`, `tests/test_documents_integration.py`, `tests/test_eerste_analyse_integration.py`, `tests/test_esef_import_integration.py`, `tests/test_esef_leidend_integration.py`, `tests/test_evidence_integration.py`, `tests/test_identity_integration.py`, `tests/test_import_http_integration.py`, `tests/test_keuze_snapshot_integration.py`, `tests/test_market_integration.py`, `tests/test_marktgegevens_integration.py`, `tests/test_marktinvoer_integration.py`, `tests/test_nieuwe_analyse_integration.py`, `tests/test_reporting_identity_integration.py`, `tests/test_runopslag_integration.py`, `tests/test_sec_feiten_integration.py`, `tests/test_security_delete_integration.py`, `tests/test_seed_integration.py`, `tests/test_sensitivity_integration.py`, `tests/test_snapshot_analyse_verwijderen_integration.py`, `tests/test_snapshot_http_integration.py`, `tests/test_waarneming_integration.py`
- Opdracht `sh scripts/check.sh 61ee2a67259683c697c64d3240b704059c950daf`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `2453c845c3d9`, spec `9d4fa23104f1`
- Opdracht `sh scripts/verify-invoerbehoud.sh`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `2453c845c3d9`, spec `9d4fa23104f1`
- Eerdere controlerondes: 1

#### Reviews

- Reviewronde 1: rol `Bugfix: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel FAIL, score 5, gecontroleerde versie inhoud `2ebc19925b17`, spec `9d4fa23104f1`, bevindingen: 3
  - hoog: Na een geslaagde marktimport hoort Bedrijfsdata alle vier begrippen als actueel te tonen, maar met de nieuwe API-uitkomst van vier geeft de bestaande vergelijking met vijf de status ‘ontbreekt’ en de tekst ‘4 van 5 begrippen’.
  - hoog: De bestaande Ahold-ketenproef hoort na een geslaagde import de volledige set van vier marktwaarnemingen te accepteren, maar de uitgevoerde assert met precies de vier actuele 'MARKET\_KEYS' geeft 'False' doordat hij nog vijf waarnemingen eist.
  - middel: Voor Novo Nordisk botst het landentabelvoorbeeld uit punt 3 met punten 2 en 4, omdat de voorgeschreven Deense tabelrij 4,23% ontleent aan de Amerikaanse S&P 500 en dus geen impliciete premie van een DKK-index op dezelfde basis als de Deense rente levert. \[Damodarans tabel en methode\](https://pages.…
  - Tegelijk met de controles (item #6718): controles green in 56 s, review in 185 s
- Reviewronde 2: rol `Bugfix: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel PASS, score 8, gecontroleerde versie inhoud `2453c845c3d9`, spec `9d4fa23104f1`, bevindingen: 1
  - middel: Bij de bronkeuze voor Novo Nordisk botst punt 3 van het rapport met punten 2 en 4, omdat de voorgeschreven Deense tabelrij 4,23% overneemt van de op de S&P 500 gebaseerde premie voor ontwikkelde markten en daarmee geen impliciete premie levert van een DKK-index op dezelfde basis als de Deense rente…
  - Tegelijk met de controles (item #6725): controles green in 73 s, review in 76 s

#### Acceptatieproeven

- Versie `87cb8da2a4e3`: ONVOLLEDIG

#### Eigenaarsbesluiten

- 2026-12-08 04:37:22: release geaccepteerd

Onveilig detail, zoals een geheime waarde of een absoluut lokaal pad, is weggelaten.
