# Eerste analyse ASML: vraag te lang voor Codex

**Doel:** de passages in de eerste analyse en de aanbeveling zijn per aandeel begrensd op hun
omvang in de vraag. Bronmateriaal krijgt zoveel mogelijk van die ruimte. Lukt een beurt toch
niet, dan noemt de melding de oorzaak.
**Vereiste kwaliteit:** de [principes](../../../CLAUDE.md#principes). Gebruik de bestaande
passagegrens van 300.000 tekens en de bestaande Codex-adapter. Er komt geen tweede route bij.
ASML is het proefgeval.
**Vastgelegd:** 6 december 2026 (besluit Erwin: "Bugfix schrijven"). Specreview 293: review 1.
**Git-basis bij onderzoek:** `2bdb17467cb02eccf84ed057fbac1a4b8627cb4f`

## Symptoom

ASML → Analyse → **Opnieuw opstellen** mislukt na 1,8 seconde in de stap aannames. De kaart
"Eerste analyse mislukt" toont alleen: "de Codex CLI meldde een fout (exitcode 1)".
Bron: snapshot `9775bb3e` op aimm-dev, peildatum 6 december 2026, gestart om 13:17.

## Oorzaak

De vraag is 1.174.634 tekens lang. Codex 0.172.0 neemt hooguit 1.048.576 tekens aan. Dat is
gemeten in de API-container van aimm-dev, met dezelfde vraag (`_invoer`, alleen lezen) en
dezelfde Codex-aanroep. De uitkomst was exit 1, met op stderr: `input_too_large`,
`max_chars` 1048576 en `actual_chars` 1174634.

| Deel van de vraag | Tekens |
|---|---|
| `passages` (3.032 stuks) | 744.765, waarvan 299.927 tekst |
| `snapshot` | 237.027 |
| `boekjaarhistorie` en `historische_waardering` | ~162.000 |
| aannamevorm, instructie en overig | ~30.000 |

1. **De passagegrens telt alleen de tekst.** `Evidence.aanbevelingspassages`
   (`backend/src/aimm/evidence/api.py`, r. 1951) stopt bij 300.000 tekens tekst. In de vraag
   krijgt elke passage `document_id`, `position` en `extractierevisie` mee
   (`eerste_analyse_prompt.py`, r. 250; `aanbeveling_prompt.py`, r. 242). Dat kader is
   gemiddeld 147 tekens. ASML heeft veel korte passages, onder meer uit SEC-bijlagen, dus het
   kader komt uit op 445.000 tekens. Ahold slaagde op 4 december, omdat de passages daar
   langer zijn.
2. **De melding verbergt de oorzaak.** `_answer` in `backend/src/aimm/evidence/adapters/codex.py`
   leest alleen stdout. De weigering staat op stderr, dus de reden wordt alleen "exitcode 1".

## Gewenst gedrag

1. **Passages per document in de vraag.** Beide vragen geven `passages` als een lijst met per
   document `{"document_id", "extractierevisie", "passages": [[positie, tekst], …]}`. Daardoor
   staan ID en revisie één keer per document in de vraag in plaats van per passage. De
   instructie van de aanbeveling noemt al "document_id en positie". Beide vragen zeggen
   in één zin dat een bron deze twee waarden uit die lijst noemt. Eén gedeelde functie in
   Application maakt deze vorm voor beide vragen.
2. **De grens telt de omvang in de vraag.** `aanbevelingspassages` houdt haar grens van
   300.000 tekens. Ze telt nu de JSON-lengte van elke passage als `[positie, tekst]`,
   inclusief escaping, plus de JSON-lengte van het kader bij de eerste passage van elk
   document. De volgorde, het stoppen bij de eerste passage die niet meer past en het
   resultaattype blijven zoals nu. `analysis_decisions` toetst citaten dus tegen dezelfde
   set als de vraag.
3. **Een Codex-fout noemt de melding van de CLI.** `_Turn` neemt stderr mee. Bij een exitcode
   ongelijk aan 0 komt de eerste regel op stderr die met `Error:` begint, in de reden van elke
   Codex-poort. Die regel wordt afgekapt op 300 tekens; URL's en paden gaan eruit. Een 401
   blijft "de Codex-login is ongeldig of verlopen". Zonder zo'n regel blijft de huidige tekst
   met de exitcode.

## Acceptatie

- Pure test van `aanbevelingspassages` met 5.000 synthetische passages van 100 tekens over
  twee documenten. De JSON van de passages in de vraag, zoals de functie uit punt 1 die
  maakt, is hooguit 300.000 tekens. Met de volgende passage erbij zou het meer zijn.
- Pure test van `_answer` met exit 1 en op stderr
  `Error: turn/start: … Input exceeds the maximum length of 1048576 characters …`. De reden
  bevat "Input exceeds the maximum length". Met exit 1 zonder stderr blijft de oude tekst
  met de exitcode.
- `sh scripts/check.sh` slaagt.
- Wat Erwin daarna ziet: bij ASML → Analyse → **Opnieuw opstellen** start de stap aannames
  en toont de kaart "wordt opgesteld". De vraag is dan ongeveer 730.000 tekens. Eindigt een
  beurt toch met een fout, dan noemt de kaart de melding van Codex.

## Beschermde invarianten

- De rekenkern en de antwoordschema's veranderen niet.
- Citaten blijven alleen geldig uit de passages die de vraag kreeg.
- Geen migratie. Bestaande analyses en opdrachten blijven zoals ze zijn.

## Buiten deze opdracht

- Een grens op snapshot, `boekjaarhistorie` en `historische_waardering`. Bij ASML zijn die
  samen ongeveer 400.000 tekens. Ze zijn nu niet begrensd.
- Een eigen lengtecontrole vóór de Codex-aanroep. Codex weigert zelf, en punt 3 maakt dat
  zichtbaar.
