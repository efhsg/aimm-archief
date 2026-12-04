# Ophalen bij sec.gov faalt: User-Agent zonder contactadres

**Status:** open
**Vastgelegd:** 4 december 2026 (vervolg op bugfix esef-tags-en-grote-jaarverslagen: ASML mist lease- en schuldposten
2021–2022; besluit Erwin: SEC-403 eerst)
**Herkomst:** aimm-dev alleen gelezen (zoekrun ASML); één proefrequest per User-Agent naar sec.gov, zonder
persoonsgegevens; geldt voor elk aandeel en elke documentbron.
**Git-basis bij onderzoek:** `2b7be13`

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

1. **Contactadres uit de configuratie.** Nieuwe variabele `AIMM_CONTACT` (een e-mailadres), alleen voor de dienst
   api, standaard leeg, in `.env.example` met uitleg en buiten Git. Is hij gezet, dan is de User-Agent
   `AIMM/<versie> (<adres>)`; leeg blijft `AIMM/<versie>`, zoals nu.
2. **Geen kopinjectie.** Een waarde die geen enkel e-mailadres is (bijvoorbeeld met spatie, regeleinde of
   haakje) laat de api niet starten, met een reden die de variabele noemt maar niet de waarde, zoals bij
   `AIMM_AI_PROVIDER`.
3. Het adres staat nergens anders: niet in logs, `artifacts/`, de API-antwoorden of de browser.
4. **Modules.** Application (configuratie en bootstrap geven het adres aan de adapter) en Evidence (de web-adapter).
   Geen importgrens wijzigt; geen migratie.
5. **Wat Erwin ziet.** Met `AIMM_CONTACT` in de `.env` van aimm-dev voegt **Rapporten zoeken** bij ASML de
   jaarverslagen 2022 en 2023 van sec.gov toe in plaats van ze over te slaan. Na het lezen tellen in Bevestiging de
   lease- en schuldposten op 31-12-2021 en 31-12-2022 en `leasebetalingen` 2021, waar die documenten ze tonen.

## Acceptatie

- Unittest web-adapter: met `AIMM_CONTACT=admin@example.org` stuurt de request `AIMM/<versie> (admin@example.org)`;
  zonder variabele `AIMM/<versie>`.
- Unittest configuratie: `admin@example.org\r\nX: y` laat de api niet starten en de reden bevat de waarde niet.
- `sh scripts/check.sh` slaagt.
- `sh scripts/verify-sec-user-agent-live.sh --acceptatie` weigert zonder `AIMM_CONTACT` in de worktree-`.env`, met
  die reden. Met het adres zet het ASML op (ESEF-identifier `724500Y6DUVHQD6OXN27`, filing 23718, geen EODHD) en
  voegt het via de URL-route
  `https://www.sec.gov/Archives/edgar/data/937966/000093796623000014/asml-20221231.htm` toe als jaarverslag: het
  document staat erin (10.203.057 bytes, tolerantie 1%) met extractie gereed, en het adres staat in geen log onder
  `artifacts/acceptatie/`. Erwin opent ASML → Documenten.

## Buiten deze opdracht

Een eigen User-Agent per host; het adres alleen naar sec.gov sturen; de vertaling van "HTTP 403" naar gewone taal
(opdracht documentenscherm); de analistinvoer voor ASML (betaalde rente, pensioen, underlying bedrijfsresultaat).
