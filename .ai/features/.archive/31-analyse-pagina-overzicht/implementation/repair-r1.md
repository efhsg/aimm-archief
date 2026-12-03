# Herstelverslag R1 — Analyse-pagina: eerst het antwoord

## Rode proef #5190 (`verify-invoerbehoud.sh`)

Eerste falende assertie (zelf gedraaid op de gecommitte HEAD `a4a3bd9`): `locator.click` wachtte 30 s op
**Analyse maken** in het paneel *Nieuwe analyse*. De pagina toonde ‘Analyse nr. 5’ twee keer. Oorzaak: in
`SecurityAnalyses` waren `AnalysisRequest` en de sectie *Alle analyses* broers met dezelfde React-key (`chosen`).
Bij de herrender na **Nieuwe analyse** dupliceerde React de kaart, en het paneel opende niet in de getoonde kopie.
Herstel: *Alle analyses* krijgt de key `alle-{chosen}`. De ENOTFOUND-regels horen bij de bewust API-loze proef.

## Bevindingen

| Bevinding | Herstel | Bewijs in `scripts/invoerbehoud.mjs` |
|---|---|---|
| R1-F1 | Kerncijfers tonen de opgeslagen waarde bij elke status, met statusbadge en eerste reden (`stored` + `Duiding`). | Nr. 11: ‘40,00% verlies in het stresspad conditioneel Buffertekort in jaar 2.’ |
| R1-F2 | De tekens ‘◆ model’ en ‘● advies’ staan in een eigen rij onder de balk, op het midden van hun zone, niet in het knippende zonevak; bij twee dicht bij elkaar liggende tekens op twee regels, aan de randen uitgelijnd. | Nr. 11 (koopgrens 30, houdprijs 30,10, koers 36, advies HOUDEN) op 375 px: ‘● advies’ in beeld en breder dan 30 px, geen horizontaal scrollen. |
| R1-F3 | Rendementsbalk en de vier vakken (en de titelregel) tonen opgeslagen waarden ook bij `conditioneel`; de balk zet de status achter het label, de vakken tonen badge en reden vóór de vaste regel. | Nr. 11: ‘Negatief 25% · −10,00% (conditioneel)’, geen ‘ontbreekt’; vak omzetgroei toont 3,00%. |
| R1-F4 | Het beslisvlak noemt het advies van de opgeslagen beslissing (`aanbeveling_id`); ‘Bij {nieuwste advies}’ staat weer alleen in het formulier, zoals vóór deze opdracht. | Nr. 11 vóór en na advies nr. 2: ‘Bij Advies nr. 1 · HOUDEN’. |
| R1-F5 | *These en tegenbewijs* wordt niet meer opnieuw gemonteerd bij een nieuw advies (key = tabbladbezoek); de versiekeuze volgt het nieuwste advies tot Erwin zelf kiest. De geneste uitklappen van Onderbouwing resetten op dezelfde manier bij het verlaten van het tabblad. | Nr. 11: open tijdens `bezig`, nog open na ontvangst van ‘These 2’. |
| R1-F6 | De titelregel bij `mislukt` luidt ‘advies niet opgesteld, de reden staat in de sectie · {tijd}’; de bestaande melding met de letterlijke reden blijft in de sectie. | Nr. 11 na herladen met reden `volgmoment.drempel: …`: titelregel zonder ‘volgmoment’, alert met de letterlijke reden. |
| Voorstel #25 | Bij een geblokkeerde modelzone blijft **Beslissing vastleggen** zichtbaar en secundair. | Nr. 10: knop zichtbaar, niet `btn-primary`. |

Het 503-invoerbehoud, de geblokkeerde zone en het 409-verwijderen op 375 px bleven ongewijzigd en slagen.

## Uitgevoerd bewijs

| Commando | Exit | Log |
|---|---|---|
| `sh scripts/verify-invoerbehoud.sh` op HEAD `a4a3bd9` (vóór herstel) | 1 | `artifacts/r1-invoerbehoud-voor.txt` |
| `cd frontend && pnpm exec tsc --noEmit -p .` | 0 | — |
| `cd frontend && pnpm exec eslint src/components/security-analyses.tsx` | 0 | — |
| `sh scripts/verify-invoerbehoud.sh` op een tijdelijke lokale commit met dit herstel, daarna `git reset --soft HEAD~1` | 0 | `artifacts/r1-invoerbehoud-na.txt` (`INVOERBEHOUD VERIFICATIE GESLAAGD`) |

Gewijzigd: `frontend/src/components/security-analyses.tsx`, `frontend/src/app/globals.css`, `scripts/invoerbehoud.mjs`.
Niet gedraaid: de volledige `sh scripts/check.sh`.
