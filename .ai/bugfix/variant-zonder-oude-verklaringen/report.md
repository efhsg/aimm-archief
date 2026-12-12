# Variant zonder verouderde verklaringen

**Status:** open
**Methode met bron:** Een verklaring hoort bij de berekening die zij verklaart. AIMM past die regel al toe bij een
herziening met agent: "Een bevestigde verklaring, ook die van het vertrekpunt, blijft alleen bij dezelfde berekening
staan" (`_KasbrugContext` in `application/eerste_analyse.py`, vergelijking via `_kasbrugbasis`). Een variant zonder
agent volgt dezelfde regel.
**Doel:** Een nieuwe analyse als variant (zonder agent) neemt geen kasbrugverklaring en geen beslissende lacunes van
haar ouder over die bij een andere berekening of een ander snapshot horen. Zo leest de aanbeveling geen tegenstrijdigheid
die niet bestaat. Dat geldt voor elk aandeel.
**Vereiste kwaliteit:** de [principes](../../../CLAUDE.md#principes), [codestandaard](../../../.claude/rules/coding-standards.md)
en [testing.md](../../../.claude/rules/testing.md); het bestaande mechanisme hergebruiken (`snapshotvariant` in
`analytics/snapshotvariant.py`, `Runs.nieuwe_analyse`, de vergelijking `_kasbrugbasis` en de kasbrugtoets in
`analytics/kasbrug.py`); één regel voor herziening en variant; geen nieuw veld, geen UI-wijziging.
**Vastgelegd:** 12 december 2026, uit bevinding H2 van de controle van Lululemon (analyse nr. 3, `944d2b1f`,
snapshot `367f81b0`; [verslag](../../../artifacts/controle/LULU-2026-12-12/verslag.md), lokaal) en M2 van de controle
van ASML (analyse nr. 2, `7e4d29b6`; [verslag](../../../artifacts/controle/ASML-2026-12-12/verslag.md), lokaal).

## Symptoom

Lululemon, analyse nr. 3 (variant van nr. 2 op een nieuw snapshot): de kasbrugtoets rekent Basis-J1 USD 1.086,34 mln
tegen USD 921,68 mln gerealiseerd, status afwijkend. De verklaring daarbij komt woordelijk uit nr. 1 en 2 en noemt
"basis-J1 USD 610,32 mln". De aanbeveling leest dat als "intern tegenstrijdige kasbrug" en adviseert HOUDEN tegen de
modelzone KOPEN in. Ook de lacune "P0 gebruikt slot 8 december 2026" kwam mee, terwijl P0 de slotkoers van
11 december is. Bij ASML nam analyse nr. 2 de negen lacunes van nr. 1 woordelijk over, waaronder "Werkkapitaal
combineert verschillende peildata" (opgelost door run 471) en "TTM-EBIT uit US GAAP" (opgelost door run 477).

## Oorzaak

`snapshotvariant` kopieert alle aannames van de ouder behalve de normen, dus ook `kasbrugafwijking` en
`beslissende_lacunes`. De kasbrugtoets telt een overgenomen verklaring als "verklaard", ook als de berekening die zij
verklaarde veranderde. Bij een herziening met agent bewaakt `_KasbrugContext` dit wel; bij een variant zonder agent
niet.

## Gewenst gedrag

1. **Kasbrugverklaring alleen bij dezelfde berekening.** Een variant behoudt `kasbrugafwijking` van de ouder alleen
   als haar kasbrugberekening gelijk is aan die van de ouder (`_kasbrugbasis`, dezelfde vergelijking als bij een
   herziening). Anders vervalt de verklaring: de kasbrugtoets meldt dan bij een verschil boven 10% "afwijkend ·
   onverklaard" met de bestaande reden. Herziening en variant gebruiken daarvoor één gedeelde vergelijking.
2. **Lacunes horen bij hun snapshot.** Een variant op een ander snapshot dan de ouder neemt de beslissende lacunes van
   de agent niet over. Lacunes die AIMM zelf per run toevoegt (zoals het indexvoorbehoud) blijven. Een variant op
   hetzelfde snapshot (alleen andere kansen of normen) houdt de lacunes van de ouder.

*Erwin ziet bij een nieuwe analyse van Lululemon een kasbrug "afwijkend · onverklaard" zonder de USD 610,32 mln van
analyse nr. 2, en geen lacune over P0 van 8 december; de aanbeveling noemt geen kasbrugconflict meer.*

## Acceptatie

- `backend/tests/test_nieuwe_analyse.py` of `backend/tests/test_nieuwe_analyse_integration.py`, door bestaande tests
  aan te passen of aan te vullen, per regel één normaal en één faalgeval: een variant met dezelfde kasbrugberekening
  houdt de verklaring; een variant met een andere berekening verliest haar en toont "onverklaard"; een variant op een
  ander snapshot heeft geen lacunes van de ouder maar wel het eigen voorbehoud; een variant op hetzelfde snapshot met
  andere kansen houdt de lacunes.
- `sh scripts/check.sh` slaagt, net als de integratietests die `sh scripts/verify-select.sh main` noemt.

## Beschermde invarianten

- Bestaande runs, aanbevelingen en hun uitkomst blijven gelijk.
- De herziening met agent (`_KasbrugContext`) gedraagt zich als nu.
- Aannames en hun redenen, behalve `kasbrugafwijking` en `beslissende_lacunes`, gaan zoals nu mee naar de variant.

## Buiten deze opdracht

- Redenen van andere aannames met getallen uit de ouder (zoals de methodereden "omzet valt terug op boekjaar 2025").
- P0 in de invoer van de aanbeveling (todo, controle ASML 12 december M1).
- Een agentbeurt na elke variant.
