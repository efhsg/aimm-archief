# Lichte opdracht

**Vervallen op 10 december 2026 (besluit Erwin).** De werkwijze ging de andere kant op: specreview 293 geldt ook voor bugfixes, en de live acceptatieregel en de proef op de branch blijven.

**Doel** — Een opdracht voor de lus is kort: doel, resultaat en hoe Erwin het ziet. Geen verplichte specreview en
geen live ketenproef per feature. De lus start sneller en een herstelronde hangt niet aan externe bronnen.

**Vereiste kwaliteit** — De [principes](../../../../CLAUDE.md#principes). Kwaliteit komt uit het doel van de agents, niet
uit vaste koppen of extra controles. Regels plus één script; een kleine branch volstaat.

**Aanleiding.** [workflow.md](../../../../.claude/rules/workflow.md) (`:20–38`) eist vijf vaste koppen, een live regel
`sh scripts/verify-<naam>-live.sh --acceptatie` voor live data, en specreview 293 vóór de commit. Run 275 liep vier
keer vast op de live keten (HTTP 429 en andere externe fouten). De hook (`.promptmanager/acceptance-start.sh:95–118`)
start zonder live regel al gewoon de acceptatieomgeving.

## Resultaat

1. **Specvorm.** Een spec heeft een doel en de koppen Resultaat en Acceptatie. Acceptatie zegt wat Erwin opent en
   ziet, en noemt hooguit de verify-scripts die de wijziging echt bewijzen. Andere koppen zijn vrij.
2. **Hook alleen omgeving.** Besluit Erwin (2 december): de AI-acceptatiestap van de lus is de proef; de hook start
   alleen de acceptatieomgeving. Het zoeken en draaien van een live script in `.promptmanager/acceptance-start.sh`
   (`:95–118` en het proefblok) gaat weg, net als de live regel in de spec. De volledige keten
   (`verify-ahold-keten-live.sh`) draait alleen op aanvraag van Erwin.
3. **Specreview op aanvraag.** Specreview 293 draait alleen als Erwin erom vraagt; anders gaat de spec na een
   zelfcheck op `main`.
4. `workflow.md` krijgt deze drie regels in plaats van de huidige; de tekst wordt korter.

## Buiten deze opdracht

De registratie in PromptManager, die nu vijf koppen eist, en de proefafhandeling; dat regelen de PromptManager-specs
`01-loop-vrije-specvorm` en `02-loop-proef-als-advies`. Bouw die eerst, of tegelijk.

## Acceptatie

- `CLAUDE.md` plus de regels zonder `ui.md` blijven onder 8.000 tekens en zijn korter dan nu.
- Erwin start een lus op een spec met alleen Doel, Resultaat en Acceptatie; de lus registreert haar en de hook start
  de acceptatieomgeving zonder live proef.
- `sh .promptmanager/acceptance-start.sh` op een spec met een oude live regel start de omgeving en draait dat script niet.
