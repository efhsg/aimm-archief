# Documentketen 4a: tekstbegrippen in het snapshot

**Doel** — Voor het prijsoordeel staan de bedrijfsverwachting, het kapitaalbeleid en de hoofdrisico’s als begrippen
met letterlijke citaten in het snapshot en in Bevestiging. Zo krijgen groei, uitkering en stresspad een anker.
Goed genoeg: alleen citaten met vindplaats, geen velden, geen publicatiedatum, geen tweede bron. Stap 4a van de
[documentketen](../../../../project/evaluaties/documentketen.md#besluiten); voorstel en review:
[tekstbegrippen](../../../../project/evaluaties/tekstbegrippen.md).

**Vereiste kwaliteit** — De [principes](../../../../CLAUDE.md#principes) en [testing.md](../../../../.claude/rules/testing.md).
Bestaande mechanismen: catalogus (`evidence/catalog.py`, `guidance`, `dividend_inkoopbeleid`), leesbehoefte
(`analytics/leesbehoefte.py`), de cijferrun met haar controle (`evidence/figures.py:180`) en de bronregels
(`evidence/completeness.py`). Geen tweede leesroute; geen nieuwe rekenversie.

**Aanleiding.** ASML, 11 december 2026: Basis rekent jaar 1 met 5% omzetgroei; de verwachting van het bedrijf
(€ 43–45 mrd voor 2026) stond alleen in een passage. Niemand vraagt de tekstbegrippen nu: ze staan niet in de
leesbehoefte, de controle weigert alles zonder getal, en één bron telt niet zonder keuze.

## Resultaat

1. **Drie begrippen, eenheid tekst, bron D, op de peildatum, niet verplicht.** `guidance`: de laatste vooruitblik van
   de onderneming, met doelen voor de middellange termijn. `kapitaalbeleid` (vervangt `dividend_inkoopbeleid`):
   uitkeringsbeleid, lopend inkoopprogramma, norm voor kas of schuld. `hoofdrisicos`: de eigen samenvatting van de
   onderneming (EU: principal risks; VS: samenvatting van Item 1A; zonder samenvatting de koppen van de
   risicofactoren), alleen uit het jaarverslag.
2. **De cijferrun leest ze.** Per tekstbegrip levert de lezer een of meer letterlijke citaten, elk met zijn passage.
   Elk citaat staat letterlijk in zijn passage (witruimte genormaliseerd) of wordt met reden geweigerd.
3. **Eén citaat telt.** Een tekstbegrip met een geldig citaat telt zonder keuze. Bij twee documenten telt dat met de
   laatste verslagperiode; het andere blijft zichtbaar. De aannamebeurt krijgt de snapshotwaarde mee. Eén zin in
   `prompts/aanname.md` noemt de drie begrippen in het snapshot en vraagt een reden bij afwijking van guidance.
   *Erwin ziet in Bevestiging bij ASML guidance, kapitaalbeleid en hoofdrisico’s, elk met citaat en een link naar de
   vindplaats.*

## Buiten deze opdracht

Stap 4b (passages en extra zoekbeurt weg, adviesbronnen naar het snapshot); consensus (besluit 4 december,
Analistenvisie); bedrijfsprofiel; publicatiedatum; guidance uit 8-K-persberichten; tonen in ‘Aannames in beeld’.

## Meetbare acceptatie

- Per regel één normaal en één faalgeval: twee letterlijke citaten voor één begrip uit verschillende passages van
  hetzelfde document tellen; een citaat dat niet in zijn passage staat, wordt geweigerd; van twee documenten telt
  dat met de laatste verslagperiode; `hoofdrisicos` uit een kwartaalbericht telt niet.
- Bestaande snapshots en runs blijven gelijk; de controle van getallen verandert niet.
- `sh scripts/check.sh` slaagt, net als de integratietests die `sh scripts/verify-select.sh main` noemt.

## Beoordeelbare acceptatie

Erwin ziet in Bevestiging de drie begrippen met een citaat dat hij in het document terugvindt.

## Beschermde invarianten

- Bestaande snapshots, runs en hun uitkomst blijven gelijk.
- Geen HTTP of LLM binnen een open transactie.

## Acceptatietest eigenaar

`sh scripts/verify-kwartaalopening-uit-kwartaalbericht-live.sh --acceptatie`. Het script importeert nu ook het
ESEF-jaarverslag, zoals de normale import doet. Erwin opent het ASML-snapshot uit het log en ziet de drie begrippen
met citaat in Bevestiging.
