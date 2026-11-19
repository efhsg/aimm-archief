# Codestandaard

- Kleinste oplossing; geen framework, basisklasse of abstractie zonder betekenisvolle grens.
- Data Mapper: mappings en queries alleen in de adapter van de eigenaarmodule; contracten
  bevatten gewone getypeerde objecten; geen tabellen van een andere module lezen.
- De rekenkern kent geen database, FastAPI of netwerk. Geen lees- of analysepad doet een
  webrequest.
- De use-case bepaalt de transactie; adapters committen niet; geen HTTP of LLM binnen een
  open transactie.
- mypy en TypeScript strict; frontendtypen komen uit OpenAPI. `sh scripts/check.sh` dwingt
  stijl, typen en importgrenzen af.

## Referentiepatroon: Securities

Nieuwe modules volgen [ARCHITECTURE → Securities](../../ARCHITECTURE.md#securities).
