# Banken en verzekeraars buiten de modelvorm

**Status:** open
**Methode met bron:** de eerste modelvorm ondersteunt gewone niet-financiële ondernemingen; banken en verzekeraars
vallen erbuiten, en een berekening buiten de ondersteunde modelvorm krijgt een duidelijke beperking
([MVP, Eén financieel contract](../../../project/aimm_mvp.md#één-financieel-contract)). Herkenning volgt de
GICS-indeling (MSCI en S&P Dow Jones Indices, *Global Industry Classification Standard*, herziening 2023):
industriegroepen **Banks** (4010) en **Insurance** (4030) binnen Financials. Financial Services (4020, onder meer
betaalverwerkers en vermogensbeheerders) blijft binnen de modelvorm.
**Doel:** een bank of verzekeraar staat niet als "data incompleet" met open punten die geen document kan vullen,
maar als aandeel buiten de modelvorm, met die beperking zichtbaar tot in de analyse.
**Vereiste kwaliteit:** de [principes](../../../CLAUDE.md#principes); geen poort: import, Bevestiging, snapshot en
analyse lopen door. Bestaande mechanismen: de lokale EODHD-fundamentals (`General`, zoals
`market_company_context` in `evidence/api.py` al leest), de verplichting uit `analytics/leesbehoefte.py` via
`obligations` in Evidence, het snapshot en de aanbevelingsprompt. Geen tweede bron, geen nieuw scherm.
**Vastgelegd:** 9 december 2026, na NN Group (besluit Erwin: "A").

## Symptoom

NN Group NV (NL0010773842, XAMS NN), aimm-dev 9 december 2026: Inrichten staat op stap 3 met "6 waarden vragen
een keuze of een waarneming"; Bevestiging boekjaar 2025 "Nodig: 13 van 19 tellen". Ontbrekend:
aandelengebaseerde beloning, leasebetalingen, kortlopende beleggingen, voorraden, schulden aan leveranciers (de
meeste "Geen waarde in jaarverslag 2025"); capex telt niet. Documenten lezen vult ze niet. Daarnaast rekent het
model met een operationele kasstroom van −2.346 mln en een mutatie werkkapitaal van −5.799 mln, die bij een
verzekeraar geen bedrijfskasstroom zijn.

## Oorzaak

De verplichting (`LEESBEHOEFTE`, `verplicht=True`) is één lijst voor elk aandeel, gemaakt voor de balans en
kasstroom van een niet-financiële onderneming. Niets in AIMM herkent een bank of verzekeraar, dus begrippen die
daar niet bestaan worden open punten en het model rekent zonder beperking door.

## Gewenst gedrag

1. **Herkenning.** Evidence leest `General.GicGroup` uit de laatst geslaagde EODHD-fundamentalsimport van de
   notering. Is die `Banks` of `Insurance`, dan valt het aandeel buiten de modelvorm, met reden
   "{Bank|Verzekeraar} (GICS {GicGroup}): het rekenmodel is gemaakt voor niet-financiële ondernemingen." Zonder
   import of zonder `GicGroup` blijft het aandeel binnen de modelvorm, zoals nu.
2. **Bevestiging, Inrichten en snapshot.** Buiten de modelvorm is geen begrip verplicht, ook niet in de
   volledigheidscontrole van het snapshot (dezelfde `obligations`, `evidence/api.py` r. 3025 en 3591): de regels
   staan onder Aanvullend, niets vraagt aandacht omdat het ontbreekt, en stap 3 is klaar zodra een waarde telt. Bevestiging en stap 3 van
   Inrichten tonen de reden ([design.md](design.md)). Waarden worden gewoon geïmporteerd, gekozen en geteld.
3. **Snapshot en analyse.** Het snapshot legt de reden vast bij het maken (zoals `p0_shares_reason`). Analyse toont
   haar boven het advies; de aanbevelingsprompt krijgt haar als feit en benoemt de beperking in het oordeel.
4. **Wat Erwin ziet.** Bij NN Group melden Bevestiging en Inrichten "Verzekeraar (GICS Insurance) …".
   Bevestiging telt 0 open punten, de tab heeft geen teller en Inrichten staat op stap 4.

## Acceptatie

- `sh scripts/check.sh` slaagt, net als de integratietests die `sh scripts/verify-select.sh main` noemt.
- Eenheidstest herkenning: `GicGroup` `Insurance` en `Banks` geven buiten de modelvorm met reden; `Financial
  Services` en een ontbrekende `General` geven binnen.
- Eenheidstest Bevestiging: hetzelfde overzicht met een ontbrekende `voorraden` op het laatste jaareinde heeft
  binnen de modelvorm `attention` "geen bruikbare waarde" en buiten de modelvorm `attention` None.
- Eenheidstest: de aanbevelingsprompt bevat de reden uit het snapshot.

`sh scripts/verify-financials-buiten-modelvorm-live.sh --acceptatie` maakt NN Group aan (NN.AS, NL0010773842,
XAMS, EUR), stelt de rapportage-identiteit vast en importeert EODHD en ESEF. Het toetst of de Bevestiging-API de
reden met "Insurance" geeft zonder `attention` voor ontbrekende waarden en of een nieuw snapshot de reden bevat en geen ontbrekende waarde als verplicht tekort noemt.
Erwin controleert punt 4. Na analyse van dat snapshot ziet hij de beperking boven het advies in **Analyse**.

## Beschermde invarianten

- Voor een aandeel binnen de modelvorm (ASML, Ahold, Apple) veranderen verplichting, open punten, snapshots en
  modeluitkomsten niet; opgeslagen snapshots en runs blijven gelijk.

## Buiten deze opdracht

- Een analysemodel voor banken of verzekeraars (solvabiliteit, kapitaalgeneratie, dividendcapaciteit).
- Ontbrekende Q1- en Q3-documenten van NN Group (NN publiceert daar alleen korte trading updates).

## Reparatie

**Oorzaak.** Evidence gaf elk aandeel dezelfde `obligations` uit de leesbehoefte, zowel in het overzicht
van Bevestiging (`Evidence._state`) als in de volledigheidscontrole van het snapshot (`make_snapshot`).
Niets las de GICS-industriegroep, dus een bank of verzekeraar kreeg verplichte regels die geen document
kan vullen.

**Wijziging.**
- `evidence/api.py`: `model_scope_reason(fundamentals)` leest `General.GicGroup`; `Banks` en
  `Insurance` geven de reden uit het rapport, al het andere None. `_read` leest haar uit de laatst
  geslaagde fundamentalsimport (`_Inputs.out_of_scope`). `_obligations_for` geeft buiten de modelvorm
  een lege verplichting, in Bevestiging en in het snapshot; binnen de modelvorm blijft alles gelijk.
- De reden staat op `ConfirmationOverview.model_scope_reason` en in de Bevestiging-API, op
  `Snapshot.model_scope_reason`, alleen bij een reden opgeslagen in `completeness` (zoals
  `p0_shares_reason`). Daardoor blijven vingerafdruk en opslag van snapshots binnen de modelvorm gelijk.
  De snapshot-API en `Analyse.modelvorm_reden` lezen haar uit het snapshot.
- De aanbevelingsopdracht leest de reden uit het snapshot van de run en geeft haar als feit `B` aan de
  prompt, met de opdracht de beperking in these en tegenbewijs te benoemen. Runs veranderen niet.
- Frontend volgens [design.md](design.md): de notitie in Bevestiging, de sectie "Nodig" verdwijnt zonder
  verplichte regel, stap 3 van Inrichten zegt "· buiten de modelvorm" met de reden, en Analyse toont
  "Beperking: …" boven het advies. OpenAPI-typen zijn opnieuw gegenereerd.
- `scripts/verify-financials-buiten-modelvorm-live.sh` maakt NN Group aan en toetst Bevestiging en een
  nieuw snapshot.

**Bewijs.** `backend/tests/test_modelvorm.py` toetst de herkenning (Insurance en Banks buiten, Financial
Services en een ontbrekende `General` binnen). Het toetst ook dat Evidence op dezelfde EODHD-levering
zonder `voorraden` op 2025-12-31 binnen de modelvorm `attention` "geen bruikbare waarde" geeft, en buiten
de modelvorm None. In dat geval draagt het snapshot de reden en heeft het geen verplicht tekort voor
`voorraden`. Met `_obligations_for` teruggezet op de oude verplichting faalt het geval Insurance.
`test_aanbevelingsopdracht.py::test_adviesbeurt_krijgt_de_beperking_uit_het_snapshot` toetst dat de
prompt de reden uit het snapshot bevat, en zonder reden geen `B`. `sh scripts/check.sh main` slaagde
(exit 0, 492 unit-tests). De integratietests die `sh scripts/verify-select.sh main` noemt,
slaagden (112 passed). `verify-invoerbehoud.sh` en het live-script zijn niet gedraaid.

### Herstel R1-F1, R1-F3, R1-F4 en R1-F5

- **R1-F1 (regel: buiten de modelvorm vraagt niets aandacht omdat het ontbreekt).** `row_waits` leidt
  wachtmeldingen af uit `open_requirements`, dus uit de catalogus en niet uit de verplichting. Daardoor bleef
  een ontbrekende waarde buiten de modelvorm een wachtmelding houden (`niet_gezocht`, `geen_waarde`), en de
  frontend toont zulke regels onder Aandacht nodig. `Evidence.row_waits` krijgt nu het overzicht en geeft
  buiten de modelvorm geen wachtmelding (`evidence/api.py`; de aanroep in `use_cases.confirmation` geeft
  `state.overview` door). Binnen de modelvorm blijft het gedrag gelijk. Dit geldt voor alle soorten
  wachtmelding. Het zoeken en lezen van documenten verandert niet. Bewijs: de bestaande test in
  `test_modelvorm.py` toetst nu ook dat de ontbrekende `voorraden` 2025 binnen de modelvorm een
  wachtmelding heeft en erbuiten niet. Met de nieuwe voorwaarde uitgeschakeld faalt het geval Insurance.
- **R1-F5 (regel: de proef importeert ESEF).** Het live-script eist nu minstens één ESEF-jaarverslag zonder
  fout met een niet-mislukte importregel. Het eist ook een ESEF-waarde in Bevestiging, in plaats van alleen
  een leeg `message`.
- **R1-F4 (regel: Erwin analyseert het snapshot en ziet de beperking).** Het live-script draait de stap
  Marktgegevens (`/marktimports`, met Claude, zoals `verify-valuta-live.sh`). Het eist dat het
  proefsnapshot alle marktbegrippen uit `MARKET_CONCEPTS` bevat. Met `--acceptatie` blijft Claude in de API
  aan voor de analyse van de eigenaar; alleen de EODHD-sleutel gaat dicht.
- **R1-F3 (regel: Erwin ziet Inrichten op stap 4).** Het live-script verwijdert het proefsnapshot na de
  toets en controleert dat er geen snapshot over is. Inrichten staat dan op stap 4. Erwin maakt daar zelf het
  snapshot dat hij analyseert; de marktwaarden blijven als waarnemingen staan. De aanwijzingen van het script
  noemen die volgorde. Het script toetst ook dat Bevestiging geen wachtmelding meer heeft.

Het live-script is niet gedraaid; de Python-code erin compileert en `sh -n` slaagt. `sh scripts/check.sh main`
slaagde (exit 0, 492 unit-tests), net als `test_bevestiging_http_integration.py` en
`test_keuze_snapshot_integration.py` (3 passed).

### Herstel R2-F1

- **Regel:** Erwin moet op de proefdata een snapshot van NN Group kunnen analyseren (Acceptatie: "Na analyse
  van dat snapshot ziet hij de beperking boven het advies"); daarvoor moet het snapshot alle vier marktbegrippen
  hebben (`eerste_analyse.py`).
- **Oorzaak:** de proef liet de stap Marktgegevens de marktbegrippen zoeken. Dat is een live AI-zoekbeurt, en
  die leverde in de acceptatieomgeving geen bron voor risicovrije rente, aandelenrisicopremie en sectorbèta
  (status "deels mislukt"). Het rapport vraagt geen marktimport; de beperking buiten de modelvorm raakt de
  marktstap niet.
- **Wijziging:** het live-script legt de vier marktbegrippen vast met het bestaande mechanisme van aangeleverde
  bronnotities: een tekstdocument en een waarneming per begrip, zoals `scripts/marktbegrippen-proef.py` in de
  Ahold-keten. Rente (ECB, 19 november 2026), aandelenrisicopremie (Damodaran, 1 november 2026) en wettelijk
  tarief (Ministerie van Financiën, 17 december 2025) komen uit `backend/tests/fixtures/market-observations.json`.
  Ze passen bij NN: EUR, vestigingsland Nederland, binnen de maximale ouderdom. De sectorbèta komt uit dezelfde
  Damodaran-editie als die in de fixture, maar uit de rij voor een levensverzekeraar. `betaEurope.xls`, blad
  Industry Averages, rij Insurance (Life), kolom Unlevered beta geeft 0,4758; de waarde wordt 0,48 zonder
  kascorrectie (kasgecorrigeerd 0,649). Ter controle geeft de rij Retail (Grocery and Food) in hetzelfde bestand
  0,6999, gelijk aan de 0,70 van de fixture.
- **Gevolg:** de proef toetst daarna, zoals eerder, dat het snapshot alle marktbegrippen bevat, en verwijdert
  het. De Claude-sleutel is alleen nog nodig met `--acceptatie`, voor de analyse van de eigenaar.
- **Bewijs:** `sh -n` slaagt, de Python-code compileert en `sh scripts/check.sh main` slaagt. De vastlegging
  via document en waarneming volgt dezelfde API-aanroepen als `test_market_integration.py`. Het live-script
  is niet gedraaid.
