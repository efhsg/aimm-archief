# Herstelverslag F2.6 importknop

Deze stap herstelde R1-F1 t/m R1-F4 voor spec-SHA-256
`03e384fa0787effb1bfce91a3c7160fc0be4f37eb08a590a38a681e050e232b2`.
Startversie: `970831df604a336b522198193b5cc4ae48b6340b`.

## Geschonden regel en herstel

| Bevinding | Regel | Wijziging in deze stap |
|---|---|---|
| R1-F1 | Resultaat 6: de browserproef gebruikt de bestaande e2e-omgeving en werkelijke web-origin. | Alle lokale HTTP-controles in `scripts/import-dossier.mjs` gebruiken nu browser-`fetch` via `page.evaluate`. Ook het aanvullende lege dossier wordt zo aangemaakt. Daardoor gelden Chromiums hostomleiding en sessie voor GET én POST; de browser verzorgt de Origin-header. |
| R1-F2 | Resultaat 6: de echte run gebruikt de echte bron en een nieuwe database, gescheiden van de fixtureprocessen. | `scripts/verify-f2.6-live.sh` verwijdert vóór de databasewissel expliciet zowel de fixture-API met alias `api` als de nepleverancier. Een mislukte verwijdering stopt de proef via `must`; Compose down is niet langer verantwoordelijk voor het verwijderen van deze one-offcontainers. |
| R1-F3 | Resultaat 2 en 7: elke uitkomst en voortgang blijven correct; een mislukte statuslezing biedt expliciet herlezen zonder POST-herhaling. | `company-data.tsx` behandelt de statuslezing buiten de POST-foutafhandeling. De POST-uitkomst blijft staan, de teller wordt eenmaal verhoogd, de reeks stopt bij een leesfout en expliciet herlezen heft de leesblokkade op. Dit geldt ook voor onleesbare antwoorden en verbroken verbindingen. |
| R1-F4 | Resultaat 2: de uitkomst onderscheidt geslaagd en actueel voor het geïmporteerde onderdeel. Het DatasetStatus-contract identificeert een dataset met notering én dataset. | Zowel de vergelijking van geslaagde imports als die van mislukte imports gebruikt de `listing_id` en `dataset` uit het POST-antwoord. Een actuele levering of bestaande fout op een tweede notering wordt niet meer met de eerste notering vergeleken. |

## Gerichte dekking

De bestaande Chromium-smokeketen roept nu `frontend/tests/company-imports.ts` aan.
De fixture heeft twee noteringen en alleen op de tweede een EODHD-identifier.
Voor alle vier datasets controleert de test bestaande actuele leveringen met een
bekende fout, nieuwe leveringen en nieuwe fouten. Vervolgens controleert zij een
GET-503, een onleesbaar statusantwoord en een verbroken GET-verbinding na een
bewezen geslaagde POST. Ook een leesfout na de vierde dataset wordt gecontroleerd.
De test telt de POSTs en bewijst dat expliciet statusherstel geen POST verstuurt.

Twee tussenruns van de browserproef eindigden met exit 1 doordat de nieuwe fixture
nog onvolledige transportgegevens gaf: eerst ontbraken effect-/identifiervelden,
daarna de nullable bereikvelden. Die fixture is aangevuld; de productvalidatie en
bestaande controles zijn behouden. Logs:
`artifacts/verify-browser-20261113T011726Z.log` en
`artifacts/verify-browser-20261113T011914Z.log`.

## Uitvoering

Selectie: `sh scripts/verify-select.sh 970831df604a336b522198193b5cc4ae48b6340b`
(exit 0): `check.sh`, `verify-f2.6.sh`, `verify-browser.sh`. Volgens de lusregels
is `check.sh` voor de server gelaten; deze stap draaide de twee geselecteerde
verify-scripts in afzonderlijke wegwerpprojecten.

| Commando | Exit | Waargenomen resultaat | Log |
|---|---:|---|---|
| `sh scripts/verify-f2.6.sh` | 0 | `F2.6 VERIFICATIE GESLAAGD`; project volledig opgeruimd | `artifacts/verify-f2.6-20261113T011725Z.log` |
| `sh scripts/verify-browser.sh` (laatste uitvoering) | 0 | `1 passed`, `BROWSER VERIFICATIE GESLAAGD`; project volledig opgeruimd | `artifacts/verify-browser-20261113T012129Z.log` |
| `cd frontend && pnpm exec tsc --noEmit` | 0 | Geen typefouten | `artifacts/repair-tsc.log` |
| `cd frontend && pnpm exec eslint src/components/company-data.tsx tests/company-imports.ts tests/smoke.spec.ts` | 0 | Geen lintmeldingen | `artifacts/repair-eslint.log` |
| `node --check scripts/import-dossier.mjs` en `sh -n scripts/verify-f2.6-live.sh` | 0 | Geen syntaxfouten | `artifacts/repair-script-syntax.log` |

De importcontrole draaide op `06a3f8c`; daarna veranderde uitsluitend de nieuwe
browserfixture. De geslaagde browsercontrole draaide op `d5b40ef`.
Beslissende uitvoer uit de browsercontrole:

```text
IMPORT TWEEDE NOTERING: actueel, vier datasets, vier POSTs
IMPORT TWEEDE NOTERING: geslaagd, vier datasets, vier POSTs
IMPORT TWEEDE NOTERING: mislukt, vier datasets, vier POSTs
IMPORT STATUSHERSTEL: eod, 503, 1 van 5, geen POST bij herlezen
IMPORT STATUSHERSTEL: eod, malformed, 1 van 5, geen POST bij herlezen
IMPORT STATUSHERSTEL: eod, connection, 1 van 5, geen POST bij herlezen
IMPORT STATUSHERSTEL: fundamentals, 503, 4 van 5, geen POST bij herlezen
1 passed
BROWSER VERIFICATIE GESLAAGD
```

## Gewijzigde bestanden en grenzen

- `frontend/src/components/company-data.tsx`
- `frontend/tests/company-imports.ts`
- `frontend/tests/smoke.spec.ts`
- `scripts/import-dossier.mjs`
- `scripts/verify-f2.6-live.sh`
- `.ai/features/f2-6-importknop/implementation/report.md`

Zelfcontrole: normaal pad, bestaande fout, nieuwe fout, actuele tweede notering,
leesfout en expliciet herstel nagelopen; `git diff --check` eindigde met exit 0.
De spec behoudt de geaccepteerde SHA-256. Beschermde paden en todo zijn ongewijzigd.
Geen backendwijziging, migratie of nieuwe dependency.

Open uitvoering: deze stap draaide geen live-script of volledige integratiesuite.
De nieuwe browserroute en de overgang van fixture-API naar echte API zijn dus
statisch gecontroleerd, maar hun volledige uitvoering in het live-script is hier
niet bewezen. De algemene servercontroles zijn niet door deze stap uitgevoerd.
