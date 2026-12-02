# Bouwverslag — Laatste leesronde van het rapport

Productcommit: `c2b8f68`. Deze stap verandert uitsluitend weergaveteksten.

## Gewijzigde vereisten en PDF-bewijs

| Vereiste | Wijziging en waargenomen resultaat |
|---|---|
| Bandlegenda, p. 5 | ‘Band: middelste 80% van de historische waarnemingen (minstens 30 losse vensters).’ De voorwaarde blijft behouden; de opgeslagen bandgrenzen en statistieken veranderen niet. De volledige legenda past op één regel. |
| Opgeslagen LTM-redenen, p. 6 | `_broncontrolepagina` vertaalt `LTM tot ` tijdens rapportweergave naar ‘de twaalf maanden tot en met ’. De omzetreden toont ‘de twaalf maanden tot en met 27 september als omzetbasis op peildatum.’ De opgeslagen bronreden bevat nog letterlijk `LTM tot 27 september`. |
| Terugkerende termen | De begrippenlijst verklaart IRR als jaarrendement, q als rendementseis en P0 als koers op peildatum. K(q) blijft de grens voor het **gewogen** jaarrendement. De bestaande uitleg van k_e/kₑ blijft behouden. |
| Andere concrete termen uit de zes pagina's | P. 3 verklaart V0, EV, EBIT, EBITDA en underlying; p. 4 koppelt FCFE aan de bestaande kasstroomdefinitie. P. 5 verklaart CAPM en schrijft ‘verliesfrequentie’ voluit. Op p. 6 krijgt YTD de uitleg ‘vanaf het begin van het jaar’, eveneens uitsluitend in de rapportweergave. |
| Zes pagina's en alle voorbehouden | De volledige tekst van één vaste Ahold-PDF is gelezen, inclusief legenda's, begrippenlijst en bronredenen. Alle acht opgeslagen voorbehouden staan volledig op p. 5, evenals het volgmoment. Alle zeven herkomstredenen staan volledig op p. 6; de kasreden eindigt nog met ‘Kwartaalstand als benadering op peildatum.’ |
| Teksten passen | P. 3–6 zijn visueel gecontroleerd. De toegevoegde uitleg past in de bestaande voetnoten, legenda en begripsalinea's. Kolomkoppen, rijen, bronverwijzingen en voorbehouden overlappen niet. Er is geen nieuwe pagina-indeling. |
| Beschermde gegevens | Het volledige schema is vóór en na vergeleken: alleen de opgegeven weergaveteksten verschillen. Bedragen, perioden, bronregistratie en markeringsvelden zijn gelijk. In de uitgelezen PDF zijn alle bestaande getallen, verwijzingen en F/M/O-labels behouden; uitsluitend het gevraagde uitleggetal **80%** komt erbij. De opgeslagen analyse is opnieuw gelezen en heeft dezelfde hash. |

## De gelezen PDF

Vaste opgeslagen proefrun, gevonden via alleen de relevante regels uit het bestaande log:

[Run b1db7128](http://pm36-wt308-bb0f45.localhost:8505/aandelen/01e60063-3113-4859-927b-fc5eacd05e50#analyse/b1db7128-532f-41f5-b38e-b4fd2e7448d5).

De proef gebruikt `application.rapport._lees`, de gewijzigde adapter en renderer
en de bestaande lokale bronselectie. De wijzigingen zijn in een afzonderlijk
proces geladen; de draaiende API is niet vervangen. Dit is PDF-bewijs op de
opgeslagen proefrun, geen nieuwe browserklik op **Rapport maken**.

PDF-SHA-256:
`ec1918a64ac7dae071a3cc115a78c4280966e20050505cc0751e7e8d16f62d14`.

Opgeslagen analyse vóór en na, SHA-256:
`4f382f33f06b0c1229a620c51a4770d97df6ee8db31358685e9dddaf01671e95`.

## Uitvoering

Bewijsmap: `artifacts/27-rapport-zonder-placeholders/laatste-leesronde/`.
Geen tests toegevoegd of gewijzigd; laag 1 blijft bij de server.

| Controle | Commando en resultaat |
|---|---|
| Schema, bronreden en analyse | `docker compose exec -T api python - 01e60063-3113-4859-927b-fc5eacd05e50 b1db7128-532f-41f5-b38e-b4fd2e7448d5 < artifacts/27-rapport-zonder-placeholders/laatste-leesronde/ahold-pdf-proef.py`: **exit 0**. `ahold-pdf-proef.log`, `ahold-voor.pdf`, `ahold-na.pdf`, `bewijs.json`. |
| Alle zes pagina's | `uv run --locked --project backend python artifacts/27-rapport-zonder-placeholders/laatste-leesronde/controle-pdf.py`: **exit 0**. `controle-pdf.log`, `ahold-na.txt`; visueel bewijs in `pagina-3.png` t/m `pagina-6.png`. |
| Zware eerdere R1-F3/F4-invoer | `PYTHONPATH=backend/tests uv run --locked --project backend python artifacts/27-rapport-zonder-placeholders/laatste-leesronde/voorbehouden-proef.py`: **exit 0**. Beide PDF's behouden vier volledige alinea's van 171 pt; vier andere behouden kop en uitleg. Geen afbreking bij ‘bijv.’. `voorbehouden-proef.log`, `R1-F3.pdf`, `R1-F4.pdf` en uitgelezen tekst. |
| Eerdere R1-F1-invoer | `PYTHONPATH=backend/tests uv run --locked --project backend python artifacts/27-rapport-zonder-placeholders/laatste-leesronde/v6-ebit-proef.py`: **exit 0**. V6, EBIT 150 zonder netto-omzet: vijf pagina's met volledige ontbreekreden. `v6-ebit-proef.log`, `v6-ebit-zonder-omzet.pdf` en `.txt`. |
| Bestandscontroles | Vanuit `backend`: `uv run --locked ruff check` en `ruff format --check` op `src/aimm/application/rapport_schema.py` en `src/aimm/report/audit.py`: **exit 0**. `ruff.log`, `format.log`. |
| Diff en dossier | `git diff --check`: exit 0. Spec en design houden de SHA-256 van het bevroren manifest. |

Gewijzigd: `backend/src/aimm/application/rapport_schema.py`,
`backend/src/aimm/report/audit.py` en dit verslag. De bestaande voortgangsregel
verwijst hier al naar. De eigen projectgrens is gecontroleerd met
`acceptatie_project`; de werkinstantie `aimm-dev` is niet gebruikt.

## Open controles en volgende proef

**Laag 1 voor de aangeboden herstelde versie: serveruitslag nog niet ontvangen.**
Er is geen lokale volledige laag-1-run gedaan. De gelezen logregels noemen
bronversie `6193f40`, de eerdere geslaagde proef en de bovenstaande runlink;
zij gelden niet als uitslag voor productcommit `c2b8f68`.
Zie `relevante-logregels.txt` voor uitsluitend deze geselecteerde regels.

Bij de volgende proef via **Rapport maken** moeten de bronversie en uitslag in
het log overeenkomen met de aangeboden commit. Gebruik de daarbij gelogde
runlink voor p. 5 en p. 6, de volledige acht voorbehouden en de vergelijking van
de opgeslagen analyse. De huidige oudere loguitslag vervangt dat bewijs niet.

**Oorspronkelijke run `74e843ff`: open.** De run is opnieuw via de publieke lokale
API's bij alle aandelen in de gebonden omgeving gezocht en ontbreekt nog steeds.
De vaste Ahold-proef vervangt deze aparte controle niet.

<!-- promptmanager-loop-run-trace run=287 -->
## Runspoor looprun #287

Dit runspoor vat het opgeslagen bewijs van looprun #287 in PromptManager samen. Het detailbewijs staat bij die run in PromptManager, met het runnummer als sleutel, voor zover bewaard en toegankelijk. Het spoor bevat geen controlelogs, prompts of streamuitvoer, bevat geen nieuw AI-oordeel en beoordeelt of wijzigt eerdere tekst in dit verslag niet.

### Run

- Runnummer: 287
- Keten: `Implementation loop`
- Branch: `delivery/run-287-27-rapport-zonder-placeholders` (bronbranch `main`)
- Gecontroleerde versie van de geaccepteerde release: inhoud `539ac9e33f1b`, spec `62e342901545`

### Release

- Releasecommit: `1de5ba9bb418`
- Mergecommit: `70389c33af6e`
- Gedeployde commit: `70389c33af6e`
- Back-upverwijzing: `[pad weggelaten] (hostpad van de Docker Engine)`
- Eerdere releases, afwijzingen en terugdraaiingen in deze run: geen

### Controles

- Opdracht `sh scripts/check.sh`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `539ac9e33f1b`, spec `62e342901545`
- Eerdere controlerondes: 7

### Reviews

- Reviewronde 1: rol `Loop: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel FAIL, score 4, gecontroleerde versie inhoud `b6955b8cafca`, spec `62e342901545`, bevindingen: 4
  - hoog: De invariant ‘Het rapport komt er altijd’ faalt bij een v6-run waarvan het gekoppelde snapshot voor boekjaar 2025 wel EBIT maar geen netto-omzet bevat, omdat de nieuwe uitleg als staaflabel buiten de voorpagina valt en een 'ReportError' geeft, terwijl dezelfde invoer op de broncommit een PDF opleve…
  - hoog: Een v6-run met koers/FCFE en zonder bruikbare waarderingscurve toont op de broncommit voor alle vier scenariopaden de opgeslagen omslagmultiple van 21,0× op pagina 3, maar de nieuwe voorwaarde verbergt die cijfers en schendt daarmee de invariant dat cijfers niet veranderen.
  - hoog: Bij een v10-run met acht voorbehouden van één lange zin toont pagina 5 acht losse ellipsen zonder kop of uitleg en laat de rijverdeling 316 punten onbenut, terwijl één volledige rij 171 punten vraagt en resultaat 3 inkorten pas bij een vol vak toestaat.
  - hoog: Bij acht lange voorbehouden die beginnen met ‘De kosten stijgen bijv. als …’ eindigt de PDF-tekst telkens op ‘De kosten stijgen bijv. …’, omdat de afkortingspunt als zinsgrens telt en resultaat 3 juist een volledige zin vereist.
  - Tegelijk met de controles (item #4918): controles green in 68 s, review in 220 s

### Acceptatieproeven

- Versie `5e4e70483f71`: AFKEUREN
- Versie `4abdc6685bf3`: AFKEUREN
- Versie `142d77fa76b7`: AFKEUREN
- Versie `0a25ce551625`: AFKEUREN
- Versie `6193f405d559`: AFKEUREN
- Versie `1de5ba9bb418`: AFKEUREN

### Eigenaarsbesluiten

- 2026-12-02 22:28:55: release geaccepteerd, archiveren gekozen

Onveilig detail, zoals een geheime waarde of een absoluut lokaal pad, is weggelaten.
