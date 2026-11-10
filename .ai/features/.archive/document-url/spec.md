# Document toevoegen vanaf een URL — Herbruikbare webbron

**Status:** opgesteld op 9 november 2026 en dezelfde dag door Erwin akkoord bevonden. Op 10
november herzien na de specreview (`artifacts/spec-review/document-url/review_1/`), met het
besluit van Erwin over herkomst bij gelijke inhoud (DU-02: herkomst per URL bewaren), en
dezelfde dag opnieuw door Erwin akkoord bevonden.
**Plan:** [plan van aanpak §5](../../../../project/aimm_plan_van_aanpak.md#5-fase-2--aandelendossier-en-eerste-data-import)
(F2.4 documenten, F2.8 tekstextractie).
**Aanleiding:** een bron van buiten, zoals een webpagina of een jaarverslag op de site van de
onderneming, moet nu met de hand worden gedownload of als tekst worden geplakt. Voor
[F2.9 waarneming](../f2-9-waarneming/spec.md) moet elke waarneming een vindplaats in een
document hebben. [MVP → Documentinhoud](../../../../project/aimm_mvp.md#documentinhoud-en-kwalitatief-onderzoek)
vraagt per bron URL, ophaalmoment en, als die bekend is, de publicatiedatum. Docuchat
(`WebTextExtractor`) haalt alle tekst uit een pagina als één blok. Dat geeft geen passages,
geen herkomst en geen grenzen aan het ophalen.
**Bronnen:** [chatontwerp](../../../../project/aimm_chat_architecture.md) (webonderzoek legt
opgehaalde passages eerst in Evidence vast); [F2.4](../f2-4/spec.md);
[F2.8 tekstextractie](../f2-8-tekstextractie/spec.md);
[security](../../../../.claude/rules/security.md); [codestandaard](../../../../.claude/rules/coding-standards.md);
[testing](../../../../.claude/rules/testing.md).
**Cyclus:** [lus van PromptManager](../../../../.claude/rules/workflow.md#lus-van-promptmanager);
de voortgang staat alleen in de todo.

## Herbruikbaar, niet generiek

Herbruikbaar zijn twee onderdelen in Evidence. Ze kennen geen aandeel, document of database:

1. **De poort `WebSource`** haalt één URL veilig op. Ze geeft de bytes, het mediatype, de
   uiteindelijke URL en het ophaalmoment, of een fout met reden.
2. **De pure functie `html_passages`** maakt passages van HTML. Daarmee worden HTML-documenten
   uitgelezen, wat de herkomst ook is.

Het eerste gebruik is "document toevoegen vanaf URL", voor PDF, HTML en tekst. Webonderzoek
in fase 5 kan later dezelfde poort en hetzelfde documentpad gebruiken. De adapters van EODHD en ESEF blijven ongewijzigd; geen gedeelde HTTP-laag, geen crawler en
geen pluginstructuur.

## Resultaat

### 1. Poort `WebSource` en adapter

- **Invoer:** één URL. **Uitvoer:** gevraagde en uiteindelijke URL, mediatype, charset uit
  de response (als die er is), inhoud en ophaalmoment; anders een fout met korte reden.
- **Toegestaan:** `http` en `https`, zonder gebruikersnaam of wachtwoord in de URL, hooguit
  2048 tekens. Mediatypen `application/pdf`, `text/html` en `text/plain`; andere worden
  geweigerd.
- **Geweigerd adres.** De adapter weigert elke host die oplost naar een loopback-, privé-,
  link-local-, multicast-, gereserveerd of niet-gespecificeerd adres (IPv4 en IPv6). Hij
  controleert dat bij elke omleiding opnieuw, en verbindt met het gecontroleerde adres, zodat
  een tweede DNS-antwoord de controle niet omzeilt. Een geweigerd adres doet geen request.
- **Grenzen:** hooguit vijf omleidingen, een tijdlimiet van 30 seconden voor het geheel en
  hooguit `DOCUMENT_MAX_BYTES`; bij overschrijding stopt het lezen. Geen cookies, geen
  inloggegevens, geen JavaScript. De User-Agent is `AIMM/<versie>`, zonder contactgegevens.
- Een HTTP-fout, time-out of onbereikbare host geeft een fout met de reden (bijvoorbeeld
  `HTTP 404`), zonder inhoud van de pagina in de melding of het log.
- De adapter staat in `evidence/adapters/web.py`; alleen `application/bootstrap.py`
  importeert hem.

### 2. HTML uitlezen

- `text/html` wordt een documenttype, naast PDF en tekst. Het oorspronkelijke HTML-bestand
  wordt ongewijzigd bewaard; de extractie is altijd opnieuw te maken, zoals bij F2.8.
- `html_passages` (pure functie, extractor `aimm-html`, versie 1):
  - slaat `script`, `style`, `noscript`, `template`, `svg` en `iframe` over;
  - begint een nieuwe passage bij elk blokelement (`p`, `div`, `li`, `h1`–`h6`,
    `blockquote`, `pre`, `section`, `article`, `br`); een tabelrij is één passage, met de
    cellen gescheiden door ` | `; blokelementen binnen een cel beginnen geen nieuwe passage;
  - voegt witruimte samen, laat lege passages weg en decodeert entiteiten;
  - leest de charset die bij het document is bewaard, anders uit de `meta`-tag, anders
    UTF-8 met vervanging.
- De charset uit de response, of uit het `Content-Type` van een upload, wordt bij het
  document bewaard en is daarna niet te wijzigen. Zo geeft herextractie zonder netwerk
  dezelfde passages.
- Een pagina zonder tekst (bijvoorbeeld alleen JavaScript) krijgt `geen_tekst`, zoals een
  scan. De leesweergave van F2.8 toont de passages zonder wijziging.
- Openen van een HTML-document geeft het bestand als download (`attachment`, met
  `X-Content-Type-Options: nosniff`), nooit als pagina in AIMM.
- Ook een geüpload `.html`-bestand wordt zo uitgelezen.

### 3. Document toevoegen vanaf URL

- **Use-case:** ophalen via `WebSource` buiten elke transactie, daarna hetzelfde pad als een
  upload: controleren, hashen, wegschrijven, vastleggen en extractie starten. Brontype is
  verplicht, zoals bij een upload. Dezelfde inhoud bij hetzelfde aandeel geeft het bestaande
  document terug, ook als het is ingetrokken; brontype, bestandsnaam, charset en intrekking
  blijven dan zoals ze waren.
- **Herkomst** per gevraagde URL, nul of meer per document: gevraagde URL, uiteindelijke URL,
  ophaalmoment, titel (de `title` van een HTML-pagina) en publicatiedatum. Een upload voegt
  geen herkomst toe. Komt bekende inhoud binnen via een URL die het document nog niet heeft,
  dan krijgt het document die herkomst erbij; bestaande herkomst blijft ongewijzigd. Dezelfde
  URL opnieuw voegt niets toe; er is geen ophaalhistorie. Gewijzigde inhoud op dezelfde URL
  is een nieuw document met eigen herkomst. Een migratie voegt de herkomst en de charset toe;
  ze zijn na vastleggen niet te wijzigen. Wissen van een document (F2.4) wist ook zijn
  herkomst; intrekken (F2.9) laat haar staan.
- **Publicatiedatum:** alleen uit één geldige `article:published_time` in de pagina; anders
  onbekend. Een `<time>`-element telt niet: dat kan elke datum zijn. `Last-Modified` is geen
  publicatiedatum: de Ahold-PDF's melden 5 maart 2026, na publicatie
  ([bronregister](../../f2-7-jaarverslagaansluiting/implementation/report.md#pdf-bronpakket--7-november-2026)).
- **Bestandsnaam:** de titel, anders het laatste deel van het URL-pad, met de extensie bij
  het mediatype en de bestaande regels voor bestandsnamen.
- **HTTP:** `POST /api/v1/securities/{security_id}/documents/url` met `url`, `source_type`
  en `source_description`. `201` voor een nieuw document, `200` voor een bestaand; `404` bij
  een onbekend aandeel; `422` bij een ongeldige of geweigerde URL of een niet-ondersteund
  mediatype; `502` als de bron niet bereikbaar is of een fout geeft, met de reden.
  `DocumentResponse` krijgt de herkomst als lijst, oudste eerst. OpenAPI en de gegenereerde
  typen volgen.
- **Toegang:** de route valt onder de bestaande toegang ([implementatieplan §6](../../../../project/aimm_implementation_plan.md#6-single-user-toegang-fase-1b)):
  zonder geldige toegang `401`, met een sessiecookie en een andere Origin `403`, en als
  JSON-POST zonder `application/json` `415`. In die gevallen wordt niets opgehaald.
- **Frontend:** bij de documenten van het dossier een veld "Toevoegen vanaf URL" naast de
  upload, met dezelfde keuze van brontype. Een document met herkomst toont per herkomst de
  bron-URL als externe link (`rel="noopener noreferrer"`) en het ophaalmoment.

### 4. Documentatie

- De README beschrijft toevoegen vanaf URL en de grenzen van het ophalen.
- ARCHITECTURE.md noemt de poort `WebSource` en `html_passages` bij Evidence.
- De codestandaard, Leespad voor bedrijfsdata, noemt dat alleen deze expliciete handeling
  een URL ophaalt.

## Meetbare acceptatie

1. `sh scripts/check.sh` eindigt met exit 0 (`LAAG 1 GESLAAGD`);
   `docker compose run --build --rm test` eindigt met exit 0; de controles uit
   `sh scripts/verify-select.sh` eindigen met exit 0.
2. **Adrescontrole** (puur of met een nepresolver): `127.0.0.1`, `::1`, `10.0.0.1`,
   `192.168.1.1`, `169.254.169.254`, `fd00::1` en een naam die daarnaar oplost worden
   geweigerd zonder verbinding. Een omleiding van een toegestaan naar een geweigerd adres
   wordt geweigerd. Geeft een nepresolver eerst een toegestaan en daarna een privé-adres,
   dan gaat de verbinding alleen naar het gecontroleerde adres; het privé-adres krijgt geen
   verbinding. Een URL met `ftp:`, met inloggegevens of langer dan 2048 tekens wordt
   geweigerd.
3. **Adapter** (met een lokale testserver en een testregel die alleen dat adres toestaat):
   een PDF, een HTML- en een tekstantwoord komen terug met mediatype en charset; een ander
   mediatype, een te groot antwoord, zes omleidingen, een time-out en `HTTP 404` geven elk een
   fout met reden.
4. **`html_passages`** (puur): koppen, alinea's, lijstitems en tabelrijen worden aparte
   passages in volgorde; `<table><tr><td><p>Omzet</p></td><td><div>100</div></td></tr></table>`
   geeft precies één passage `Omzet | 100`; script- en stijltekst komt niet voor; entiteiten
   zijn gedecodeerd;
   een pagina met alleen een script geeft geen passages; Windows-1252 met charset uit de
   response en UTF-8 uit de `meta`-tag worden juist gelezen.
5. **Use-case en HTTP** (integratie, nepbron): een HTML-URL geeft `201`, een document van
   type `text/html` met herkomst en extractie `bezig`, zoals een upload; daarna wordt de
   extractie `gereed`. Dezelfde URL opnieuw geeft `200`, hetzelfde document en één herkomst.
   Dezelfde inhoud eerst als upload, daarna via URL A en via URL B geeft steeds hetzelfde
   document-ID, met daarna precies de herkomst van A en B. Gewijzigde inhoud op URL A geeft
   `201` en een nieuw document; het oude document en zijn herkomst blijven gelijk. De inhoud
   van een ingetrokken document via een URL geeft `200` met het intrekmoment. Een
   HTML-antwoord met `charset=windows-1252` alleen in de header en de tekst `café €` geeft
   bij de eerste extractie en bij herextractie dezelfde passages. Zonder toegang, met een
   andere Origin of zonder `application/json` volgt `401`, `403` of `415`, zonder request naar
   de nepbron en zonder document; een geweigerde URL geeft `422` en een onbereikbare bron `502`, in
   beide gevallen zonder document of bestand. Openen van het HTML-document geeft
   `attachment` en `nosniff`.
6. **Leespad:** documentlijst, leesweergave, herextractie en `aimm bevestiging` doen nul
   webrequests (geblokkeerd netwerk).
7. Bestaande tests voor uploaden, corrigeren van het brontype, verwijderen, intrekken en
   extractie blijven groen. Alleen de weigering van `text/html` in
   `test_refusals_leave_no_metadata_and_no_file` vervalt, omdat HTML nu wordt geaccepteerd.
8. **Korte browsercontrole** ([testing](../../../../.claude/rules/testing.md#proportioneel-testen))
   in een wegwerpproject: vanuit het dossier een URL met brontype toevoegen toont het document
   met bron-URL (externe link) en ophaalmoment; een geweigerde URL toont een begrijpelijke
   melding en geen nieuwe documentregel. Het verslag noemt de uitkomst.

## Beoordeelbare acceptatie

- `WebSource` en `html_passages` kennen geen aandeel, document, database of FastAPI.
- Toevoegen vanaf URL hergebruikt het bestaande documentpad; er is geen tweede
  opslag- of extractieroute.
- De adresbeveiliging zit in de adapter, op één plek, en geldt voor elke omleiding.
- Tests toetsen onderscheidend gedrag (adrescontrole, grenzen, passages, herkomst,
  ontdubbeling), geen implementatiedetails.

## Beschermde invarianten

- Alleen de expliciete handeling "toevoegen vanaf URL" haalt iets op; geen lees-, extractie-
  of analysepad doet een webrequest.
- Inhoud, charset en vastgelegde herkomst van een document blijven ongewijzigd; herkomst
  komt er alleen bij. Brontype en
  omschrijving blijven corrigeerbaar (F2.8); verwijderen en intrekken volgen F2.4 en F2.9.
- AIMM toont geen opgehaalde HTML als pagina.
- Geen inhoud van een opgehaalde pagina in logs of foutmeldingen.
- Schema `evidence` krijgt geen nieuwe wijzig- of wishandeling; de bestaande (brontype
  corrigeren, wissen en intrekken) blijven gelijk, behalve dat wissen ook de herkomst wist.
  De migratie is uitsluitend vooruit.
- De beschermde paden uit `.ai/loop.json` blijven ongewijzigd.

## Acceptatietest eigenaar

1. Draai in de werkboom van de deliverybranch:

   ```bash
   sh scripts/verify-document-url-live.sh
   ```

   Een nieuwe live-proef op `verify-lib.sh`, alleen op aanvraag, in een eigen wegwerpproject;
   nooit aimm-dev. Geen sleutel en geen betaalde request. Het script maakt een effect aan en
   controleert via de API:
   - de officiële Ahold-PDF *Financial statements and sustainability notes* 2025
     (`https://media.aholddelhaize.com/media/xiknotj4/financial-statements-and-sustainability-notes.pdf`)
     geeft `201`, mediatype `application/pdf`, SHA-256
     `b4f2e280c883925ef8f6650f40832d53bb51363a495fcc40198ffe5d90fdae91`, en na wachten
     extractie `gereed` met 111 pagina's; dezelfde URL opnieuw geeft `200` met hetzelfde document-ID;
   - de HTML-pagina `https://www.rfc-editor.org/rfc/rfc9110.html` geeft `201`, mediatype
     `text/html`, titel `RFC 9110: HTTP Semantics`, na wachten extractie `gereed`, en een passage met
     `HTTP Semantics`; geen passage bevat `<script`;
   - `http://127.0.0.1:8000/health/live` en `http://169.254.169.254/` geven `422`, zonder
     document.

   Verwacht: exit 0 en `VERIFICATIE GESLAAGD`; het log bevat de bronversie (begin en einde
   gelijk, werkboom schoon) en alle uitkomsten hierboven.

Akkoord als de stap exit 0 geeft. Wijkt de hash van de PDF of de titel van de RFC af, dan
faalt de proef met de afwijkende waarde in het log; Erwin beoordeelt dan of de verwachting
moet worden bijgewerkt. Het script krijgt in dezelfde commit geen regel in
`verify-select.sh` (naamregel voor live-proeven).

## Buiten deze opdracht

- Webonderzoek door AI (fase 5) en het zoeken naar URL's.
- Meer dan één URL per keer, het volgen van links en het automatisch of periodiek opnieuw
  ophalen van een pagina.
- Pagina's die JavaScript of een login nodig hebben.
- Een andere import (EODHD, ESEF) via `WebSource` laten lopen.
- Afbeeldingen en andere mediatypen.
