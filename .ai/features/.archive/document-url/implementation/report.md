# Document toevoegen vanaf een URL — Uitvoering (run 114)

**Spec:** [spec.md](../spec.md), SHA-256 `46a8264a…5a295da`, broncommit `d44f5fb`.
**Branch:** `delivery/run-114-document-url`, codecommit `0af1913`. Dit verslag beschrijft
alleen de bouwstap.

## Resultaat

- **Poort `WebSource`** (`evidence/api.py`) met contract `WebPage` en de fouten
  `WebSourceRefusedError` (HTTP 422) en `WebSourceUnavailableError` (HTTP 502) in
  `contracts.py`. De adapter `evidence/adapters/web.py` (`HttpWebSource`) controleert de URL
  (`http`/`https`, geen inloggegevens, hooguit 2048 tekens, geen spaties of
  besturingstekens), lost de host op en weigert als één adres niet openbaar is
  (`address_allowed`: `is_global` en geen multicast, ook IPv4 binnen IPv6). De verbinding
  gaat naar het gecontroleerde adres (`_PinnedHTTP(S)Connection`; TLS controleert op de
  hostnaam). Bij elke omleiding opnieuw; hooguit vijf; 30 seconden voor het geheel; hooguit
  `DOCUMENT_MAX_BYTES`; alleen PDF, HTML en tekst; User-Agent `AIMM/0.1.0`; geen cookies of
  proxy. Alleen `bootstrap.py` importeert de adapter (`Runtime.web_source`).
- **`html_passages`** in de nieuwe pure module `evidence/html_text.py` (extractor
  `aimm-html`, versie 1), met `html_details` voor titel en publicatiedatum (alleen precies
  één geldige `article:published_time`). Opgenomen in het importcontract "geen
  infrastructuur".
- **HTML als documenttype**: `DocumentMediaType` krijgt `text/html`; ook een upload van
  `.html` wordt zo uitgelezen. `DocumentReader` kiest `html_passages` met de bewaarde charset.
- **Migratie 0014**: `ck_documents_media_type` met `text/html`, kolom `charset` (zonder
  wijzigrecht voor `aimm_app`) en tabel `evidence.document_origins` (primaire sleutel
  document + gevraagde URL, sleutel naar `documents` zonder cascade; `aimm_app`: `SELECT,
  INSERT, DELETE`). Alleen vooruit.
- **Use-case `add_document_from_url`**: aandeel en brontype eerst (ongeldig haalt niets op),
  ophalen buiten elke transactie, daarna `prepare_web_document` en het gedeelde pad
  `_store_document` (ook gebruikt door `add_document`). Bekende inhoud krijgt de herkomst
  erbij via `Evidence.add_origin` onder een gedeelde rijvergrendeling; een intussen
  verwijderd document wordt dan nieuw. Wissen (F2.4) verwijdert de herkomst in dezelfde
  transactie.
- **HTTP**: `POST /api/v1/securities/{id}/documents/url` (eigen router), 201/200/404/422/502;
  de toegangscontrole eist hier JSON (415). `DocumentResponse.origins`, oudste eerst.
  OpenAPI en gegenereerde typen bijgewerkt.
- **Frontend**: formulier "Toevoegen vanaf URL" met brontype naast de upload; per herkomst
  de bron-URL als externe link (`rel="noopener noreferrer"`) met het ophaalmoment. De upload
  accepteert ook HTML.
- **Live-proef** `scripts/verify-document-url-live.sh` (geen regel in `verify-select.sh`).
- **Documentatie**: README (sectie Document toevoegen vanaf een URL, HTML bij Tekst van
  documenten, scripttabel), ARCHITECTURE.md (Evidence), codestandaard (Leespad).

### Keuzes binnen de spec

- De charset wordt alleen bij HTML bewaard; PDF en tekst lezen geen charset.
- `title` telt niet als passage: het is metadata, geen paginatekst.
- Een te groot antwoord geeft 422 (zoals een te groot bestand), een time-out, te veel
  omleidingen of een HTTP-fout 502.
- De download krijgt naast `attachment` en `nosniff` ook `Content-Security-Policy: sandbox`,
  voor de invariant dat AIMM geen opgehaalde HTML als pagina toont.
- Bestaande tests: naast de weggehaalde `text/html`-regel in
  `test_refusals_leave_no_metadata_and_no_file` is in `test_document_rules.py` dezelfde
  weigering van `text/html` vervangen door `image/png`. De e2e-fixture kreeg `origins: []`
  en de upload wordt binnen het formulier "Bestand toevoegen" gezocht (er zijn nu twee
  brontypevelden).

## Tests

- `tests/test_web_source.py` (zonder database, 18 gevallen): de zes interne adressen, een
  naam naar een privé-adres en een naam met een openbaar én een privé-adres worden zonder
  verbinding geweigerd; `ftp:`, inloggegevens, te lang, geen host en een spatie ook. Met
  een lokale testserver en een regel die alleen `127.0.0.1` toestaat: PDF, HTML
  (`windows-1252`) en tekst met mediatype en charset; omleiding gevolgd en een omleiding
  naar een privé-adres geweigerd zonder request; een nepresolver met eerst `127.0.0.1` en
  daarna `10.0.0.1` geeft precies één verbinding, naar `127.0.0.1`; `image/png`, te groot,
  zes omleidingen, time-out, `HTTP 404` en `HTTP 500` geven een fout zonder pagina-inhoud.
- `tests/test_html_text.py` (puur, 5): volgorde van koppen, alinea's, lijstitems en
  tabelrijen zonder script-, stijl- en andere overgeslagen tekst; `Omzet | 100`; alleen
  script geeft geen passages; charset uit document, `meta charset`, `http-equiv` en UTF-8
  met vervanging; titel en publicatiedatum.
- `tests/test_document_url_integration.py` (PostgreSQL, 7): HTML-URL 201 met herkomst en
  `bezig`, daarna `gereed`, opnieuw 200 met één herkomst, download `attachment`/`nosniff`;
  upload + URL A + URL B één document met herkomst A en B, gewijzigde inhoud op A 201 en het
  oude document ongewijzigd; ingetrokken document 200 met intrekmoment; `windows-1252` alleen
  in de header gelijk bij herextractie; 401/403/415 en drie ongeldige verzoeken zonder
  request, 422/502 en onbekend aandeel zonder document of bestand; lijst, passages,
  herextractie en `aimm bevestiging` met geblokkeerd netwerk nul requests, en wissen wist de
  herkomst; dezelfde keten met de rechten van `aimm_app`.

## Uitvoering

| Controle | Commando | Exit | Uitkomst |
|---|---|---|---|
| Laag 1 | `sh scripts/check.sh` | 0 | `LAAG 1 GESLAAGD` (201 unit-tests) |
| Integratie | `docker compose run --build --rm test` | 0 | `86 passed, 201 deselected` |
| Verify | `sh scripts/verify-1b.sh` | 0 | `ALLE CONTROLES GESLAAGD` |
| Verify | `sh scripts/verify-f2.1.sh` | 0 | `F2.1 VERIFICATIE GESLAAGD` |
| Verify | `sh scripts/verify-f2.6.sh` | 0 | `F2.6 VERIFICATIE GESLAAGD` |
| Live-proef | `sh scripts/verify-document-url-live.sh` | 0 | `VERIFICATIE GESLAAGD`, bronversie `0af1913` begin en einde, werkboom schoon |

Een eerste poging om de vier verify-scripts tegelijk te draaien faalde vóór de controles
met `no space left on device` bij het uitpakken van de Playwright-image op de gedeelde
Docker-engine; na elkaar slaagden ze alle vier. Laag 1 en de integratiesuite draaiden op
de werkboom met dezelfde inhoud als `0af1913`, vóór de commit.

Beslissende uitvoer van de live-proef:

```
STATUS 201 / MEDIATYPE application/pdf / SHA256 b4f2e280…fdae91 / EXTRACTIE gereed 111
STATUS 200 (dezelfde URL, hetzelfde document-ID)
STATUS 201 / MEDIATYPE text/html / HERKOMST https://www.rfc-editor.org/rfc/rfc9110.html titel: RFC 9110: HTTP Semantics
EXTRACTIE gereed 3460 / PASSAGE HTTP Semantics ja / PASSAGE <script nee
http://127.0.0.1:8000/health/live: STATUS 422, MELDING Het adres van de host is niet toegestaan., DOCUMENTEN 2
http://169.254.169.254/: STATUS 422, MELDING Het adres van de host is niet toegestaan., DOCUMENTEN 2
```

**Browsercontrole** (eenmalig Playwright-script in `artifacts/browser-doc-url/`, in het
Compose-project van deze worktree, daarna met `down --volumes` opgeruimd): vanuit het dossier
`https://www.rfc-editor.org/rfc/rfc2606.html` met brontype Toezichthouder toegevoegd gaf de
melding "rfc2606.html is opgehaald en toegevoegd als Toezichthouder." en de regel "Bron:
https://www.rfc-editor.org/rfc/rfc2606.html · opgehaald 10 nov 2026, 00:20" met een link
`rel="noopener noreferrer"`, `target="_blank"`. Die pagina heeft geen `<title>`, dus de naam
komt uit het URL-pad. `http://127.0.0.1:8000/health/live` toonde "Het adres van de host is
niet toegestaan." en geen nieuwe regel (1 regel). Exit 0, `BROWSERCONTROLE GESLAAGD`.

Zelfcontrole: 2 punten hersteld (Correct: een omleiding naar een niet-ASCII-pad of -host
gaf een onverwachte fout; Compleet: de e2e-fixture miste `origins`).

## Herstelronde 1

Herstel van de bevindingen R1-F1 tot en met R1-F6, in commit `c3e9a57`.

| Bevinding | Geschonden regel | Herstel |
|---|---|---|
| R1-F1 | Geen gereserveerd adres | `address_allowed` eist ook `not is_reserved`; `is_global` gaf True voor 4000::/3 en NAT64 (64:ff9b::/96) |
| R1-F2 | Eén tijdlimiet van 30 s voor het geheel | DNS draait in een thread met de resterende tijd; een wachter breekt de verbinding op de deadline af (ook TLS-handdruk en een antwoord dat de socket al bezit); een afgebroken antwoord is een time-out, nooit gedeeltelijke inhoud |
| R1-F3 | Een tabelrij is één passage met gescheiden cellen | Binnen een cel geeft alleen een blok- of tabelelement een spatie, een inline-element niets |
| R1-F4 | Idem: de cellen van de rij | Lege cellen houden hun plaats (`Omzet \| 10 \|  \| 30`); alleen een rij met alleen lege cellen vervalt |
| R1-F5 | Charset uit document, `meta` of UTF-8 met vervanging | `charset_label` accepteert alleen een codec die bytes met vervanging decodeert (dus niet `base64_codec`, `idna`, `undefined`); `_decode` valt bij een fout terug op UTF-8 |
| R1-F6 | Live-proef: exact 111 pagina's, afwijkende titel faalt | Controles op een hele regel (`grep -qxF`) |

Nieuwe dekking: drie adressen in de adrestest (`4000::1`, `64:ff9b::a00:1`, `240.0.0.1`);
een test voor tijdlimiet bij trage DNS en een druppelend HTTP/1.0-antwoord (fout binnen 1 s
bij limiet 0,3 s); een tabel met lege cel en inline-tags; drie niet-tekstcodecs als charset
en in `meta`. Vijf van deze gevallen faalden op de vorige code.

| Controle | Commando | Exit | Uitkomst |
|---|---|---|---|
| Laag 1 | `sh scripts/check.sh` | 0 | `LAAG 1 GESLAAGD` |
| Integratie | `docker compose run --build --rm test` | 0 | `86 passed, 206 deselected` |
| Verify | `sh scripts/verify-1b.sh` | — | `ALLE CONTROLES GESLAAGD` |
| Verify | `sh scripts/verify-f2.1.sh` | — | `F2.1 VERIFICATIE GESLAAGD` |
| Verify | `sh scripts/verify-f2.6.sh` | — | `F2.6 VERIFICATIE GESLAAGD` |

De verify-scripts draaiden tegelijk op `c3e9a57`; hun exitstatus is niet apart vastgelegd,
de slotregel verschijnt alleen na alle controles. HTTPS met de nieuwe TLS-verbinding:
`rfc9110.html` opgehaald (1187554 bytes), `expired.badssl.com` geweigerd met
`SSLCertVerificationError`.

Zelfcontrole: 1 punt hersteld (Correct: een afgebroken TLS-handdruk sloot de TLS-socket niet).

## Herstelronde 2

Herstel van de bevindingen R2-F1 tot en met R2-F3 in `backend/src/aimm/evidence/adapters/web.py`.

| Bevinding | Geschonden regel | Herstel |
|---|---|---|
| R2-F1 | Een afgebroken of afgekapt antwoord is nooit inhoud | `http.client` meldt een te vroeg einde bij een opgegeven lengte niet; `_read` weigert met "het antwoord is onvolledig" als er nog bytes resten (chunked gaf al `IncompleteRead`) |
| R2-F2 | Een fout heeft een eigen reden | Een omleidingsadres dat `urljoin` niet kan verwerken, wordt geweigerd met "ongeldig omleidingsadres" |
| R2-F3 | Idem | `_check_length`: alleen ASCII-cijfers; anders "de bron geeft een ongeldige Content-Length". Een getal met meer cijfers dan de grens is te groot zonder `int` aan te roepen |

Nieuwe dekking: één test met een afgebroken antwoord (Content-Length 500, 18 bytes), de
lengtes `²`, 5000 negens en `1_0`, `Location: http://[bad]/`, en precies de grens met
voorloopnullen. De test faalde op de vorige code.

| Controle | Commando | Exit | Uitkomst |
|---|---|---|---|
| Laag 1 | `sh scripts/check.sh` | 0 | `LAAG 1 GESLAAGD` |
| Integratie | `docker compose run --build --rm test` | 0 | `86 passed, 207 deselected` |

De verify-scripts zijn in deze ronde niet opnieuw gedraaid: de wijziging zit alleen in de
webadapter en zijn unittest, buiten database, migraties en frontend.

Zelfcontrole: geen.

## Herstelronde 4

Herstel van R4-F1 in `backend/src/aimm/evidence/html_text.py`.

| Bevinding | Geschonden regel | Herstel |
|---|---|---|
| R4-F1 | Zonder bewaarde charset telt alleen een echte `meta`-tag | `_META_CHARSET` herkent in dezelfde scan ook een commentaar (`<!-- … -->`, `<!-->`, `<!--->` en een niet afgesloten commentaar); alleen een `meta`-tag buiten een commentaar levert de charset |

Nieuwe dekking: `test_a_meta_charset_inside_a_comment_does_not_count` controleert titel
`Café` en passage `Omzet € 100` met een `windows-1252`-meta in een commentaar vóór de echte
`utf-8`-meta, ook na een leeg commentaar. Bij een niet afgesloten commentaar valt de
rest weg en geldt UTF-8. `HTML_EXTRACTOR_VERSION` blijft `1`: de extractor staat nog niet op `main`.

| Controle | Commando | Exit | Uitkomst |
|---|---|---|---|
| Laag 1 | `sh scripts/check.sh` | 0 | `208 passed, 86 deselected` |
| Integratie | `docker compose run --build --rm test` | 0 | `86 passed, 208 deselected` |

Zelfcontrole: geen.

## Herstelronde 8

Herstel van R8-F1 in `backend/src/aimm/evidence/html_text.py`.

| Bevinding | Geschonden regel | Herstel |
|---|---|---|
| R8-F1 | Zonder bewaarde charset geldt de charset uit de `meta`-tag | De regex `_CONTENT_CHARSET` vond `charset=` ook binnen `x-charset=`. `charset_parameter` splitst het `content` van `meta http-equiv` nu in parameters; alleen een parameter met precies de naam `charset` telt. De upload gebruikt dezelfde functie (voorheen `_charset_parameter` in `api.py`) |

Nieuwe dekking: `test_only_a_real_meta_charset_declaration_counts` controleert titel `Café`
en passage `Omzet € 100` bij `content="text/html; x-charset=windows-1252; charset=utf-8"`.
De test faalde vóór het herstel. De bewaarde charset houdt voorrang; de eerdere gevallen
(commentaar, script, `template`, `svg`, onbekende charset) blijven in dezelfde test.

| Controle | Commando | Exit | Uitkomst |
|---|---|---|---|
| Laag 1 | `sh scripts/check.sh` (`artifacts/r8-check.log`) | 0 | `209 passed, 86 deselected`, `LAAG 1 GESLAAGD` |
| Integratie | `docker compose run --build --rm test` (`artifacts/r8-integration.log`) | 0 | `86 passed, 209 deselected` |

De verify-scripts zijn niet opnieuw gedraaid: de wijziging zit in de HTML-extractie en het
uitlezen van de uploadcharset, buiten database, migraties en frontend.

Zelfcontrole: geen.

## Herstelronde 9

Herstel van R9-F1 in `backend/src/aimm/evidence/html_text.py`.

| Bevinding | Geschonden regel | Herstel |
|---|---|---|
| R9-F1 | De charset komt uit de parameter `charset` van het Content-Type (upload) of van `meta http-equiv` | `charset_parameter` splitste op elke `;`, ook binnen een aangehaalde waarde. De functie leest de parameter nu met `email.message.Message.get_param`, dezelfde parser als de web-adapter (`_media_type`). Een `;` binnen aanhalingstekens scheidt dan geen parameters, en `x-charset` telt nog steeds niet. Upload en `meta http-equiv` gebruiken dezelfde functie |

Nieuwe dekking in `test_only_a_real_meta_charset_declaration_counts`: `charset_parameter`
geeft `utf-8` voor `text/html; note="a;charset=windows-1252"; charset=utf-8`. Dat is het
uploadpad. Dezelfde waarde in `meta http-equiv` levert titel `Café` en passage
`Omzet € 100`. De oude splitsing gaf voor deze waarde `windows-1252`.

| Controle | Commando | Exit | Uitkomst |
|---|---|---|---|
| Laag 1 | `sh scripts/check.sh` (`artifacts/r9-check.log`) | 0 | `209 passed, 86 deselected`, `LAAG 1 GESLAAGD` |

De integratietests en verify-scripts zijn niet opnieuw gedraaid. De wijziging zit in het
uitlezen van de charset, buiten database, migraties en frontend.

Zelfcontrole: geen.

## Open punten

- De live-proef is na het herstel van R1-F6 niet opnieuw gedraaid; alleen `sh -n` op het
  script.

<!-- promptmanager-loop-run-trace run=114 -->
## Runspoor looprun #114

Dit runspoor vat het opgeslagen bewijs van looprun #114 in PromptManager samen. Het detailbewijs staat bij die run in PromptManager, met het runnummer als sleutel, voor zover bewaard en toegankelijk. Het spoor bevat geen controlelogs, prompts of streamuitvoer, bevat geen nieuw AI-oordeel en beoordeelt of wijzigt eerdere tekst in dit verslag niet.

### Run

- Runnummer: 114
- Keten: `Implementation loop`
- Branch: `delivery/run-114-document-url` (bronbranch `main`)
- Gecontroleerde versie van de geaccepteerde release: basiscommit `86a91acbee11`, wijzigingen `392fbcfe1716`, spec `46a8264a06b7`

### Release

- Releasecommit: `188f1f6ae8ef`
- Mergecommit: `234e5972a1aa`
- Gedeployde commit: `234e5972a1aa`
- Back-upverwijzing: `[pad weggelaten] (hostpad van de Docker Engine)`
- Eerdere releases, afwijzingen en terugdraaiingen in deze run:
  - 2026-11-10 03:02:34: eigenaar accepteerde de release

### Controles

- Opdracht `sh scripts/check.sh`: uitkomst green, exitstatus 0, gecontroleerde versie basiscommit `86a91acbee11`, wijzigingen `392fbcfe1716`, spec `46a8264a06b7`
- Opdracht `docker compose run --build --rm test`: uitkomst green, exitstatus 0, gecontroleerde versie basiscommit `86a91acbee11`, wijzigingen `392fbcfe1716`, spec `46a8264a06b7`
- Eerdere controlerondes: 9

### Reviews

- Reviewronde 1: rol `[Loop] Review`, provider `codex`, model aangevraagd `gpt-6.1-sol`, uitgevoerd gpt-6.1-sol, oordeel FAIL, score 6, gecontroleerde versie basiscommit `661953b988bb`, wijzigingen `4f53cda18c2b`, spec `46a8264a06b7`, bevindingen: 6
  - hoog: De adrescontrole accepteert gereserveerde IPv6-adressen zoals 4000::1 en 64:ff9b::a00:1 doordat is\_global hiervoor True geeft, terwijl de spec gereserveerde adressen expliciet verbiedt.
  - hoog: De totale tijdlimiet wordt niet afgedwongen tijdens DNS-resolutie en bij antwoorden waarbij connection.sock None wordt: een lokale HTTP/1.0-probe met limiet 0,15 seconde slaagde na 0,485 seconde en kan door regelmatig bytes te sturen blijven doorlopen.
  - hoog: Binnen tabelcellen voegen ook inline-tags spaties toe, waardoor \<td\>1\<strong\>00\<\[pad weggelaten\]\>\<\[pad weggelaten\]\> wordt uitgelezen als '1 00' en financiële getallen veranderen.
  - hoog: Het wegfilteren van lege tabelcellen verliest de kolompositie: een rij met 10, een lege cel en 30 onder jaarkoppen 2024, 2025 en 2026 wordt '10 | 30', waardoor de passage waarden onder het verkeerde jaar kan suggereren.
  - hoog: charset\_label accepteert Python-codecs die geen bruikbare tekstencoding zijn, waardoor een HTML-response met charset=base64\_codec aantoonbaar HTTP 500 oplevert en dezelfde waarde in een meta-tag eveneens de verwerking laat crashen.
  - hoog: De eigenaarstest gebruikt deeltekstcontroles die zowel 'EXTRACTIE gereed 1110' als de afwijkende titel 'RFC 9110: HTTP Semantics (changed)' accepteren, terwijl de spec exact 111 pagina's vereist en een afwijkende titel moet laten falen.
- Reviewronde 2: rol `[Loop] Review`, provider `codex`, model aangevraagd `gpt-6.1-sol`, uitgevoerd gpt-6.1-sol, oordeel FAIL, score 7, gecontroleerde versie basiscommit `36fbb2e93917`, wijzigingen `4f53cda18c2b`, spec `46a8264a06b7`, bevindingen: 3
  - hoog: Een lokale response met Content-Length 500 die na 18 bytes sluit wordt succesvol teruggegeven, waardoor onvolledige HTML als document kan worden opgeslagen zonder bronfout.
  - hoog: Een omleiding met Location http://\[bad\] veroorzaakt aantoonbaar een ongehanteerde ValueError in urljoin, waardoor de API HTTP 500 geeft in plaats van een gecontroleerde weigering met reden.
  - hoog: Content-Length met de waarde ² of 5000 cijfers veroorzaakt aantoonbaar een ongehanteerde ValueError bij int(length), waardoor een foutief bronantwoord HTTP 500 oplevert in plaats van een bronfout met reden.
- Reviewronde 3: rol `[Loop] Review`, provider `codex`, model aangevraagd `gpt-6.1-sol`, uitgevoerd gpt-6.1-sol, oordeel FAIL, score 7, gecontroleerde versie basiscommit `9d46a66a45aa`, wijzigingen `4f53cda18c2b`, spec `46a8264a06b7`, bevindingen: 2
  - hoog: Content-Length met 5000 voorloopnullen gevolgd door 500 passeert de lengtecontrole maar maakt response.length None, waardoor een lokale response die na 12 bytes sluit aantoonbaar succesvol wordt teruggegeven als volledige inhoud.
  - hoog: De geaccepteerde charset utf-7 decodeert \<title\>+2AA-\<\[pad weggelaten\]\>\<p\>+2AA-\<\[pad weggelaten\]\> naar losse surrogaten in titel en passages, waarop de PostgreSQL-encoder en API-serializer aantoonbaar falen in plaats van gecontroleerd te vervangen of weigeren.
- Reviewronde 4: rol `[Loop] Review`, provider `codex`, model aangevraagd `gpt-6.1-sol`, uitgevoerd gpt-6.1-sol, oordeel FAIL, score 8, gecontroleerde versie basiscommit `798d2daee44e`, wijzigingen `4f53cda18c2b`, spec `46a8264a06b7`, bevindingen: 1
  - hoog: Zonder headercharset kiest de regex ook een charset uit HTML-commentaar: een UTF-8-document met \<!-- \<meta charset="windows-1252"\> --\> vóór de echte \<meta charset="utf-8"\> levert aantoonbaar titel 'CafÃ©' en passage 'Omzet â‚¬ 100' op, waardoor titel en documenttekst verkeerd worden vastgelegd.
- Reviewronde 5: rol `[Loop] Review`, provider `codex`, model aangevraagd `gpt-6.1-sol`, uitgevoerd gpt-6.1-sol, oordeel FAIL, score 7, gecontroleerde versie basiscommit `01f7487b1eb2`, wijzigingen `4f53cda18c2b`, spec `46a8264a06b7`, bevindingen: 2
  - hoog: Zonder headercharset telt een \<meta charset="windows-1252"\> in een JavaScript-string vóór de echte UTF-8-meta ten onrechte mee, waardoor een reproduceerbare UTF-8-pagina titel 'CafÃ©' en passage 'Omzet â‚¬ 100' oplevert.
  - hoog: Een HTML-antwoord met een numerieke entiteit bestaande uit '&#', 5000 negens en ';' veroorzaakt aantoonbaar een ongehanteerde ValueError in parser.feed, waardoor de URL-route HTTP 500 geeft in plaats van gecontroleerde verwerking of weigering.
- Reviewronde 6: rol `[Loop] Review`, provider `codex`, model aangevraagd `gpt-6.1-sol`, uitgevoerd gpt-6.1-sol, oordeel FAIL, score 7, gecontroleerde versie basiscommit `1fcfb2cd4c55`, wijzigingen `4f53cda18c2b`, spec `46a8264a06b7`, bevindingen: 3
  - hoog: De charsetzoeker behandelt ook gewone meta-inhoud als encodingdeclaratie: een UTF-8-pagina met \<meta name="description" content="Uitleg over charset=windows-1252"\> vóór de echte UTF-8-meta levert aantoonbaar titel 'CafÃ©' en passage 'Omzet â‚¬ 100' op.
  - hoog: De charsetzoeker slaat template-inhoud niet over: \<template\>\<meta charset="windows-1252"\>\<\[pad weggelaten\]\> vóór de echte UTF-8-meta verandert aantoonbaar titel 'Café' en passage 'Omzet € 100' in verkeerd gedecodeerde tekst, hoewel template volgens de spec wordt overgeslagen.
  - hoog: Een lege of ongeldige Content-Type zoals 'garbage' wordt door get\_content\_type() omgezet naar text/plain en aantoonbaar door fetch en prepare\_web\_document geaccepteerd, terwijl een antwoord zonder toegestaan mediatype moet worden geweigerd.
- Reviewronde 7: rol `[Loop] Review`, provider `codex`, model aangevraagd `gpt-6.1-sol`, uitgevoerd gpt-6.1-sol, oordeel PASS, score 9, gecontroleerde versie basiscommit `5e8b2fdea166`, wijzigingen `4f53cda18c2b`, spec `46a8264a06b7`, bevindingen: geen bevindingen
- Reviewronde 8: rol `[Loop] Review`, provider `codex`, model aangevraagd `gpt-6.1-sol`, uitgevoerd gpt-6.1-sol, oordeel FAIL, score 8, gecontroleerde versie basiscommit `86a91acbee11`, wijzigingen `4f53cda18c2b`, spec `46a8264a06b7`, bevindingen: 1
  - hoog: Zonder headercharset leest de charsetzoeker bij \<meta http-equiv="Content-Type" content="text/html; x-charset=windows-1252; charset=utf-8"\> ten onrechte x-charset als encoding, waardoor een reproduceerbare UTF-8-pagina ondanks haar geldige charsetdeclaratie titel 'CafÃ©' en passage 'Omzet â‚¬ 100' …
- Reviewronde 9: rol `[Loop] Review`, provider `codex`, model aangevraagd `gpt-6.1-sol`, uitgevoerd gpt-6.1-sol, oordeel FAIL, score 8, gecontroleerde versie basiscommit `86a91acbee11`, wijzigingen `db34564bf234`, spec `46a8264a06b7`, bevindingen: 1
  - hoog: Splitsen op iedere puntkomma leest bij de geldige waarde 'text/html; note="a;charset=windows-1252"; charset=utf-8' ten onrechte windows-1252 uit de aangehaalde parameterinhoud, waardoor een reproduceerbare UTF-8-pagina via meta http-equiv titel 'CafÃ©' en passage 'Omzet â‚¬ 100' oplevert en een upl…
- Reviewronde 10: rol `[Loop] Review`, provider `codex`, model aangevraagd `gpt-6.1-sol`, uitgevoerd gpt-6.1-sol, oordeel PASS, score 9, gecontroleerde versie basiscommit `86a91acbee11`, wijzigingen `392fbcfe1716`, spec `46a8264a06b7`, bevindingen: geen bevindingen

### Acceptatieproeven

- Versie `5e8b2fdea166`: AKKOORD
- Versie `188f1f6ae8ef`: AKKOORD

### Eigenaarsbesluiten

- 2026-11-10 03:02:34: release geaccepteerd, archiveren gekozen
- 2026-11-10 03:26:03: release geaccepteerd, archiveren gekozen

Onveilig detail, zoals een geheime waarde of een absoluut lokaal pad, is weggelaten.
