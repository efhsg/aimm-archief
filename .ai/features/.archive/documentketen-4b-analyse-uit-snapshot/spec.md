# Documentketen 4b: analyse en aanbeveling alleen uit het snapshot

**Status:** accepted

**Doel** — De eerste analyse en de aanbeveling lezen alleen het snapshot. Zo rust een oordeel op vastgelegde,
herleidbare invoer met vaste broncitaten per run. Nu krijgen ze naast het snapshot tot 300.000 tekens
aan losse documentpassages, en de aanbeveling start zelf een zoekbeurt naar ontbrekende rapporten. Stap 4b van de
[documentketen](../../../../project/evaluaties/documentketen.md#besluiten), besluit B4 (route A, Erwin 7 december
2026): "Verzamelen gebeurt vóór het snapshot, nooit in de analyse."

**Vereiste kwaliteit** — De [principes](../../../../CLAUDE.md#principes), de [architectuurregel](../../../../.claude/rules/architecture.md)
en [testing.md](../../../../.claude/rules/testing.md). Eerst wat weg kan. Bestaande mechanismen: de documentbronnen van
snapshotwaarden (`SnapshotSource.document_id`, `position`, `quote`), `cite` en de toets in `aanbeveling_vastleggen`
(`application/analysis_decisions.py`), de melding "Documenten niet actueel". Het aanbevelingsschema
(`document_id`, `positie`) blijft. Geen nieuw begrip, geen nieuwe rekenversie, geen UI-wijziging.

**Aanleiding.** `aanbevelingspassages` (`evidence/api.py:2326`) geeft de passages van de verwachte documenten tot
300.000 tekens, ongeacht of een snapshotwaarde ze gebruikt. De eerste analyse (`application/eerste_analyse.py:465`) en
de aanbeveling (`application/aanbevelingsopdracht.py`) geven die mee aan het model. De aanbeveling actualiseert
daarnaast documenten, start bij een verouderd dossier `_extra_zoekbeurt` en wacht op extracties
(`_wacht_op_passages`). Stap 4a zette guidance, kapitaalbeleid en hoofdrisico's met citaat in het snapshot; de
passages zijn daarmee overbodig.

## Resultaat

1. **De snapshotpassages vervangen `aanbevelingspassages`.** `Evidence.source_locations` vindt waar de bewaarde
   `quote` nu staat in hetzelfde document. Een bron zonder vindplaats levert geen passage. Per vindplaats krijgt het
   model document, positie en snapshotcitaten. De brontoets krijgt de volledige passage met uitleesrevisie.
   `aanbevelingspassages` en de grens van 300.000 tekens vervallen.
2. **De aanbeveling zoekt en wacht niet meer.** Het actualiseren, `_extra_zoekbeurt` en `_wacht_op_passages`
   vervallen uit de aanbevelingsopdracht. Een niet-actueel dossier blijft de bestaande melding bij de aanbeveling.
3. **De brontoets blijft.** `aanbeveling_vastleggen` weigert bronnen buiten de gevonden snapshotpassages van de run
   of met gewijzigde passagetekst of uitleesrevisie.
   *Erwin ziet adviesbronnen met een citaat dat de bewaarde tekst bevat.*

## Buiten deze opdracht

Aparte afhandeling van aanbevelingen zonder vindbare snapshotpassage.

## Meetbare acceptatie

- Pas bestaande tests in `backend/tests` aan met per regel één normaal en één faalgeval. Verplaatste tekst geeft de
  nieuwe positie, verdwenen tekst geen passage. Een bron buiten de gevonden passages wordt geweigerd. Een
  aanbevelingsopdracht bij een verouderd dossier start geen zoekrun en geeft de melding. Een test die alleen een
  vervallen pad dekt (passagegrens, extra zoekbeurt, wachten op extractie), gaat weg.
- `sh scripts/check.sh` slaagt, net als de integratietests die `sh scripts/verify-select.sh main` noemt.

## Beoordeelbare acceptatie

Erwin opent de aanbeveling van ASML en vindt elke bron terug als citaat bij een waarde in Bevestiging.

## Beschermde invarianten

- Bestaande snapshots, runs en aanbevelingen blijven gelijk en leesbaar.
- Geen HTTP of LLM binnen een open transactie; de aanbeveling doet geen webrequest.
- De zoekrun bij het importeren en vóór het snapshot blijft zoals nu.

## Acceptatietest eigenaar

`sh scripts/verify-kwartaalopening-uit-kwartaalbericht-live.sh --acceptatie`. Het log noemt voor de eerste analyse
en de aanbeveling het aantal meegegeven passages, gelijk aan het aantal unieke vindplaatsen van snapshotcitaten,
het aantal zoekruns vóór en na de aanbeveling (gelijk) en per adviesbron of de bronpassage het snapshotcitaat bevat
(allemaal ja). Erwin opent de analyse uit het log en ziet de aanbeveling met bronnen.
