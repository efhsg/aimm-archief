# AI-beurten na een release alleen op afroep, en elke beurt gemeten

**Status:** open
**Doel:** een release start geen AI-beurten meer. Elke AI-beurt van AIMM legt vast wat ze verbruikte, zodat het
verbruik van Erwins abonnementen herleidbaar is.
**Vereiste kwaliteit:** de [principes](../../../CLAUDE.md#principes), [codestandaard](../../../.claude/rules/coding-standards.md)
en [testing.md](../../../.claude/rules/testing.md). Hergebruik `outdated_figure_documents`, `aimm cijfers bijwerken`,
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
