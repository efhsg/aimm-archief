# Eindfase naast verkoop

**Doel** — Toon per scenario de impliciete economische multiple op H naast de verkoopaanname en de beschikbare
historische band. Zo is bij het oordeel "boven waarde" zichtbaar welke waardering P[H] impliceert. Bij ASML
(run `667bf5e0`) stond advies HOUDEN naast modelzone KOPEN en V0 €543,69. De impliciete multiple op H was voor
Basis 9,7× EBITDA bij verkoop tegen 27× en een band van 23,9–37,8×. Het Volgmoment noemde "op of onder €1.308,78 →
KOPEN" bij een koers van €1.223. Besluit Erwin, 9 december 2026: de
perpetuïteit blijft, de eindmultiple wordt zichtbaar. [Controle ASML, H1](../../../../artifacts/controle/ASML-2026-12-08/verslag.md) (lokaal).

**Vereiste kwaliteit** — De [principes](../../../../CLAUDE.md#principes) en de
[codestandaard](../../../../.claude/rules/coding-standards.md). De aanbeveling krijgt de gegevens en maakt zelf de afweging.

## Resultaat

1. **Run.** Leid `eindmultiple` per scenario af uit P[H] door de bestaande verkoopbrug (`multiplebasis` in
   `analytics/returns.py`) om te keren. Geef bij een onbruikbare P[H] of brug een maat met reden en bij een vast
   bedrag of economische verkoop ‘niet van toepassing’ met reden. Curve-anker `fundamenteel` gebruikt de waarde van Basis.
2. **Aanbeveling.** Geef per scenario `verkoopmultiple`, `eindmultiple` en een beschikbare historische band van
   dezelfde maat of een status bij afwezigheid. Breid ‘vergelijk omslag_k_e met eigenvermogenskosten’ uit met de
   afweging van de impliciete economische multiple op H tegen de verkoopmultiple en de beschikbare band per scenario.
3. **Volgmoment.** Volgmoment en volgtabel tonen vanaf KOPEN alleen ‘boven’ de koersdrempel voor q, vanaf
   VERKOPEN alleen ‘op of onder’ de koersdrempel voor de houdgrens en vanaf HOUDEN beide uitgangen. Bij gelijkblijvende
   kasstromen is de getoonde drempel op de gebruikte koersprecisie de hoogste slotkoers die de bijbehorende norm
   haalt volgens dezelfde modelzonetoets als de run, inclusief de rekentolerantie van MVP A.10 waar die geldt.
   Noem de eerstvolgende modelzone die op die koersprecisie bereikbaar is. P0 haalt geen van de getoonde uitgangen.
   Zonder modelzone blijft de huidige tekst.
4. **Wat Erwin ziet** ([design](design.md)). In **Analyse → Scenario's** staat de impliciete economische multiple op H
   per scenario. De tegel Omslag-kₑ en het rapportvak ‘Boven/Onder waarde’ op p. 1 tonen die voor Basis en voegen de
   bijbehorende band toe als die beschikbaar is. Het rapport toont het Volgmoment volgens resultaat 3.

## Meetbare acceptatie

- `sh scripts/check.sh` slaagt, net als de integratietests die `sh scripts/verify-select.sh main` noemt.
- Eenheidstest eindmultiple met de horizonbrug van ASML Basis (P[H] 761,5381; aandelen 385.421.338,84; schuld
  4.390,9 mln; cash 6.000 mln; kortlopende beleggingen 405,9 mln; EBIT 27.982,17 mln; afschrijvingen 2.196,91 mln):
  9,659× met tolerantie 0,001. De afgeleide P/FCFE bij overtollige kas levert via de verkoopbrug weer P[H] op.
  Bij een vast verkoopbedrag en economische verkoop is de maat ‘niet van toepassing’.
- Volgmoment bij KOPEN toont alleen ‘boven’ de koersdrempel voor q, met HOUDEN als eerstvolgende zone of
  VERKOPEN als de twee koersdrempels samenvallen. Bij HOUDEN verschijnen beide uitgangen volgens resultaat 3.
- `test_aanbevelingsopdracht.py` vergelijkt per scenariorol de ontvangen verkoopmultiple, eindmultiple en band of bandstatus.

## Beoordeelbare acceptatie

Eén functie levert zowel het curve-anker `fundamenteel` in `analytics/run_output.py` als de scenariowaarden.

## Beschermde invarianten

- Koopgrens, IRR, V0, P[H], omslag-kₑ en modelzone veranderen niet. Bestaande runs veranderen niet; zonder
  `eindmultiple` tonen scherm en rapport "—".

## Buiten deze opdracht

- De perpetuïteit vervangen of een overgangsfase toevoegen; een regel die afwijken van de modelzone beperkt.

## Acceptatietest eigenaar

`sh scripts/verify-ahold-keten-live.sh --acceptatie`
De bouw zet `56-eindfase-naast-verkoop` bij de stappen `eersteanalyse`, `aanbeveling`, `apitoon` en `voorpagina` in de
stappentabel. Toets in de bestaande Ahold-EV/EBITDA-run elke `eindmultiple` in de maat van haar verkoopaanname en
vergelijk Basis numeriek met curve-anker `fundamenteel` (tolerantie 0). Erwin ziet in **Ahold → Analyse** de kolom en
de regel met band bij Omslag-kₑ en in het rapport op p. 1 dezelfde regel. Toets de drempels volgens resultaat 3 op
p. 2 (`r2rapport`) en p. 1 en 5 (`voorpagina`). P0 haalt geen van de getoonde drempels.
