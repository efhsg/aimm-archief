# F2.7 catalogus — Leasebesluit en importgrenzen

**Status:** klaar voor de lus van PromptManager (7 november 2026).
**Plan:** [plan van aanpak §5, F2.7](../../../project/aimm_plan_van_aanpak.md#5-fase-2--aandelendossier-en-eerste-data-import).
**Aanleiding:** het [leasebesluit van 7 november](../../../project/aimm_canonical_validatie.md#jaarverslagaansluiting-7-november-2026)
en het [open punt van run 94](../f2-7/implementation/report.md#open-punten-run-94) over de importgrenzen.
**Bronnen:** [canonical-validatie §2](../../../project/aimm_canonical_validatie.md#2-minimale-ahold-gegevenslijst),
[F2.7-proef](../f2-7/spec.md), [codestandaard](../../../.claude/rules/coding-standards.md),
[testing](../../../.claude/rules/testing.md).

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
  jaarverslagaansluiting" vervalt.
- **Importgrenzen.** `aimm.evidence.catalog` en `aimm.evidence.completeness` staan in
  het bestaande contract "Publieke contracten en operaties importeren geen
  infrastructuur" in `backend/pyproject.toml`. Geen nieuw contract, geen andere
  wijziging aan dat bestand.

## Uitzondering op de beschermde paden

`backend/pyproject.toml` is beschermd in `.ai/loop.json`. Erwin staat voor deze
opdracht precies één wijziging toe: de twee modules toevoegen aan `source_modules`
van het genoemde contract. Weigert de lus of de runner die wijziging, stop dan en meld
dat; omzeil de bescherming niet. Alle andere beschermde paden blijven ongewijzigd.

## Tests

- De bestaande volledigheidstests blijven groen. De testsnapshots worden uit de
  catalogus opgebouwd, dus het nieuwe begrip valt er vanzelf onder.
- Werk de docstring van `test_volledigheid_leaseaflossingen_vragen_documentbevestiging`
  bij naar de nieuwe reden voor E→D. Het geteste gedrag blijft gelijk.
- Een nieuwe test alleen als die een relevante fout vangt die de bestaande tests
  missen ([testing](../../../.claude/rules/testing.md)). Het mechanisme voor V\* en
  het ontbreken van een V-begrip is al gedekt.
- Laat de importgrens één keer bewijzen dat ze werkt: een tijdelijke import van
  `sqlalchemy` in `catalog.py` laat `check.sh` falen. Draai dat lokaal, leg commando
  en exitstatus vast in het verslag en commit het niet.

## Beschermde invarianten

- Geen databasemigratie, geen API- of frontendwijziging; een merge blijft met
  `sh scripts/release.sh --revert <merge-sha>` terug te zetten.
- `completeness.py` en de publieke typen in `contracts.py` wijzigen niet; alleen de
  catalogus, de leasetestdocstring en het importcontract wijzigen. De uitkomst van
  de controle verandert alleen via de catalogus.
- Onbekend blijft onbekend: geen nulwaarde of afgeleide hoofdsom uit
  leasebetalingen of renteaangroei.
- Geen echte leveranciersdata in Git; testsnapshots blijven synthetisch.
- Geen netwerkaanroep vanuit catalogus of controle.

## Verificatie

Welke controles nodig zijn, volgt uit `sh scripts/verify-select.sh`
([testing](../../../.claude/rules/testing.md#welke-controles-bij-welke-wijziging)).
Specifiek voor deze opdracht: het falende `check.sh` met de tijdelijke
`sqlalchemy`-import, en daarna weer groen zonder die import.

## Acceptatietest eigenaar

Erwin voert na de release uit en beoordeelt:

1. Legt `leasebetalingen` en `leaseaflossingen` in `catalog.py` naast de twee
   leaserijen van canonical-validatie §2: definitie, perioden, bron en V/V\*.
2. Draait `cd backend && uv run --locked pytest -m "not integration" -v -k volledigheid`
   en ziet alle tests slagen, met catalogusversie 3.
3. Leest in het verslag het commando en de exitstatus van de falende importgrenscontrole.

## Buiten deze opdracht

- Normalisatie van `fundamentals` naar financiële waarnemingen.
- Snapshots, bronselectie en handmatige correcties (F2.9).
- Andere wijzigingen aan de catalogus, de controle of de canonical-validatie.

## Eindtoestand

- [ ] `leasebetalingen` (V, D) en `leaseaflossingen` (V\*, E→D, met berekening) staan in de catalogus; `CATALOG_VERSION = 3`.
- [ ] Docstrings van `catalog.py` en de leasetest beschrijven de nieuwe reden.
- [ ] `catalog.py` en `completeness.py` staan in het importcontract; de tijdelijke overtreding liet `check.sh` falen.
- [ ] Laag 1 en de geselecteerde controles groen op de eindcommit.
- [ ] Verslag in `implementation/report.md`; todo bijgewerkt; daarna review, triage, `/finalize-changes` en `/commit-push` volgens de cyclus.
