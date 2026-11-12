# Een keuze vervalt bij een gecorrigeerde kalenderperiode

**Sluit:** geen acceptatie-ID. Herstel van bevinding EVI-2026-01 uit het
[moduleverslag Evidence](../../../project/onderhoud/evidence.md).
**Status:** opgesteld op 12 november 2026; besluit genomen, klaar voor de lus van PromptManager.
**Besluit:** Erwin, 12 november 2026: een keuze waarvan de periode niet meer gelijk is aan de
actuele kalenderperiode met dezelfde soort en hetzelfde label, is vervallen.
**Bronnen:** [F2.9 keuze en snapshot](../.archive/f2-9-keuze-snapshot/spec.md) (Keuze),
[F2.9 waarneming](../.archive/f2-9-waarneming/spec.md) r51-53 (een waarneming verschuift niet
mee met een kalendercorrectie), [README → Keuze en snapshot](../../../README.md#keuze-en-snapshot-f29).
**Cyclus:** [lus van PromptManager](../../../.claude/rules/workflow.md#lus-van-promptmanager).

## Aanleiding

Een keuze bewaart soort, label, begin (alleen bij een stroom) en einde zoals in de kalender bij
het kiezen. Wordt een periode later met hetzelfde label en andere datums vastgelegd, dan
vervangt de kalender haar, maar blijft de keuze op de oude datums de actuele keuze
(`current_choices` in `evidence/completeness.py`). Een stroomkeuze vangt de
volledigheidscontrole op; een standkeuze op de oude einddatum komt als extra waarde in elk
nieuw snapshot. Bij Ahold, met een boekjaar van 52 of 53 weken, is zo'n correctie reëel.

Evidence kent al een vervallen keuze: een keuze voor een ingetrokken handmatige waarneming
telt niet, en een eerdere keuze neemt haar plaats niet in.

## Resultaat

1. **Regel.** Een actuele keuze is ook vervallen als de actuele kalender geen periode heeft met
   haar soort en label, of als die periode een ander einde heeft, of bij een stroom een ander
   begin. Dezelfde regels als nu: een vervallen keuze telt niet in een snapshot, een eerdere
   keuze neemt haar plaats niet in, en er wordt niets gewist of herschreven.
2. **Eén plek.** `current_choices` krijgt de kalender uit dezelfde gelezen invoer
   (`Evidence._read`) en past beide redenen voor vervallen toe. Bevestiging, keuze en snapshot
   gebruiken die ene uitkomst.
3. **Weergave.** De bevestiging toont zo'n keuze zoals nu een vervallen keuze ("keuze
   vervallen" in het dossier, `keuze <id> vervallen` in de CLI).
4. **Documentatie.** De README (Keuze en snapshot, en Boekjaarkalender) zegt dat een keuze
   vervalt als haar periode in de kalender wordt gecorrigeerd, en dat je dan opnieuw kiest.

## Budget

Herstelrondes: 2

## Meetbare acceptatie

1. `sh scripts/check.sh` eindigt met exit 0; `docker compose run --build --rm test` eindigt met
   exit 0.
2. Een integratietest in `backend/tests/test_keuze_snapshot_integration.py` kiest een waarde voor
   boekjaar 2025, legt 2025 opnieuw vast met andere datums en maakt een snapshot. Verwacht: de
   bevestiging toont de keuze als vervallen, en het snapshot bevat geen waarde met de oude
   datums. Eén geval voor een stroom en één voor een stand.
3. Dezelfde test toont dat een keuze blijft gelden als de kalender voor die periode opnieuw met
   dezelfde datums wordt vastgelegd.

## Beoordeelbare acceptatie

- De regel staat op één plek, in `current_choices`; geen tweede controle in snapshot of
  bevestiging.
- Geen migratie, geen nieuw veld en geen nieuw begrip naast "vervallen".

## Beschermde invarianten

- Opgeslagen keuzes, waarnemingen en snapshots blijven ongewijzigd; alleen toevoegen.
- Een waarneming verschuift niet mee met een kalendercorrectie.
- Bevestiging, keuze en snapshot lezen dezelfde invoer; de vingerafdruk van ongewijzigde invoer
  blijft gelijk.
- De beschermde paden uit `.ai/loop.json` blijven ongewijzigd. Niet testen tegen `aimm-dev`.

## Acceptatietest eigenaar

In de acceptatieomgeving van de branch, met alleen lokale gegevens; geen leverancier. Gebruik
het demo-effect "AIMM Demo-aandeel" uit de seed.

1. Open het dossier van "AIMM Demo-aandeel" en noteer de UUID uit de URL; gebruik die hierna
   als effect-ID.
2. Draai in de worktree `printf 'Netto-omzet 2025: 1000 EUR.\n' > artifacts/omzet.txt` en voeg
   dat bestand in **Documenten** toe met brontype overig. Verwacht: extractie `gereed`; noteer
   het document-ID.
3. Draai `docker compose run --rm api aimm kalender vastleggen` met het effect-ID,
   `--soort boekjaar --label 2025 --begin 2025-01-01 --einde 2025-12-31 --bron "Acceptatieproef"`.
   Verwacht: exit 0.
4. Leg een waarneming vast met `aimm waarneming vastleggen`, het effect-ID,
   `--begrip netto_omzet --periode 2025 --waarde 1000 --valuta EUR`, `--document` met het
   document-ID, `--positie 1 --reden "Acceptatieproef"`. Kies daarna die waarde met `aimm keuze vastleggen`,
   het effect-ID, `--begrip netto_omzet --periode 2025 --bron document --reden "Acceptatieproef"`.
   Verwacht: beide exit 0.
5. Leg 2025 opnieuw vast met `aimm kalender vastleggen`, het effect-ID,
   `--soort boekjaar --label 2025 --begin 2024-12-30 --einde 2025-12-28 --bron "Correctie"`.
   Verwacht: exit 0.
6. Draai `aimm bevestiging` met het effect-ID. Verwacht: bij netto_omzet de regel
   `keuze <id> vervallen`. Draai `aimm snapshot maken` met het effect-ID. Verwacht: het snapshot
   bevat geen netto_omzet met periode 2025-01-01 tot en met 2025-12-31.
7. Open **Bevestiging** in het dossier. Verwacht: bij netto_omzet "keuze vervallen".

Akkoord als elke stap de verwachte uitkomst heeft.

## Buiten deze opdracht

- Een gegevenscontrole op `aimm-dev` na de release: een aparte taak van Erwin in de
  [todo](../../../project/aimm_todo.md), geen acceptatie van deze opdracht.
- Het weigeren van een kalendercorrectie, of het automatisch overzetten van een keuze naar de
  nieuwe datums.
- Waarnemingen op oude periodedatums; die verschuiven bewust niet mee.
