# Verify-scripts snoeien

**Doel** — Een handvol verify-scripts die elk iets bewaken wat anders niemand ziet. Minder scripts betekent kortere
servercontroles en minder herstel aan proeven in plaats van aan product.

**Vereiste kwaliteit** — De [principes](../../../CLAUDE.md#principes) en [testing.md](../../../.claude/rules/testing.md):
alleen essentiële controles, alleen de relevante draaien.

**Aanleiding.** Na [live-proeven-verwijderen](../.archive/live-proeven-verwijderen/spec.md) bevat `scripts/` 12 verify-scripts
(3082 regels). Een deel zijn proeven van één feature, zoals `verify-1b` en `verify-f2.6`.

## Resultaat

1. **Toets per script.** Een script blijft als het iets bewaakt dat geen unit- of integratietest dekt en dat bij een
   gewone wijziging kan breken: release, deploy, backup en acceptatiestart. De rest gaat weg.
2. **Selectie.** `verify-select.sh` en `scripts/README.md` noemen alleen de overgebleven scripts.

## Buiten deze opdracht

Unit- en integratietests ([testing.md](../../../.claude/rules/testing.md)) en de regel dat de bouwer alleen bewijs draait
([06, gearchiveerd](../.archive/06-controles-bij-de-server/spec.md)).

## Acceptatie

- Hooguit 8 verify-scripts plus `verify-lib.sh`; `sh scripts/verify-select.sh --check` slaagt.
- `sh scripts/check.sh` slaagt; de scripts die `verify-select.sh main` noemt, eindigen met exit 0.
- Erwin leest in het bouwverslag per geschrapt script in één zin waarom het weg kon.
