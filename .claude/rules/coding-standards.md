# Codestandaard

- Kleinste oplossing; een abstractie alleen als interface op een modulegrens ([principes](../../CLAUDE.md#principes)).
- Data Mapper: mappings en queries alleen in de adapter van de eigenaarmodule; contracten
  bevatten gewone getypeerde objecten; geen tabellen van een andere module lezen.
- De rekenkern kent geen database, FastAPI of netwerk. Geen lees- of analysepad doet een
  webrequest.
- De use-case bepaalt de transactie; adapters committen niet; geen HTTP of LLM binnen een
  open transactie.
- Genereer frontendtypen uit OpenAPI.

## Referentiepatroon: Securities

Nieuwe modules volgen [ARCHITECTURE → Securities](../../ARCHITECTURE.md#securities).
