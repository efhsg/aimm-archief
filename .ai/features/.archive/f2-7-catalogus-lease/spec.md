# F2.7 catalogus — Leasebesluit en importgrenzen

**Status:** klaar voor de lus van PromptManager (7 november 2026); specreview 1 verwerkt.
**Plan:** [plan van aanpak §5, F2.7](../../../../project/aimm_plan_van_aanpak.md#5-fase-2--aandelendossier-en-eerste-data-import).
**Aanleiding:** het [leasebesluit van 7 november](../../../../project/aimm_canonical_validatie.md#jaarverslagaansluiting-7-november-2026)
en het [open punt van run 94](../../f2-7/implementation/report.md#open-punten-run-94) over de importgrenzen.
**Bronnen:** [canonical-validatie §2](../../../../project/aimm_canonical_validatie.md#2-minimale-ahold-gegevenslijst),
[F2.7-proef](../../f2-7/spec.md), [codestandaard](../../../../.claude/rules/coding-standards.md),
[testing](../../../../.claude/rules/testing.md).
**Cyclus:** [ontwikkelcyclus](../../../../.claude/rules/workflow.md#ontwikkelcyclus); de
voortgang staat alleen in de [todo](../../../../project/aimm_todo.md).

## Resultaat

De begrippencatalogus volgt het leasebesluit, en `check.sh` bewaakt dat catalogus en
volledigheidscontrole infrastructuurvrij blijven.

- **Nieuw verplicht begrip.** `leasebetalingen`: "Betalingen op leaseverplichtingen,
  inclusief rente (IFRS 16)". Bedrag in EUR, perioden `_P` (5 boekjaren en
  8 kwartalen), bron `D`, verplichting `V`. Het staat in de catalogus direct vóór
  `leaseaflossingen`, in dezelfde volgorde als de kasstroomtabel van §2.
- **Hoofdsom wordt V\*.** `leaseaflossingen` krijgt de definitie "Aflossing van
  leaseverplichtingen, alleen hoofdsom (IFRS 16)", verplichting `V*` en berekening
  "Berekeningen met afzonderlijke leasehoofdsom". De bron blijft `E→D`: EODHD levert
  geen passende post, en een leverancierswaarde mag alleen na documentbevestiging
  tellen. Een ontbrekende hoofdsom blokkeert dus alleen die berekening, niet het
  hele snapshot. Fase 3 vervangt de berekeningsnaam zodra de methode een concrete
  berekening noemt.
- **Catalogusversie 3.** `CATALOG_VERSION` gaat van 2 naar 3. De moduledocstring van
  `catalog.py` beschrijft de afwijking bij `leaseaflossingen` opnieuw: E→D blijft,
  omdat het leveranciersaggregaat is afgewezen; de tijdelijke reden "tot de
  jaarverslagaansluiting" vervalt. De docstring van
  `test_volledigheid_leaseaflossingen_vragen_documentbevestiging` krijgt dezelfde
  reden; het geteste gedrag blijft gelijk.
- **Importgrenzen.** `aimm.evidence.catalog` en `aimm.evidence.completeness` staan in
  het bestaande contract "Publieke contracten en operaties importeren geen
  infrastructuur" in `backend/pyproject.toml`. Geen nieuw contract, geen andere
  wijziging aan dat bestand.

## Uitzondering op de beschermde paden

`backend/pyproject.toml` is beschermd in `.ai/loop.json`. Erwin staat voor deze
opdracht precies één wijziging toe: de twee modules toevoegen aan `source_modules`
van het genoemde contract. Weigert de lus of de runner die wijziging, stop dan en meld
dat; omzeil de bescherming niet. Alle andere beschermde paden blijven ongewijzigd.

## Meetbare acceptatie

1. **Leasegedrag.** Eén korte test in `backend/tests/test_evidence_volledigheid.py`
   toetst het besluit los van de catalogusgestuurde snapshots:
   - Een volledig snapshot zonder `leasebetalingen` geeft uitkomst `onvolledig`, met
     alleen `leasebetalingen` als ontbrekend V-begrip.
   - Een volledig snapshot zonder `leaseaflossingen` geeft uitkomst `volledig`, met
     als enige geblokkeerde berekening "Berekeningen met afzonderlijke leasehoofdsom".

   Deze test vangt een verkeerde verplichting bij een van beide begrippen; de
   bestaande tests missen die fout, omdat ze hun invoer uit dezelfde catalogus bouwen.
   Verder geen nieuwe tests ([testing](../../../../.claude/rules/testing.md)).
2. **Importgrens.** Voeg tijdelijk `import sqlalchemy  # noqa: F401` toe aan
   `catalog.py`. Draai alleen `cd backend && uv run --locked lint-imports`, niet
   `check.sh`: daar faalt ruff eerder en bewijst de exitstatus de grens niet. Verwacht: een niet-nul exitstatus,
   met het contract "Publieke contracten en operaties importeren geen infrastructuur"
   als gebroken contract en `aimm.evidence.catalog` als bron. Draai daarna zonder de
   import opnieuw: exit 0. Leg beide commando's, exitstatussen en de relevante regel
   uit de uitvoer vast in het verslag. Commit de tijdelijke import niet.
3. **Controles.** Laag 1 en de controles uit `sh scripts/verify-select.sh` zijn groen
   op de eindcommit ([testing](../../../../.claude/rules/testing.md#welke-controles-bij-welke-wijziging)).

## Beoordeelbare acceptatie

4. De twee leasebegrippen in `catalog.py` komen overeen met de twee leaserijen van
   canonical-validatie §2: definitie, perioden, bron en V/V\*. Waar de catalogus
   bewust afwijkt (bron E→D bij `leaseaflossingen`), staat de reden in de docstring.
5. De wijziging blijft beperkt tot catalogus, leasetest, importcontract en verslag.

## Beschermde invarianten

- Geen databasemigratie, geen API- of frontendwijziging; een merge blijft met
  `sh scripts/release.sh --revert <merge-sha>` terug te zetten.
- `completeness.py` en de publieke typen in `contracts.py` wijzigen niet. De uitkomst
  van de controle verandert alleen via de catalogus.
- Onbekend blijft onbekend: geen nulwaarde of afgeleide hoofdsom uit
  leasebetalingen of renteaangroei.
- Geen echte leveranciersdata in Git; testsnapshots blijven synthetisch.
- Geen netwerkaanroep vanuit catalogus of controle.

## Acceptatietest eigenaar

Erwin voert na de release uit en beoordeelt:

1. Legt `leasebetalingen` en `leaseaflossingen` in `catalog.py` naast de twee
   leaserijen van canonical-validatie §2 (punt 4).
2. Draait
   `cd backend && uv run --locked python -c "from aimm.evidence.catalog import CATALOG_VERSION; print(CATALOG_VERSION)"`
   en ziet `3`.
3. Draait `cd backend && uv run --locked pytest -m "not integration" -v -k volledigheid`
   en ziet alle tests slagen, waaronder de nieuwe leasetest.
4. Leest in het verslag de falende en daarna slagende `lint-imports`-run (punt 2).

## Buiten deze opdracht

- Normalisatie van `fundamentals` naar financiële waarnemingen.
- Snapshots, bronselectie en handmatige correcties (F2.9).
- Andere wijzigingen aan de catalogus, de controle of de canonical-validatie.
