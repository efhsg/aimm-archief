# Rapport toont gevoeligheden onleesbaar en meldt altijd te weinig argumenten

**Status:** open
**Vastgelegd:** 27 november 2026 (verzoek Erwin: rapport gelijk aan dat van de Codex-skill)
**Herkomst:** Ahold-run `3527a014` (nr. 13) op aimm-dev, op `101c118`; alleen-lezend gerenderd in de API-container.
**Git-basis bij onderzoek:** `16225d3`
**Spec:** [R2-rapport](../../features/.archive/r2-rapport/spec.md), Resultaat 3.1 en 3.3.

## Symptoom

1. **Gevoeligheden op p. 1.** Run 13 toont bijvoorbeeld:
   - ‘Verkoopmultiple 10% lager (ev ebitda 4,986, ev ebitda 5,724, bij P0 €35,73)’;
   - ‘Kans Negatief 20% (gewicht 0,2, gewicht 0,4)’.

   Het veldnaampad is gebruikt als label, en welk scenario welke waarde krijgt, ontbreekt.
2. **Argumenten op p. 3.** Er staat altijd ‘Beperking: minder dan twee onderbouwde argumenten aangeleverd.’, ook bij
   een volledige aanbeveling.

## Oorzaak

1. `_aanname` in `backend/src/aimm/application/rapport_schema.py` (regel 513):
   - noemt per gewijzigd blad alleen de laatste padnaam (`ev_ebitda`, `gewicht`);
   - laat het scenario weg;
   - vergelijkt scenario’s op hun positie in de lijst, niet op `rol`.
   
   Een variant met een andere volgorde kan zo een echte wijziging overslaan.
2. P. 3 krijgt per kant hooguit één argument: risico voor ‘lager’ en kans voor ‘hoger’ (`rapport_schema.py`,
   `_pagina3`). `backend/src/aimm/report/valuation.py` (regel 146) toont de beperking al bij minder dan twee.

## Gewenst gedrag

1. **Gevoeligheden:** de aanname vergelijkt scenario’s op `rol` en noemt per gewijzigd blad het begrip met de
   scenario’s die het krijgen, met de scenarionamen van p. 1. Dezelfde waarde in meerdere scenario’s staat één keer,
   met die scenario’s erbij.
   - **EV/EBITDA:** de opgeslagen waarde met ‘×’.
   - **P/FCFE:** de opgeslagen keuze, ‘P/FCFE zonder herwaardering’.
   - **Gewicht:** het opgeslagen invoergewicht als ‘gewicht’, niet als percentage. Het model normaliseert gewichten,
     dus 0,2 is geen kans van 20%.

   Voorbeeld: ‘EV/EBITDA Negatief 4,986×; Tegenvaller, Basis, Positief 5,724×, bij P0 €35,73’. Andere aannames,
   zoals ‘verkoop € … per aandeel’ en q, blijven zoals ze zijn.
2. **Argumenten:** de beperking verschijnt alleen aan een kant zonder argument, met de tekst ‘Beperking: geen
   onderbouwd argument aangeleverd.’

## Acceptatie

- **Eenheidstests, elk met een normaal geval en een faalgeval:**
  - EV/EBITDA per scenario, P/FCFE en gewicht geven de tekst hierboven, zonder `ev ebitda` of `p fcfe`.
  - Een variant met dezelfde scenario’s in een andere volgorde noemt alleen de echt gewijzigde waarde.
  - Een kant met één argument toont geen beperking; een lege kant wel.
- De bestaande R2-toets op ‘Lagere verkoopwaardering (verkoop € … per aandeel, bij P0 …)’ in
  `scripts/verify-ahold-keten-live.sh` (regel 1104) slaagt ongewijzigd.
- `sh scripts/check.sh` slaagt.

`sh scripts/verify-ahold-keten-live.sh --acceptatie` voegt aan de R2-run met waarderingsbasis twee gevoeligheden
toe: EV/EBITDA per scenario en een ander gewicht voor Negatief en Basis. Het script haalt de PDF op en toetst op
p. 1 de waarden per scenario, en op p. 3 twee gevulde argumentkolommen zonder beperkingsregel. Erwin opent de gemelde
run-URL, klikt op **Rapport** en ziet leesbare gevoeligheden en geen beperkingsregel.
