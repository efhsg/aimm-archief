# Eén bron voor begrippen: naam in de catalogus, leesbehoefte getoetst

**Doel** — Voor elk aandeel en elk scherm komt de naam van een catalogusbegrip uit één plek: de catalogus in
Evidence. De leesbehoefte van de rekenkern kan alleen begrippen noemen die de catalogus kent. Een nieuw begrip wordt
daarna op één plek toegevoegd, met naam, definitie, eenheid, perioden en bron.

**Vereiste kwaliteit** — De [principes](../../../../CLAUDE.md#principes) en de
[codestandaard](../../../../.claude/rules/coding-standards.md): de frontend krijgt namen gegenereerd uit de backend,
zoals de typen uit OpenAPI. Bestaande mechanismen: `Concept` en `CATALOG` in Evidence, `LEESBEHOEFTE` in Analytics
en de samenstelling `_verplichting` in Application (spec 41), `scripts/api-types.sh` met zijn driftcontrole, en
`conceptName` in de frontend. Evidence en Analytics importeren elkaar niet; Application gebruikt alleen de voordeur
van Evidence (`aimm.evidence.api`). Specreview 293 review_1 verwerkt.

**Aanleiding.** Erwin, 6 december 2026: "Hebben we dan wel 1 bron van waarheid?" Gemeten op git-basis `2bdb1746`:
- De 60 catalogusbegrippen hebben hun Nederlandse naam alleen in de frontend (`CONCEPT_NAMES` in
  `frontend/src/components/dossier-overview.tsx`, 132 sleutels, waarvan 72 geen catalogusbegrip zijn).
- Vijf marktbegrippen hebben daarnaast een tweede naam in `MARKTNAMEN`
  (`backend/src/aimm/application/marktimport_contracts.py`). Vier daarvan wijken af van het scherm: `erp` heet daar
  "ERP" en op het scherm "Aandelenrisicopremie".
- `_verplichting` (`backend/src/aimm/application/bootstrap.py`) toetst niet of een begrip uit `LEESBEHOEFTE` in de
  catalogus bestaat. Een tikfout geeft een verplichting die geen bron ooit levert.

## Resultaat

1. **De catalogus draagt de naam.** `Concept` (`backend/src/aimm/evidence/contracts.py`) krijgt het verplichte veld
   `name`: de Nederlandse naam zoals die nu in `CONCEPT_NAMES` staat, voor alle 60 begrippen. `CATALOG_VERSION`
   blijft 19, want documenten en modelvragen lezen de naam niet. Een hogere versie zou elk document zonder nut
   opnieuw laten lezen. De regel in de docstring van de catalogus noemt de naam als uitzondering.
2. **Eén publieke route.** `evidence/api.py` krijgt de functie `concepts()`, die de catalogus teruggeeft. Application
   gebruikt alleen die: `cli.py` (resultaat 3), `bootstrap.py` (resultaat 5) en `marktgegevens.py`, ook voor het
   aantal marktbegrippen (r. 350, nu `len(MARKTNAMEN)`).
3. **Eén weg naar de frontend.** Een nieuw CLI-commando `aimm begrippen` schrijft de catalogus als JSON naar stdout:
   per begrip `key` en `name`, in catalogusvolgorde, zonder database of sleutel. `scripts/api-types.sh` schrijft dat
   naar `frontend/src/generated/begrippen.json`. De bestaande driftcontrole (`--check`) dekt het bestand.
   `conceptName` zoekt eerst daar en daarna in `CONCEPT_NAMES`. Uit `CONCEPT_NAMES` verdwijnen de 60
   catalogussleutels; de 72 andere termen (velden van analyse en rapport, zoals `irr`, `p_fcfe` en `k_e`) blijven
   daar, omdat ze geen catalogusbegrip zijn.
4. **`MARKTNAMEN` vervalt.** `marktgegevens.py` en `eerste_analyse.py` nemen de naam uit `concepts()`. Twee meldingen
   veranderen daardoor: de weigering van de eerste analyse, bijvoorbeeld "Marktgegevens ontbreken:
   Aandelenrisicopremie. Importeer ze in Bedrijfsdata en maak een nieuw snapshot.", en de reden van de
   marktimporttaak (`marktgegevens.py` r. 503). De drie asserties op de oude tekst volgen de nieuwe naam:
   `test_marktgegevens.py` r. 328 en r. 404, en `test_marktgegevens_integration.py` r. 223.
5. **De leesbehoefte binnen de catalogus.** Bij het opbouwen van `VERPLICHTING` in `bootstrap.py` geeft een begrip
   uit `LEESBEHOEFTE` dat niet in de catalogus staat, een fout met die sleutel. De API start dan niet.
6. **Regels bijgewerkt.** `.claude/rules/ui.md` zegt bij "Begripsnamen in het Nederlands" dat de naam van een
   catalogusbegrip uit de catalogus komt (via `frontend/src/generated/begrippen.json`) en andere termen uit
   `conceptName`. De README noemt bij `frontend/` dat `src/generated/` ook de begrippen bevat.
7. **Wat Erwin ziet.** In Te doen, Bevestiging, Snapshots, Analyse en Documenten staan dezelfde namen als nu. Alleen
   de twee meldingen over marktgegevens gebruiken voortaan de schermnamen, zoals "Aandelenrisicopremie" en
   "Ongeleverde sectorbèta zonder kascorrectie".

## Meetbare acceptatie

- Pure test van resultaat 5: een leesregel met een onbekend begrip geeft een fout die de sleutel noemt.
- De aangepaste asserties van resultaat 4 slagen.
- `sh scripts/api-types.sh --check` en `sh scripts/check.sh` slagen.

## Beoordeelbare acceptatie

`CONCEPT_NAMES` bevat geen catalogussleutel meer en `MARKTNAMEN` bestaat niet meer. De naam van een catalogusbegrip
staat met de hand alleen in `catalog.py`; `begrippen.json` is gegenereerd.

## Beschermde invarianten

- `CATALOG_VERSION` blijft 19. Documenten worden niet opnieuw gelezen. Dat klopt alleen zolang `name` in geen
  modelvraag, snapshot, fingerprint of volledigheidsuitkomst komt; zo blijft het.
- Snapshots, waarnemingen en keuzes blijven gelijk, evenals de analyses zelf. In de API-responses wijzigen
  uitsluitend de begripsnamen in de twee meldingen uit resultaat 4. Het API-schema blijft gelijk.
- De schermnamen van catalogusbegrippen blijven letterlijk gelijk.
- Geen migratie.

## Buiten deze opdracht

- Begripssleutels die letterlijk in modelvragen staan, zoals in de vraag van de eerste analyse. Die vraag wordt bij
  de tekstbegrippen (route C) omgebouwd.
- De namen van de 72 termen buiten de catalogus. Dat zijn velden van analyse en rapport; Analytics is hun eigenaar.

## Acceptatietest eigenaar

`sh scripts/verify-ahold-keten-live.sh --acceptatie`
De bouw zet de map `48-een-bron-voor-begrippen` bij de stap `marktbegrippen` in de stappentabel van dat script. Die
stap maakt het Ahold-snapshot met de vijf marktbegrippen. Erwin opent **Ahold → Bevestiging** en **Snapshots** en
ziet de begrippen met dezelfde Nederlandse namen als op aimm-dev, nergens een sleutel als `netto_omzet`.
