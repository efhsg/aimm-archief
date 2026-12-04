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
