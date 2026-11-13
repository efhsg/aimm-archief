# Herstelverslag F2.6 importknop — P1-F1 en P2-F1

## P1-F1: omzetselectie

Deze stap herstelt de omzetcontrole in `scripts/import-dossier.mjs` voor spec-SHA-256
`03e384fa0787effb1bfce91a3c7160fc0be4f37eb08a590a38a681e050e232b2`.
Startversie: `195cfd3b1e124906d3cf4365c54d5a33cbd73b91`.

## Oorzaak en wijziging

De eerste lijstregel met tekst `netto_omzet` is een kalenderlacune: die somt ook
concepten op. De bestaande browseruitvoer bevat de juiste omzet verderop.
De controle kiest nu de bestaande toegankelijke naam van de combinatie voor
boekjaar 2025 met de voorgeschreven datums. Binnen die combinatie controleert
zij uitsluitend het ESEF-bedrag. Zowel de bestaande bedragweergave (inclusief
optionele nuldecimalen) als de numerieke waarde 92352000000 EUR worden getoetst.
Er vindt geen afronding of omzetting naar miljoenen plaats.

Gewijzigd: `scripts/import-dossier.mjs` en dit verslag. Geen productcode,
migratie, dependency, beschermd pad of todo gewijzigd. De geaccepteerde spec
behoudt haar SHA-256.

## Uitvoering

`sh scripts/verify-select.sh 195cfd3b1e124906d3cf4365c54d5a33cbd73b91`
selecteert alleen `sh scripts/check.sh` (exit 0). Die algemene controle en de
integratiesuite blijven volgens de lusregels bij de server.

`node --check scripts/import-dossier.mjs` en `git diff --check`: exit 0.
Log: `artifacts/p1-f1-static.log`.

Zelfcontrole: kalenderlacune, omzetrij en geneste bronregels nagelopen;
de locator gebruikt het bestaande aria-label en onderscheidt ESEF van EODHD.


## Gerichte Chromium-regressie

Commando: `PLAYWRIGHT_BROWSERS_PATH=/opt/ms-playwright node artifacts/p1-f1-browser-regression.mjs`.
Exit 0; log: `artifacts/p1-f1-browser-regression.log`.
De controle voert het omzetblok uit de oude en gewijzigde scripts uit op een
klein HTML-geval met de bestaande lijststructuur en toegankelijke naam.
Dit is een gerichte browsercontrole, geen volledige importdoorloop.

Beslissende uitvoer:

```text
OUD: omzetcontrole faalt op eerdere kalenderlacune ondanks aanwezige juiste omzet
NIEUW: juiste ESEF-omzet slaagt: 92.352.000.000 EUR
NIEUW: juiste ESEF-omzet slaagt: 92.352.000.000,00 EUR
NIEUW: verkeerde ESEF-omzet afgewezen ondanks juiste EODHD-waarde: 92.352.000.001 EUR
NIEUW: verkeerde ESEF-omzet afgewezen ondanks juiste EODHD-waarde: 92.352.000.000,01 EUR
NIEUW: verkeerde ESEF-omzet afgewezen ondanks juiste EODHD-waarde: 92.352 EUR
```

Open uitvoering: `sh scripts/verify-f2.6-live.sh` is in deze bouwstap niet gedraaid.
`.claude/rules/testing.md` laat in de lus de stappen en live-scripts uit de
Acceptatietest eigenaar bij de server. Exit 0 van de volledige droge én echte
importdoorloop is hiermee nog niet bewezen. De algemene servercontroles zijn
in deze stap evenmin uitgevoerd.

## P2-F1: quotumlezing via /api/user

Startversie: `db04b8800cf985c60ba1ffca101fa1bd0e8b1871`. Afzonderlijk van P1-F1.

### Oorzaak en wijziging

De echte run faalde in stap 11 direct met `gebruik niet leesbaar (ValueError)`
(`artifacts/verify-f2.6-live-20261113T013814Z.log`). Met een sleutel leest Compose
`docker/eodhd-search.env` voor de api-container. Dat bestand zet
`EODHD_BASE_URL=${EODHD_BASE_URL:-}`; de echte run ontzet de variabele, dus de
container krijgt een lege waarde. De quotumlezing gebruikte
`os.environ.get("EODHD_BASE_URL", default)`. Die levert bij een lege waarde `""`,
zodat `urlopen("/user?…")` faalt met `ValueError: unknown url type`. Er ging dus
geen request naar EODHD. De droge run geeft de variabele expliciet door en bleef
daardoor groen.

Wijziging in `scripts/verify-f2.6-live.sh`: `base = os.environ.get("EODHD_BASE_URL")
or "https://eodhd.com/api"`. Dat volgt dezelfde afspraak als `load_eodhd_settings`
in `backend/src/aimm/application/config.py`: leeg betekent de standaard. Verder
ongewijzigd: de quotumstanden met datum vóór en na, de dagwisselcontrole, de grens
van vijf datarequests en de foutmelding zonder sleutel of persoonsgegevens. Geen
productcode, migratie, spec, beschermd pad of todo gewijzigd.

### Uitvoering

- Gerichte proef: `sh artifacts/p2-f1-proof/proof.sh`, exit 0; log
  `artifacts/p2-f1-proof/proof.log`. Die voert de `usage_code` van HEAD en van de
  worktree uit met een gestubde `urlopen` (geen netwerk) en een synthetische sleutel.
  Daarna roept ze de echte `urlopen` aan op de foutieve URL.
- `sh -n scripts/verify-f2.6-live.sh`: exit 0. `shellcheck` is hier niet geïnstalleerd.
- `sh scripts/verify-select.sh db04b8800cf985c60ba1ffca101fa1bd0e8b1871` selecteert
  alleen `sh scripts/check.sh`; die controle blijft bij de server.

Beslissende uitvoer:

```text
HEAD / leeg: URL /user CALLS 0 datum 2026-11-13 daglimiet 100000
HEAD / ontbreekt: URL https://eodhd.com/api/user CALLS 0 datum 2026-11-13 daglimiet 100000
HEAD / gezet: URL http://nep:8080/api/user CALLS 0 datum 2026-11-13 daglimiet 100000
worktree / leeg: URL https://eodhd.com/api/user CALLS 0 datum 2026-11-13 daglimiet 100000
worktree / ontbreekt: URL https://eodhd.com/api/user CALLS 0 datum 2026-11-13 daglimiet 100000
worktree / gezet: URL http://nep:8080/api/user CALLS 0 datum 2026-11-13 daglimiet 100000
echte urlopen op /user: ValueError unknown url type
```

Zelfcontrole: geen nieuwe punten. Andere lezers van `EODHD_BASE_URL` in `scripts/` en
`backend/src` behandelen een lege waarde al als standaard.

Open uitvoering: de volledige `sh scripts/verify-f2.6-live.sh` (droog en echt) is niet
gedraaid; die hoort bij de acceptatiefase van de server. Of de echte Ahold-stappen
daarna slagen, is nog niet bewezen.
