# Herstelverslag R2 — Analyse-pagina: eerst het antwoord

## Bevindingen

| Bevinding | Herstel | Bewijs in `scripts/invoerbehoud.mjs` |
|---|---|---|
| R2-F1 | Elk teken is een anker van breedte 0 op het midden van zijn zone; de stip (`.ladder-dot`) staat gecentreerd op dat anker, het label (`.ladder-mark-text`) apart rechts ervan, of links bij een anker voorbij 70%. Het label verschuift de stip niet meer. | Nr. 11 op 375 px (koopgrens 30,00, houdprijs 30,10, koers 36, advies HOUDEN): het midden van de stip ligt binnen de randen van `.ladder-houden` (±0,5 px), label ‘advies’ in beeld, geen horizontaal scrollen. |
| R2-F2 | De titelregel bij `mislukt` begint met de opgeslagen oorzaak in gewone woorden (`failureText`): de bekende validatieredenen van het volgmoment krijgen een vaste Nederlandse zin; een ander veldpad wordt ‘Bij {veld}: …’; andere redenen staan er zoals opgeslagen. De letterlijke melding blijft in de open sectie. | Nr. 11 met reden `volgmoment.drempel: begrip en periode vereist`: titelregel ‘mislukt Bij de drempel ontbreken het begrip en de periode · …’, zonder ‘volgmoment’; alert met de letterlijke reden. |
| R2-F3 | De controle op een ontbrekend stressverlies keert terug naast die op het conditionele verlies. | Nr. 10: ‘— verlies in het stresspad: Stresspad ontbreekt.’; nr. 11: ‘40,00% verlies in het stresspad conditioneel Buffertekort in jaar 2.’ |

## Rode serverproef #5198

Het volledige log (`/projects/aim/.loop-verify-295-5198/…`) staat niet op deze machine, dus de falende assertie
en de broncommit kon ik daar niet uitlezen. Het fragment toont nr. 7 na de geslaagde herlezing (melding ‘27 nov
2026’, geen open paneel). De eerstvolgende stap is **Nieuwe analyse** openen voor de variant op 25 november.
Gevonden risico in deze opdracht: de nieuwe kopregel ‘… · t.o.v. nr. 6: …’ is op 1280 px zo lang dat de knoppen
onder de titel springen, en hun plek hangt van het lezen van de lijst af. Herstel: de titelkolom krijgt
`flex: 1 1 20rem; min-width: 0` (vanaf 481 px), zodat de knoppen rechts blijven. De proef controleert na beide
klikken op **Nieuwe analyse** nu eerst dat het paneel zichtbaar is, zodat een volgende afwijking precies die stap noemt.
Het 503-invoerbehoud, de geblokkeerde zone en het 409-verwijderen op 375 px blijven ongewijzigd.

## Uitgevoerd bewijs

Steeds op een tijdelijke lokale commit van de werkboom, daarna `git reset --soft HEAD~1` en `git reset` (HEAD blijft `a4a3bd9`).

| Commando | Exit | Log |
|---|---|---|
| `cd frontend && pnpm exec tsc --noEmit -p .` en `pnpm exec eslint src/components/security-analyses.tsx` | 0 | — |
| `sh scripts/verify-invoerbehoud.sh`, 3× met R2-F1 t/m R2-F3 | 0 | `artifacts/r2-invoerbehoud-{1,2,3}.txt` |
| `sh scripts/verify-invoerbehoud.sh`, 2× met daarbij de kopkolom en de paneelcontrole | 0 | `artifacts/r2-invoerbehoud-na-{1,2}.txt` |

Gewijzigd: `frontend/src/components/security-analyses.tsx`, `frontend/src/app/globals.css`, `scripts/invoerbehoud.mjs`.
Niet gedraaid: de volledige `sh scripts/check.sh`.
