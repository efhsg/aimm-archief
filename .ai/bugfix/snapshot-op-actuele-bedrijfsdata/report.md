# Snapshot op actuele bedrijfsdata

**Status:** open
**Methode met bron:** Een waardering rekent met de laatst gepubliceerde cijfers op de peildatum, de twaalf maanden
tot en met het laatste kwartaal (McKinsey *Valuation*, Koller e.a., H. 18, multiples op actuele trailing cijfers;
Damodaran, *Investment Valuation*, H. 7, actuele in plaats van boekjaarcijfers). Een kwartaalbericht dat vóór de
peildatum verscheen, hoort in het snapshot.
**Doel:** Een snapshot rekent met de fundamentals, SEC-feiten en koersen die de leverancier op het moment van vastleggen
heeft. Dat geldt voor elk aandeel. Nu kan een snapshot tot 30 dagen oude fundamentals vastleggen terwijl er een nieuw
kwartaal is gepubliceerd, zonder dat het dossier daarom vraagt.
**Vereiste kwaliteit:** de [principes](../../../CLAUDE.md#principes), [codestandaard](../../../.claude/rules/coding-standards.md)
en [testing.md](../../../.claude/rules/testing.md); het bestaande mechanisme hergebruiken (`MAX_AGE` in
`evidence/contracts.py`, `use_cases.import_eodhd` en `use_cases.import_sec_facts`, `make_snapshot`);
geen HTTP binnen een open transactie; een mislukte import houdt het snapshot niet tegen; geen UI-wijziging.
**Vastgelegd:** 12 december 2026, uit bevinding H1 van de controle van Lululemon (analyse nr. 3, `944d2b1f`,
snapshot `367f81b0`; [verslag](../../../artifacts/controle/LULU-2026-12-12/verslag.md), lokaal).

## Symptoom

Lululemon publiceerde Q3 FY2026 op 9 december na sluiting (omzet −8,7%, bedrijfsresultaat −39%, jaarprognose omlaag).
De fundamentals waren die dag om 15:19 geïmporteerd. Bedrijfsdata toonde ze op 12 december als "actueel tot
8 jan 2027", dus niets vroeg om een nieuwe import. Het snapshot van 12 december legde TTM-omzet USD 11.094 mln vast
(t/m 31 juli 2026); EODHD had toen al het kwartaal t/m 31 oktober (TTM USD 10.871 mln, `MostRecentQuarter`
2026-10-31).

## Oorzaak

`MAX_AGE` houdt fundamentals en SEC-feiten 30 dagen na de laatste import actueel. `make_snapshot` leest alleen wat
lokaal staat; het importeert niets. Een kwartaalbericht binnen die 30 dagen komt dus pas in een snapshot als iemand
de import zelf met de hand forceert.

## Gewenst gedrag

1. **Fundamentals en SEC-feiten één dag actueel.** `MAX_AGE` voor `fundamentals` en `sec` wordt één dag, zoals
   slotkoersen. Bedrijfsdata toont ze daarna als verouderd tot een nieuwe import.
2. **Import vóór het vastleggen.** De snapshotroute (HTTP en CLI) importeert alleen datasets met status verouderd of
   afwezig: `eod` en `fundamentals` van de EODHD-notering zonder `force`, en `sec` bij een aandeel met een CIK.
   Elke import is een eigen transactie vóór die van het snapshot. Mislukt een import, dan legt het snapshot vast wat
   lokaal staat en blijft de mislukking zichtbaar in Activiteit, zoals nu.

*Erwin ziet na "Snapshot maken" bij Lululemon een snapshot met de twaalf maanden t/m 31 oktober 2026, zonder eerst
zelf te importeren.*

## Acceptatie

- Tests in `backend/tests`, door bestaande tests aan te passen of aan te vullen, per regel één normaal en één
  faalgeval, met een nepleverancier: een snapshot met verouderde fundamentals importeert die eerst en legt de nieuwe
  waarde vast; een snapshot met actuele datasets (inclusief `sec`) doet geen leveranciersrequest; een mislukte import
  geeft toch een snapshot op de lokale data, en de mislukking staat als import geregistreerd.
- `sh scripts/check.sh` slaagt, net als de integratietests die `sh scripts/verify-select.sh main` noemt.

## Beschermde invarianten

- Bestaande snapshots veranderen niet; dezelfde inhoud geeft het bestaande snapshot.
- Geen lees- of analysepad doet een webrequest; alleen het vastleggen van een snapshot importeert.
- Dividenden, splitsingen, ESEF-rapporten en documenten worden bij een snapshot niet geïmporteerd.

## Buiten deze opdracht

- Documenten zoeken en lezen bij een nieuw kwartaalbericht (guidance uit 8-K of 10-Q).
- Een lege dividendlijst als geldige levering (controle LULU, L1).
- De publicatiedatum uit een earningskalender als actualiteitsregel.

## Reparatie

**Oorzaak.** `MAX_AGE` hield `fundamentals` en `sec` 30 dagen actueel, en `use_cases.make_snapshot`
leest alleen lokaal; de snapshotroutes (HTTP en CLI) importeerden niets. Een kwartaalbericht binnen
30 dagen na de laatste import kwam zo niet in het snapshot.

**Wijziging.**
- `evidence/contracts.py`: `MAX_AGE` voor `fundamentals` en `sec` is één dag.
- `use_cases.import_sec_facts` kreeg `force` (standaard `True`, dus de expliciete SEC-import blijft
  gelijk); zonder `force` slaat het een actuele `sec`-dataset over, zoals `import_eodhd`.
- Nieuw `use_cases.import_before_snapshot`: roept `import_eodhd` (`eod`, dan `fundamentals`, zonder
  `force`) en `import_sec_facts` (zonder `force`) aan; elke import is haar eigen plan- en
  vastlegtransactie met de request daarbuiten. Geen sleutel of identifier
  (`MissingProviderIdentifierError`) of een lopende import (`ImportBusyError`) slaat die import over;
  een mislukte request staat zoals nu als import met uitkomst `failed`. Geen CIK: geen SEC-import.
- HTTP `POST …/snapshots` en CLI `aimm snapshot maken` roepen dit aan vóór `make_snapshot`. De CLI
  laadt daarvoor de EODHD-sleutel optioneel (`load_search_settings`) en het contactadres.
  Dividenden, splitsingen, ESEF en documenten worden niet geïmporteerd; leespaden blijven lokaal.

**Bewijs.** `backend/tests/test_sec_feiten_integration.py::test_snapshot_importeert_eerst_verouderde_bedrijfsdata`
(nep-EODHD en nep-SEC, via HTTP): afwezige `sec` wordt bij het snapshot opgehaald; met alle datasets
actueel geen enkele request en hetzelfde snapshot; verouderde fundamentals worden eerst geïmporteerd
en het nieuwe snapshot heeft voorraden 70 in plaats van 50; een EODHD-antwoord 500 geeft toch het
snapshot op de lokale data en een `fundamentals`-import met uitkomst `failed`. Zonder de wijziging in
`backend/src` faalt de test (`assert (2, 0, Decimal('50')) == (2, 1, 50)`: geen SEC-import).
`test_sec_vult_fiserv_aan_tot_een_volledig_snapshot` zet de nep-SEC nu vóór het eerste snapshot, omdat
dat de afwezige SEC-feiten ophaalt; het tweede snapshot doet geen SEC-request.
Gedraaid: `sh scripts/check.sh` (exit 0, "LAAG 1 GESLAAGD") en de integratieset uit
`sh scripts/verify-select.sh main` (124 passed, exit 0).

### Herstel R1-F1

**Oorzaak.** De HTTP-route en `aimm snapshot maken` gaven `make_snapshot` het tijdstip van vóór
`import_before_snapshot`. Een import die daarna nieuwe cijfers publiceerde, kreeg zo een later
`recorded_at` dan het snapshot, en Activiteit noemde het zojuist gemaakte snapshot verouderd.

**Wijziging.** Beide routes geven `make_snapshot` een nieuw `datetime.now(UTC)` na de imports
(`http.py`, `cli.py`); de imports zelf houden hun eigen tijdstip.

**Bewijs.** `test_snapshot_importeert_eerst_verouderde_bedrijfsdata` controleert nu na het snapshot met
de opnieuw geïmporteerde fundamentals dat `GET …/activiteit` `snapshot_verouderd` false geeft. Zonder de
wijziging faalt die controle (`assert True is False`); met de wijziging slagen
`test_sec_feiten_integration.py`, `test_snapshot_http_integration.py` en `test_activiteit.py` (14 passed)
en `sh scripts/check.sh` (exit 0).

**R1-F2 (niet blokkerend) niet gewijzigd.** Bij een bezet importslot slaat het snapshot de import over
zonder registratie, zoals een expliciete import bij een bezet slot nu ook niets registreert (409). Het
rapport vraagt dat een *mislukte* import zichtbaar blijft "zoals nu"; een bezet slot is geen importpoging.
Moet ook dat zichtbaar worden, dan is de eenvoudigste regel: de snapshotroute weigert met 409 als het
slot bezet is, zoals de importroute. Dat is een besluit voor de eigenaar.
