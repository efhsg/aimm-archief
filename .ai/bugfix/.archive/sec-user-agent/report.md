# Ophalen bij sec.gov faalt: User-Agent zonder contactadres

**Status:** open
**Vastgelegd:** 4 december 2026 (vervolg op bugfix esef-tags-en-grote-jaarverslagen: ASML mist lease- en schuldposten
2021–2022; besluit Erwin: SEC-403 eerst; specreview 293 review_1 verwerkt; run 314 gestopt na drie
herstelrondes aan randgevallen van het proefscript, acceptatie vereenvoudigd)
**Herkomst:** aimm-dev alleen gelezen (zoekrun ASML); één proefrequest per User-Agent naar sec.gov, zonder
persoonsgegevens; geldt voor elk aandeel en elke documentbron.
**Git-basis bij onderzoek:** `2b7be13`
**Voorwaarde vóór de lus:** Erwin kiest een niet-persoonlijk contactadres; een agent zet het als `AIMM_CONTACT` in de
`.env` van de hoofdmap (die van aimm-dev). Zonder adres slaagt de acceptatie niet.

## Symptoom

Rapporten zoeken voor ASML (4 december 2026, 01:59) vond voor 2022, 2023, 2026-Q2 en 2026-Q3 een document op
www.sec.gov en sloeg alle vier over met "HTTP 403". Zonder de jaarverslagen 2022 en 2023 blijven bij ASML
`leaseverplichtingen` en `bruto_schuld_zonder_leases` op 31-12-2021 en 31-12-2022 en `leasebetalingen` 2021 open.

## Oorzaak

`HttpWebSource` (`backend/src/aimm/evidence/adapters/web.py`, `_user_agent`) stuurt `AIMM/<versie>`. SEC EDGAR
vraagt van een geautomatiseerde client een User-Agent met contactgegevens en weigert anders. Proef op
`https://www.sec.gov/Archives/edgar/data/937966/000093796623000014/asml-20221231.htm`: `AIMM/0.1.0` geeft 403,
`AIMM/0.1.0 (admin@example.org)` geeft 200. De twee jaarverslagen zijn 10,2 MB en 1,4 MB, binnen
`DOCUMENT_MAX_BYTES`.

## Gewenst gedrag

1. **Contactadres uit de configuratie.** Nieuwe variabele `AIMM_CONTACT`, alleen voor de dienst api, standaard leeg,
   in `.env.example` met uitleg en buiten Git. Is hij gezet, dan is de User-Agent `AIMM/<versie> (<adres>)`; leeg
   blijft `AIMM/<versie>`, zoals nu. Het adres gaat mee naar elke host die de webbron ophaalt (URL-route, Rapporten
   zoeken, marktbronnen); `.env.example` zegt daarom dat het een niet-persoonlijk adres is.
2. **Geldige waarde.** Een geldige waarde bestaat alleen uit zichtbare ASCII-tekens, bevat precies één `@` en geen
   haakje, komma of puntkomma. Elke andere waarde laat de api niet starten, met een reden die de variabele noemt maar
   niet de waarde, zoals bij `AIMM_AI_PROVIDER`. Geen nieuwe dependency.
3. AIMM schrijft het adres nergens anders weg: niet in logs, `artifacts/`, de API-antwoorden of de browser.
4. **Acceptatieomgeving.** `.promptmanager/compose-setup.sh` neemt `AIMM_CONTACT` uit de `.env` van de hoofdmap over,
   zoals `CLAUDE_CODE_OAUTH_TOKEN`, zonder de waarde te tonen; de toelichting in `.promptmanager/acceptance-start.sh`
   en `scripts/verify-compose-setup.sh` gaan mee.
5. **Modules.** Application (configuratie en bootstrap geven het adres aan `HttpWebSource`) en Evidence (de
   web-adapter). Geen importgrens wijzigt; geen migratie. De README-regel over de User-Agent van de webbron gaat mee.
6. **Wat Erwin ziet.** Met `AIMM_CONTACT` in de `.env` van aimm-dev voegt **Rapporten zoeken** bij ASML de
   jaarverslagen 2022 en 2023 van sec.gov toe in plaats van ze over te slaan. Na het lezen tellen in Bevestiging de
   lease- en schuldposten op 31-12-2021 en 31-12-2022 en `leasebetalingen` 2021, waar die documenten ze tonen.

## Acceptatie

- Unittest web-adapter: `HttpWebSource` met contactadres `admin@example.org` stuurt
  `AIMM/<versie> (admin@example.org)`; zonder adres `AIMM/<versie>`.
- Unittest configuratie: `admin@example.org\r\nX: y` laat de api niet starten en de reden bevat de waarde niet.
- `sh scripts/verify-sec-user-agent-live.sh --acceptatie` stopt met exit 2 en de reden "AIMM_CONTACT ontbreekt" als
  de api geen niet-lege `AIMM_CONTACT` krijgt. Met het adres maakt het ASML aan (zonder ESEF- of EODHD-import) en
  voegt het via de URL-route
  `https://www.sec.gov/Archives/edgar/data/937966/000093796623000014/asml-20221231.htm` toe als jaarverslag: het
  document staat erin (10.203.057 bytes, tolerantie 1%) met extractie gereed. Het script leest of controleert de
  waarde niet zelf: geen eigen `.env`-parser, geen logzoekfunctie, en de waarde komt niet in de uitvoer. De
  geldigheid bewijst de unittest configuratie. Erwin opent ASML → Documenten.

## Buiten deze opdracht

Een eigen User-Agent per host; het adres alleen naar sec.gov sturen; een adres buiten zichtbare ASCII; bijzondere
`.env`-waarden (NUL, `$`, escapes) in het proefscript; een bron die de User-Agent terugschrijft in haar pagina; de
vertaling van "HTTP 403" naar gewone taal (opdracht documentenscherm); de analistinvoer voor ASML (betaalde rente,
pensioen, underlying bedrijfsresultaat).

## Reparatie

**Oorzaak.** `HttpWebSource._user_agent` gaf altijd `AIMM/<versie>`; er was geen manier om een contactadres mee te
sturen, dus SEC EDGAR weigerde elke request met HTTP 403.

**Wijziging.**
- Evidence: `HttpWebSource(contact=…)`; met adres is de User-Agent `AIMM/<versie> (<adres>)`, leeg blijft
  `AIMM/<versie>` (`backend/src/aimm/evidence/adapters/web.py`).
- Application: `load_contact` in `config.py` leest `AIMM_CONTACT` (leeg = geen adres) en weigert een waarde buiten
  zichtbare ASCII, zonder precies één `@`, of met een haakje (`()[]{}<>`), komma of puntkomma, met een
  `ConfigurationError` die de variabele noemt en niet de waarde. `create_app` laadt het naast `AIMM_AI_PROVIDER`
  (een fout laat de api niet starten) en geeft het via `Runtime(contact=…)` aan `HttpWebSource`.
- `compose.yaml` geeft `AIMM_CONTACT` alleen aan de dienst api; `.env.example` legt het uit (niet-persoonlijk
  adres, gaat naar elke host); README-regel over de User-Agent bijgewerkt.
- `.promptmanager/compose-setup.sh` neemt `AIMM_CONTACT` uit de `.env` van de hoofdmap over zoals
  `CLAUDE_CODE_OAUTH_TOKEN`, zonder de waarde te tonen; toelichting in `acceptance-start.sh` en
  `scripts/verify-compose-setup.sh` (met een synthetisch adres) bijgewerkt.
- Nieuw `scripts/verify-sec-user-agent-live.sh`: controleert in de api-container alleen of `AIMM_CONTACT` niet leeg
  is (exit 2, "AIMM_CONTACT ontbreekt"), maakt ASML aan zonder ESEF- of EODHD-import en voegt het jaarverslag 2022
  van sec.gov toe via de URL-route; eist extractie `gereed` en 10.203.057 bytes ± 1%.

**Bewijs.** `test_user_agent_names_the_contact_address_only_when_set` (`backend/tests/test_web_source.py`) faalt
zonder de wijziging; `test_contact_with_header_injection_is_refused_without_revealing_it`
(`backend/tests/test_config.py`) bewijst de weigering van `admin@example.org\r\nX: y` zonder de waarde. Ruff
(format, check) en mypy op de gewijzigde Python-bestanden zijn groen; `sh -n` op de gewijzigde shellscripts. Tests
niet zelf gedraaid.

### Herstelronde R1-F1

**Oorzaak.** `expect_contract` in `scripts/verify-compose-setup.sh` schreef de volledige uitvoer van
`docker compose config` naar `artifacts/.verify-compose-setup-*.out`. Die uitvoer bevat de geïnterpoleerde waarden
uit `.env` en de omgeving, dus ook `AIMM_CONTACT` (ook een geëxporteerd adres). Dat schendt Gewenst gedrag 3: het
adres komt niet in `artifacts/`.

**Wijziging.** `expect_contract` houdt de uitvoer van `docker compose config` alleen in een shellvariabele (stderr
weg), haalt daar de projectnaam uit en leegt de variabele; niets ervan komt in `$out` of het log. Dat geldt meteen
voor elke waarde die Compose interpoleert, ook de EODHD-sleutel en het Claude-token.

**Bewijs.** `expect_contract` controleert daarna dat geen van de synthetische waarden (EODHD-sleutel, token,
contactadres) in `$out` staat; met de oude code faalt die controle in de stap met `$name_b`, waar de `.env` het
synthetische adres bevat. `sh -n` op het script is in orde; het script zelf is niet gedraaid.

<!-- promptmanager-loop-run-trace run=315 -->
### Runspoor looprun #315

Dit runspoor vat het opgeslagen bewijs van looprun #315 in PromptManager samen. Het detailbewijs staat bij die run in PromptManager, met het runnummer als sleutel, voor zover bewaard en toegankelijk. Het spoor bevat geen controlelogs, prompts of streamuitvoer, bevat geen nieuw AI-oordeel en beoordeelt of wijzigt eerdere tekst in dit verslag niet.

#### Run

- Runnummer: 315
- Keten: `Bugfixlus`
- Branch: `delivery/run-315-sec-user-agent` (bronbranch `main`)
- Gecontroleerde versie van de geaccepteerde release: inhoud `6ad846c12c6e`, spec `416ece1c9c3b`

#### Release

- Releasecommit: `0111a8a440cb`
- Mergecommit: `85640afbaa72`
- Gedeployde commit: `85640afbaa72`
- Back-upverwijzing: `[pad weggelaten] (hostpad van de Docker Engine)`
- Eerdere releases, afwijzingen en terugdraaiingen in deze run: geen

#### Controles

- Testdienst gedraaid: `sh scripts/check.sh`, `sh scripts/verify-compose-setup.sh`
- Testdienst hergebruikt van item #5750 (basis `77d69bed1838`): `docker compose run --build --rm test`, `sh scripts/verify-1b.sh`, `sh scripts/verify-test-databases.sh`, `sh scripts/verify-deploy.sh`
- Opdracht `sh scripts/check.sh 77d69bed1838b8506a07ae12a8e4a5753ff3ceef`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `6ad846c12c6e`, spec `416ece1c9c3b`
- Opdracht `sh scripts/verify-compose-setup.sh`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `6ad846c12c6e`, spec `416ece1c9c3b`
- Eerdere controlerondes: 1

#### Reviews

- Reviewronde 1: rol `Bugfix: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel FAIL, score 8, gecontroleerde versie inhoud `6e44c3c8e014`, spec `416ece1c9c3b`, bevindingen: 1
  - hoog: Een geldig AIMM\_CONTACT moet buiten artifacts/ blijven, maar een proef met het synthetische adres bevestigt dat docker compose config het adres onbewerkt uitvoert en expect\_contract schrijft die uitvoer naar artifacts/.\*.out, ook als een geëxporteerd contactadres de testwaarde overschrijft.
  - Tegelijk met de controles (item #5750): controles green in 148 s, review in 145 s
- Reviewronde 2: rol `Bugfix: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel PASS, score 10, gecontroleerde versie inhoud `6ad846c12c6e`, spec `416ece1c9c3b`, bevindingen: geen bevindingen
  - Tegelijk met de controles (item #5757): controles green in 8 s, review in 39 s

#### Acceptatieproeven

- Versie `0111a8a440cb`: ONVOLLEDIG

#### Eigenaarsbesluiten

- 2026-12-04 17:29:14: release geaccepteerd

Onveilig detail, zoals een geheime waarde of een absoluut lokaal pad, is weggelaten.
