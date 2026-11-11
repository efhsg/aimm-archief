# Herstel ESEF leidend na de review van loop 117

**Status:** opgesteld op 11 november 2026 na een onafhankelijke review van loop 117; gebouwd,
gemerged (`56a4707`) en gedeployd met `main` (`ad097d7`); op 11 november door Erwin
geaccepteerd en gearchiveerd.
**Feature-slug:** esef-leidend-herstel
**Aanleiding:** loop 117 bouwde [ESEF leidend](../esef-leidend/spec.md) en is op
11 november 2026 gemerged (`0ce7b94`). Een review van de geaccepteerde commit `fb2ec32` vond
de afwijkingen hieronder. De regelnummers gelden voor `fb2ec32`; `main` is daar gelijk aan.
De lusreview zag alleen de overflow bij `decimals=-1000001` (R1-F3, R2-F2, R3) en woog die als
middel, terwijl AC3 en Resultaat §2 van de spec HTTP 500 uitsluiten.
**Bronnen:** [spec ESEF leidend](../esef-leidend/spec.md) Resultaat §1–§4 en AC3, AC5,
AC8, AC9; [verslag loop 117](../esef-leidend/implementation/report.md);
[testing](../../../../.claude/rules/testing.md).
**Cyclus:** [lus van PromptManager](../../../../.claude/rules/workflow.md#lus-van-promptmanager).

## 1. Doel en context

**Kernbericht:** de bevestiging van een dossier blijft werken bij misvormde opgeslagen ESEF-feiten,
en CLI, browser en snapshot tonen wat Evidence werkelijk beslist.

ESEF leidend werkt voor geldige invoer. Eén misvormd opgeslagen feit kan nu de bevestiging van
het hele dossier laten falen (B1, B2). Daarnaast bieden browser en CLI een keuze of tekst aan die
Evidence daarna weerspreekt (B3, B4, B7), mist een keuzesnapshot dragende bronnen (B5) en telt de
CLI aandachtspunten die zij niet toont (B6).

### Afwijkingen

| # | Ernst | Vindplaats | Afwijking |
|---|---|---|---|
| B1 | hoog | `normalization.py:620-628`, aangeroepen via `api.py:1534` | Een opgeslagen controlefeit met periode `2024-01-01T00:00:00/2025-01-01T00:00:00Z` (naïef en met tijdzone gemengd) geeft `TypeError`; `0001-01-01T00:00:00/0001-01-01T00:00:00` geeft `OverflowError`. Alleen `InvalidDeliveryError` wordt afgevangen, dus `GET /confirmation`, `aimm bevestiging`, keuze en snapshot geven een fout voor het hele dossier. De import slaagt, omdat `CostOfSales` geen catalogusbegrip is. |
| B2 | hoog | `normalization.py:774-775`, `:793` | De rekencontrole loopt over bij `decimals=-1000001`, bij een waarde `1E+1000000` (aftrekking), bij twee feiten met `decimals=-1000000` (som van de toleranties) en bij `decimals=10**7` (`InvalidOperation`). Ook dit geeft HTTP 500. |
| B3 | middel | `completeness.py:1022` | Een ESEF-waarde in een geblokkeerd `conflict` krijgt `choosable=true`. De browser biedt "Kies deze waarde" aan; Evidence weigert de keuze daarna met 422. |
| B4 | middel | `cli.py:557`, `security-confirmation.tsx:199` | Bij `leidend` met een controleblokkade tonen CLI en browser "ESEF telt automatisch, zonder keuze", direct boven "telt niet" en de blokkade. |
| B5 | middel | `completeness.py:836` | Een snapshot met herkomst `keuze` en `document_confirmed=true` bewaart alleen de gekozen bronwaarde. De documentwaarde en gelijke ESEF-waarden uit andere filings die de waarde dragen, ontbreken; zonder keuze worden ze wel bewaard. |
| B6 | middel | `cli.py:597-643` | `aimm bevestiging` toont geen regels met status `ontbrekend` en geen kalendertekorten, maar telt ze wel mee in "aandacht nodig: N". `GET /confirmation` toont ze wel. |
| B7 | laag | `completeness.py:1007` | Is een blokkade opgeheven door een geldige documentwaarde of documentkeuze, dan tonen browser en CLI haar nog als "Controleblokkade: …" / "blokkade: …", alsof zij open staat. |

## 2. Actoren

| Actor | Verantwoordelijkheid |
|---|---|
| Eigenaar | Bekijkt de bevestiging in browser of CLI, kiest bij een conflict en maakt snapshots |
| AIMM | Voert de rekencontrole uit en bepaalt in Evidence kiesbaarheid, blokkade en snapshotinhoud |

## 3. Scope

### In scope

- Herstel van B1 t/m B7 binnen de bestaande bronregel, keuzeroute en snapshotopslag.

### Niet in scope

- Controle koppelen aan valuta en onderneming (`completeness.py:627-633`) — meervaluta-ESEF
  zonder dimensies is zeldzaam, de spec zegt "voor die periode" en een aanscherping vraagt eerst
  een besluit.
- Wijzigingen aan de importnormalisatie — de import slaagt al; het herstel zit in de leeskant.
- Herberekening van bestaande snapshots — die blijven onveranderlijk.

## 4. Happy path

1. De eigenaar opent de bevestiging van een dossier waarin een opgeslagen ESEF-feit misvormd is.
2. AIMM toont de bevestiging; alleen de getroffen controlegroep heeft uitkomst `fout`.
3. De eigenaar ziet alleen kiesbare waarden als keuze, kiest waar nodig de documentwaarde en
   maakt een snapshot met alle dragende bronnen.

## 5. Edge cases

| Situatie | Functioneel gewenst gedrag |
|---|---|
| Opgeslagen periode, precisie of waarde die de rekencontrole niet aankan | Uitkomst `fout` met vindplaats en reden voor die groep; geen fout voor het dossier |
| ESEF-waarde in een geblokkeerd conflict | Niet kiesbaar; een documentwaarde blijft kiesbaar |
| `leidend` met controleblokkade | Geen "telt automatisch"; de blokkade staat er als reden |
| Blokkade opgeheven door een documentwaarde of documentkeuze | Getoond als opgeheven, geen aandachtspunt; de mislukte controle blijft zichtbaar onder **Alles** |
| Keuze terwijl ook ESEF en document dezelfde waarde dragen | Het snapshot bewaart alle dragende bronnen en `document_confirmed=true` |
| Ontbrekende verplichte combinatie of kalendertekort | De CLI toont ze, net als HTTP, en telt alleen getoonde punten |

## Resultaat

### 1. Rekencontrole vangt elke fout in opgeslagen invoer af (B1, B2)

- Geen uitzondering verlaat de rekencontrole door de inhoud van een opgeslagen levering. Een
  onleesbare periode, een precisie of waarde die de berekening niet aankan, of een
  rekenfout geeft uitkomst `fout` met vindplaats en reden, zoals een onleesbare waarde nu al.
- Dat geldt per controlegroep: één misvormd feit maakt alleen die groep `fout`. Andere
  groepen, perioden en filings houden hun eigen uitkomst.
- Geldige invoer houdt exact dezelfde uitkomst, verschil en tolerantie als nu (AC4-grenzen).
- De importnormalisatie verandert niet.

### 2. Kiesbaarheid en weergave volgen de blokkade uit Evidence (B3, B4, B7)

- Evidence markeert een waarde alleen als kiesbaar wanneer Evidence die keuze ook accepteert.
  Bij een controleblokkade is een ESEF- of EODHD-waarde dus niet kiesbaar; een documentwaarde
  blijft kiesbaar, zoals de keuzeroute nu al toestaat.
- CLI en browser tonen "ESEF telt automatisch, zonder keuze" alleen bij `leidend` zonder
  blokkade. Bij `leidend` met blokkade tonen ze de blokkade als reden waarom de waarde niet telt.
- Is een blokkade opgeheven door een geldige documentwaarde of documentkeuze, dan tonen ze haar
  als opgeheven, met de mislukte controle nog zichtbaar onder **Alles**. Zij telt niet als
  aandachtspunt.
- De regel staat in Evidence. Frontend en CLI lezen velden uit de respons en leiden zelf niets af.

### 3. Keuzesnapshot bewaart alle dragende bronnen (B5)

- Een opgenomen waarde met herkomst `keuze` bewaart, naast keuze-ID en reden, alle bronwaarden
  die dezelfde waarde dragen: de gekozen bron, gelijke ESEF-waarden uit relevante filings en de
  geldige actieve documentwaarde, in de vaste volgorde van automatische opname.
- `document_confirmed` is waar dan en alleen dan als die documentwaarde bij de bewaarde bronnen
  staat.
- Bestaande snapshots blijven ongewijzigd; alleen nieuwe snapshots volgen deze regel.

### 4. CLI toont dezelfde regels als HTTP (B6)

- `aimm bevestiging` toont ook de regels met status `ontbrekend` met hun aandachtstekst en de
  kalendertekorten uit dezelfde respons als `GET /confirmation`.
- "aandacht nodig: N" telt precies de getoonde aandachtspunten.

## 6. Acceptatiecriteria

Alle bedragen zijn synthetisch; gebruik geen echte leveranciersdata als fixture.

- AC-esef-leidend-herstel1 — De rekencontrole levert voor elk van deze opgeslagen
  `CostOfSales`-feiten uitkomst `fout` met vindplaats, terwijl een tweede, geldige periode in
  dezelfde filing `geslaagd` blijft: periode met gemengde tijdzone, periode
  `0001-01-01T00:00:00/0001-01-01T00:00:00`, `decimals=-1000001`, `decimals=10**7`, waarde
  `1E+1000000`, en twee feiten met `decimals=-1000000`.
- AC-esef-leidend-herstel2 — Met zo'n opgeslagen levering levert `GET /confirmation` HTTP 200,
  slaagt een snapshot (`onvolledig` mag) en eindigt `aimm bevestiging` met exit 0.
- AC-esef-leidend-herstel3 — Bij ESEF 100, document 99 en een mislukte controle toont Evidence
  `choosable=false` voor de ESEF-waarde en `choosable=true` voor de documentwaarde; kiezen van
  de documentwaarde passeert.
- AC-esef-leidend-herstel4 — Bij alleen ESEF en een mislukte controle bevat de CLI-uitvoer geen
  "telt automatisch"; zonder blokkade bevat zij het wel.
- AC-esef-leidend-herstel5 — Evidence levert bij een oude ESEF-keuze van 100, twee filings met
  100, een actieve documentwaarde van 100 en een mislukte controle een snapshot met herkomst `keuze`,
  keuze-ID, reden, beide ESEF-bronwaarden en de documentwaarde, en `document_confirmed=true`.
- AC-esef-leidend-herstel6 — Bij een ontbrekende verplichte combinatie en een kalendertekort toont
  `aimm bevestiging` beide, en "aandacht nodig: N" is gelijk aan het aantal getoonde punten.
- AC-esef-leidend-herstel7 — Bij een blokkade die een geldige documentwaarde opheft, toont
  Evidence haar als opgeheven en telt zij niet als aandachtspunt; de mislukte controle blijft
  zichtbaar onder **Alles**.

## Meetbare acceptatie

1. `sh scripts/check.sh` en de integratiesuite zijn groen (server-`check_commands`).
2. AC-esef-leidend-herstel1 heeft unittests; AC-esef-leidend-herstel2 een integratietest;
   AC-esef-leidend-herstel3 t/m 7 hebben elk een test die faalt op de code van `fb2ec32`.

## Beoordeelbare acceptatie

- De afvang van B1 en B2 staat op één plek in de rekencontrole, niet per aanroeper.
- Kiesbaarheid, "telt automatisch" en een opgeheven blokkade komen uit Evidence; frontend en CLI
  kopiëren geen bronregel.
- Geen nieuwe status-, herkomst-, bronsoort- of volledigheidscodes in bestaande snapshotvelden.
- De bouwer wijzigt de spec van ESEF leidend niet om de implementatie passend te maken.

## Beschermde invarianten

- Uitkomsten van de matrix uit ESEF leidend §5 en de AC4-grenzen blijven gelijk voor geldige invoer.
- Oude snapshots blijven inhoudelijk gelijk en leesbaar met de decoder van vóór ESEF leidend.
- Geen wijziging aan importnormalisatie, ruwe leveringen, waarnemingen of keuzes.
- Uitsluitend lokale leesacties; geen leveranciersrequest bij lezen, kiezen of snapshot.

## Acceptatietest eigenaar

Deze opdracht raakt geen externe bron; een live-proef is niet nodig. Draai in de eigen
acceptatieomgeving van de loop, op de branchcode:

```bash
docker compose run --build --rm test pytest -q -m integration tests/test_esef_leidend_integration.py
```

Verwacht: alle tests geslaagd, inclusief de test uit AC-esef-leidend-herstel2 met HTTP 200 op een
misvormde opgeslagen levering.

## 7. Impact op bestaande flows en data

- **Raakt:** de rekencontrole en bevestiging in Evidence, `GET /confirmation`,
  `aimm bevestiging`, de keuzeroute, de bevestigingsweergave in de browser en nieuwe snapshots.
- **Blokkeert:** n.v.t.; ESEF leidend is gemerged.
- **Blokkeert-door:** n.v.t.; de [todo](../../../../project/aimm_todo.md) bepaalt de volgorde.
- **Effect op bestaande data:** geen; oude snapshots, leveringen, waarnemingen en keuzes blijven
  gelijk, geen migratie.
- **Effect op bestaande gebruikers:** de eigenaar ziet geen fout meer bij een misvormd feit en
  geen keuze of tekst die Evidence daarna weerspreekt.
