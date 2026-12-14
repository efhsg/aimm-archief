# AI-beurten na een release alleen op afroep, en elke beurt gemeten

**Status:** gebouwd op `fix/ai-beurten-op-afroep-en-gemeten`; review en release open
**Doel:** een release start geen AI-beurten meer. Elke AI-beurt van AIMM legt vast wat ze verbruikte, zodat het
verbruik van Erwins abonnementen herleidbaar is.
**Vereiste kwaliteit:** de [principes](../../../../CLAUDE.md#principes), [codestandaard](../../../../.claude/rules/coding-standards.md)
en [testing.md](../../../../.claude/rules/testing.md). Hergebruik `outdated_figure_documents`, `aimm cijfers bijwerken`,
de taak "Documenten lezen" in `application/activiteit.py` en de vier AI-poorten in `evidence/adapters/`
(`claude.py`, `codex.py`). Geen nieuwe provider en geen nieuwe UI-onderdelen.
**Methode met bron:** geen rekenwerk. Verbruik komt letterlijk uit de CLI: bij Claude `usage` en `total_cost_usd`
uit het eindresultaat van `claude -p --output-format json`, bij Codex `usage` uit het event `turn.completed` van
`codex exec --json`.
**Vastgelegd:** 14 december 2026, na de inventaris van impliciete AI-aanroepen.

## Symptoom

- Na elke deploy start `scripts/release.sh:150-160` `aimm cijfers bijwerken` in `aimm-dev`. Dat leest per aandeel
  elk document zonder `gereed`-run onder de huidige `CATALOG_VERSION` en `FIGURE_READ_VERSION` opnieuw, één
  AI-beurt per document (`evidence/api.py:1137`). Ook eerder mislukte documenten komen zo bij elke release terug.
- De opmerking "Zonder AIMM_AI_PROVIDER start de opdracht niets" klopt niet: de standaardprovider is `codex`
  (`application/config.py:153`). In `aimm-dev` liepen in zeven dagen 291 cijferruns met Codex.
- Geen enkele AI-beurt legt tokens of kosten vast. `figure_runs` bewaart alleen `model` en `cli_version`. Op 14
  december bleef daardoor twee dagen onduidelijk waar het Claude-verbruik vandaan kwam.

## Oorzaak

Opnieuw lezen na een catalogusversie werd een vaste releasestap, zonder afweging van het verbruik. De adapters lezen
alleen `structured_output` en het antwoord; de rest van de CLI-uitvoer, met het verbruik, valt weg.

## Gewenst gedrag

1. **Release zonder AI.** `release.sh` start `aimm cijfers bijwerken` niet meer. Het releaselog noemt per aandeel het
   aantal verouderde documenten, alleen lezend. `aimm cijfers bijwerken` blijft bestaan, op afroep.
2. **Zichtbaar in Activiteit.** Heeft een aandeel verouderde documenten, dan noemt de taak "Documenten lezen" het
   aantal en wijst `resultaat_id` het eerste aan. De bestaande knop leest dat document opnieuw; het volgende komt
   daarna aan de beurt.
3. **Elke beurt gemeten.** Elke AI-beurt (cijfers lezen, rapporten zoeken, eerste analyse inclusief herstelbeurten,
   aanbeveling, marktgegevens) legt één regel vast: tijdstip, soort, aandeel, provider, model, tokens (invoer, uit
   cache gelezen, naar cache geschreven, uitvoer) en bij Claude `total_cost_usd`. Ontbreekt het verbruik in de
   uitvoer, dan blijven die velden leeg en gaat de beurt gewoon door.
4. **Eén leesroute.** `aimm verbruik [--sinds <datum>]` toont per dag, soort en provider het aantal beurten, de
   tokens en de kosten. Geen documenttekst of antwoord in de regel of de uitvoer.

**Wat Erwin daarna ziet:** na een release start geen AI-beurt. Verouderde cijfers staan als taak in Activiteit.
Bij een vraag over verbruik toont `aimm verbruik` per dag waar het heen ging.

## Beschermde invarianten

- Een beurt leest, beslist en bewaart verder precies zoals nu; geen extra beurt, poging of wachttijd.
- Geen HTTP of AI-beurt binnen een open transactie; het vastleggen van het verbruik is een eigen korte transactie.
- `aimm cijfers bijwerken` werkt zoals nu als iemand het start.
- Geen geheimen, prompts of documenttekst in de verbruiksregel, het log of `artifacts/`.

## Acceptatie

- `scripts/verify-release.sh`: een release op een project zoals `aimm-dev` start geen `aimm cijfers bijwerken` en
  noemt het aantal verouderde documenten.
- Tests, per regel één normaal en één faalgeval:
  - **Claude:** een eindresultaat met `usage` en `total_cost_usd` geeft een regel met die waarden; zonder `usage`
    een regel met lege velden en een geslaagde beurt.
  - **Codex:** een JSONL-uitvoer met `turn.completed.usage` geeft de tokens; zonder dat event lege velden.
  - **Activiteit:** twee verouderde documenten geven "Documenten lezen" met aantal 2; zonder verouderde documenten
    verandert de taak niet.
- `sh scripts/check.sh` slaagt, net als de integratietests die `sh scripts/verify-select.sh main` noemt.
- Erwin opent in de acceptatieomgeving Activiteit van een aandeel met een verouderd document en ziet de taak met het
  aantal. Het verslag toont de uitvoer van `aimm verbruik` na een beurt met nagebootste CLI-uitvoer.

## Reparatie

Gebouwd op `fix/ai-beurten-op-afroep-en-gemeten` (losse sessie, 14 december 2026).

1. **Release zonder AI.** `release.sh` draait na de deploy `aimm cijfers verouderd`: per aandeel
   het aantal verouderde documenten en het totaal (`Verouderde documenten: N; lezen op afroep …`),
   alleen lezend, op elk project. `aimm cijfers bijwerken` is ongewijzigd en draait alleen op
   afroep. De opmerking noemt nu de standaardprovider `codex`. `verify-release.sh` toetst de
   telregel en dat `cijfers bijwerken` niet start.
2. **Activiteit.** Is de leestaak niet `bezig` of `mislukt` en zijn er verouderde documenten, dan
   staat "Documenten lezen" op `onvolledig` met "N document(en) gelezen met een oudere catalogus-
   of leesversie; Opnieuw proberen leest <bestand>." `resultaat_id` wijst het eerste aan; de
   bestaande knop Opnieuw proberen start daar de figure-run (of eerst de tekst, als die ontbreekt).
   Geen UI-wijziging.
3. **Verbruik per beurt.** De adapters geven `AiUsage` mee in `FigureReading`, `ReportFinding` en
   `HeadlessReading`: Claude `usage` en `total_cost_usd` uit het eindresultaat, Codex `usage` uit
   `turn.completed` (Codex noemt geen kosten of cacheschrijven). Een time-out geeft lege velden.
   `use_cases.record_ai_turn` legt na elke beurt één regel vast in een eigen korte transactie
   (`evidence.ai_turns`, migratie 0052): cijfers lezen (per deel), rapporten zoeken, eerste analyse
   (elke herstelbeurt), aanbeveling en marktgegevens. Mislukt het vastleggen, dan gaat de beurt door
   met een waarschuwing in het log.
4. **`aimm verbruik [--sinds JJJJ-MM-DD]`** telt per dag (lokale tijd), soort en provider: beurten,
   beurten zonder verbruik, tokens en kosten. Geen vraag of antwoord.

### Bewijs

- Laag 1: `docker exec -u 1000 -w /projects/aim/aimm/.claude/worktrees/ai-beurten-gemeten-59f14c pma_yii sh scripts/check.sh`,
  exit 0, `LAAG 1 GESLAAGD`, 841 unit-tests geslaagd; log `artifacts/check-ai-beurten.log` (in de worktree).
- Nieuwe tests (nagebootste CLI-uitvoer, geen echte beurt): `test_claude_legt_het_verbruik_van_een_beurt_vast_ook_zonder_usage`
  en `test_codex_verbruik_komt_uit_turn_completed_en_blijft_anders_leeg` in `tests/test_documentcijfers.py`,
  `test_documenten_lezen_noemt_het_aantal_verouderde_documenten` in `tests/test_activiteit_verouderd.py`;
  elk een normaal en een faalgeval.
- `sh scripts/verify-release.sh` (wegwerpproject, geen AI), exit 0; log
  `artifacts/verify-release-20261214T213522Z.log`. De release noemt `Verouderde documenten: 0; …` en
  start geen `cijfers bijwerken`; de deploy past migratie 0051 -> 0052 toe. Een eerdere poging faalde
  alleen in stap 15, omdat dit verslag tijdens de proef wijzigde.
- `sh scripts/verify-f2.6.sh` (wegwerpproject, nepleverancier), exit 0, `F2.6 VERIFICATIE GESLAAGD`; log
  `artifacts/verify-f2.6-20261214T213821Z.log`.
- Integratietests (`docker compose … run --build --rm test`) zijn niet gedraaid: de worktree heeft geen
  `.env` met een eigen `COMPOSE_PROJECT_NAME`. De Postgres-queries op `evidence.ai_turns` (vastleggen en
  `aimm verbruik`) zijn daarom nog niet tegen een database bewezen; de tabel zelf ontstaat wel (verify-release).
- `aimm verbruik` na nagebootste beurten (`artifacts/verbruik_demo.py`, zonder database: een Claude-beurt
  via `ClaudeFigureReader` met nagebootste CLI, een Codex-uitvoer met en een zonder `turn.completed`;
  dezelfde telling en uitvoer als de CLI), exit 0, log `artifacts/verbruik-demo.log`:

```text
Dag         Soort             Provider  Beurten  Zonder verbruik       Invoer  Cache gelezen  Cache geschreven    Uitvoer  Kosten (USD)
2026-12-14  aanbeveling       codex           1                1            0              0                 0          0             -
2026-12-14  cijfers lezen     claude          1                0           12           3400               560         78        0.0123
2026-12-14  rapporten zoeken  codex           1                0         9000           8000                 0        300             -
```
