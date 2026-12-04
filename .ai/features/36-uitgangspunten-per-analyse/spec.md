# Uitgangspunten per analyse

**Doel** — Voor elk aandeel kiest de belegger de horizon bij de eerste analyse, en probeert hij daarna andere
scenariokansen en persoonlijke normen uit op een bestaande analyse. AIMM rekent de variant zonder agent door met de
reden van de belegger. Hij ziet daarbij het verwachte rendement naast zijn normen.

**Vereiste kwaliteit** — De [principes](../../../CLAUDE.md#principes): de bestaande **Nieuwe analyse**, de normen met
herkomst (`NORMEN` in `_run_input.py`) en de normalisatie van gewichten in de rekenkern hergebruiken; geen nieuwe
rekenregel. Besluit Erwin, 4 december 2026 (canvas, pagina *Uitgangspunten*). Bouw na
[spec 11](../.archive/11-valuta-als-gegeven/spec.md): normen en verwacht rendement gelden in de rekenvaluta. Ontwerp:
[design.md](design.md).

**Aanleiding.** De `$aandeel`-skill liet de belegger horizon, kansen en normen per analyse kiezen. In AIMM gelden de
normen alleen als beslisprofiel voor alle analyses, kiest de agent horizon en kansen, en kiest **Nieuwe analyse** alleen
snapshot en ouderanalyse (`NewAnalysisRequest`).

## Resultaat

1. **Horizon.** **Eerste analyse opstellen** neemt een horizon van 1, 2, 3 of 5 jaar; zonder keuze 5. De opdracht
   bewaart hem, de agent krijgt hem als gegeven in de bestaande invoer, en `los_op` zet `h` op die waarde.
2. **Kansen en normen in Nieuwe analyse.** `NewAnalysisRequest` neemt naast ouder en snapshot optioneel `kansen`
   (positief, basis, tegenvaller, negatief; niet negatief, som groter dan nul) en `normen` (koopnorm q, houdgrens,
   verliesbudget, concentratiegrens), en een `reden` die verplicht is zodra één van beide is gegeven. AIMM zet de
   gegeven waarden met die reden in de aannames van de ouder; de rekenkern normaliseert de kansen zoals nu. AIMM
   berekent en bewaart de variant zonder agent of webrequest. De bestaande [aanbevelingsopdracht](../.archive/aanbeveling-opdracht/spec.md)
   start na opslag op de achtergrond. De variant is direct beschikbaar. Per scenario bepaalt de genormaliseerde kans
   of er iets is gewijzigd. Een gelijke kans behoudt de herkomst en reden van de ouder. Ongewijzigde normen volgen
   het huidige gedrag. Een houdgrens boven de koopnorm blijft de bestaande weigering.
3. **Herkomst.** Een gewijzigde genormaliseerde kans of een gegeven gewijzigde norm draagt in de herkomst
   `{"bron": "eigenaar", "reden": …}`. De bestaande tabel *Gewijzigde invoer* toont oud naast nieuw, voor kansen
   op dezelfde genormaliseerde schaal als de analyse.
4. **Scherm.** Volgens [design.md](design.md): de horizon bij **Eerste analyse opstellen**, en in **Nieuwe analyse**
   de schaal met het verwachte rendement van de ouder tegen de normen, kansen en normen naast die van de ouder, en
   *Waarom deze variant?*. Ontbreekt een getal voor de schaal in de analyse-API (verwacht rendement, koopgrens,
   positielimiet), dan levert de API het uit de opgeslagen uitvoer.
5. **Wat Erwin ziet.** Bij **Eerste analyse opstellen** de horizon; in **Nieuwe analyse** zijn normen naast het
   verwachte rendement van de ouder, en na **Analyse maken** binnen seconden een nieuwe analyse met oud naast nieuw.

## Meetbare acceptatie

- **Nieuwe analyse.** Eén integratietest: kansen 3/10/4/3, koopnorm 11% en een reden geven een nieuwe analyse met
  gewichten 15/50/20/15, q 0,11 en herkomst `eigenaar`; dezelfde wijziging zonder reden geeft 422.
- **Horizon.** Eén test: een opdracht met horizon 3 geeft een run met `h` = 3; horizon 4 geeft 422.
- `sh scripts/check.sh` en `sh scripts/api-types.sh` (zonder verschil) slagen.
- Registreer `36-uitgangspunten-per-analyse` bij de ketenstap `eersteanalyse`.

## Beoordeelbare acceptatie

In de Ahold-run heeft de analyse de gekozen horizon. De nieuwe analyse met eigen kansen en normen draagt die waarden,
de reden en de scenario's van de ouder; de schaal toont het verwachte rendement uit de API van de ouder.

## Beschermde invarianten

- Rekenregels, beslisprofiel, prompts (op de gegeven horizon na) en opgeslagen runs blijven gelijk; de ouder blijft.
- **Nieuwe analyse** zonder kansen of normen behoudt het bestaande gedrag, inclusief de aanbevelingsopdracht na opslag.
- De toets van de omgerekende P0 aan de rekenvaluta van de ouder (spec 11, resultaat 5) blijft.

## Buiten deze opdracht

Ke als invoer, huidige positie en AFBOUWEN, een andere horizon kiezen in **Nieuwe analyse**, en normen vanuit dit
paneel als standaard opslaan.

## Acceptatietest eigenaar

`sh scripts/verify-ahold-keten-live.sh --acceptatie` zet Ahold klaar via de stap `eersteanalyse`.
Erwin kiest horizon 3 jaar en klikt **Eerste analyse opstellen**; daarna opent hij **Nieuwe analyse**, wijzigt
kansen en koopnorm met een reden, klikt **Analyse maken** en ziet resultaat 5.
