# Feit, berekening en aanname gescheiden, en gereed vóór de analyse

**Status:** accepted
**Doel:** AIMM geeft nooit een advies dat op ontbrekende, verouderde of vermomde gegevens rust. Elk getal is
herkenbaar als feit (de bronwaarde, ongewijzigd), berekening (formule op feiten) of aanname (reden en bron), van
snapshot tot rapport. Vóór de analyse staat vast of het snapshot gereed is.
**Vereiste kwaliteit:** de [principes](../../../../CLAUDE.md#principes), de
[codestandaard](../../../../.claude/rules/coding-standards.md) en [testing.md](../../../../.claude/rules/testing.md).
Hergebruik de oorsprong `afgeleid` van `SnapshotValue` ([contracts.py](../../../../backend/src/aimm/evidence/contracts.py)),
de volledigheidscontrole `overview` ([completeness.py](../../../../backend/src/aimm/evidence/completeness.py)), de herkomst
per invoerpost in `_vul_in` ([_run_input.py](../../../../backend/src/aimm/analytics/_run_input.py)) en de bronnoten van het
rapport ([rapport_schema.py](../../../../backend/src/aimm/application/rapport_schema.py)). Geen nieuwe bron, geen migratie.
**Methode met bron:** geen nieuw rekenwerk. TTM blijft boekjaar + YTD − vorig YTD of de som van vier kwartalen, en de
grondslagtoets blijft (besluit D2, [canonical-validatie](../../../../project/aimm_canonical_validatie.md)); alleen de
soort van de uitkomst verandert.

## Probleem

1. Een herschaalde TTM (bronwaarde × factor, `_rebased` in completeness.py) en een TTM uit kwartalen houden de oorsprong
   `bevestigd`; het rapport citeert ze als ESEF- of SEC-waarde.
2. Werkkapitaal komt zonder reden binnen of uit de basislijn (ratio × omzet) met lege herkomst; het rapport toont geen
   bron en geen aanname.
3. Een maat (V0, EV/EBITDA) zegt niet of er een aanname in zit.
4. Een gat of een verouderd kwartaal blijkt pas tijdens of na de analyse: in run 519 stopten 11 van 17 aandelen
   halverwege.

## Resultaat

- **Snapshot:** alleen ongewijzigde bronwaarden zijn feiten. Elke berekening, ook een TTM met of zonder factor,
  krijgt oorsprong `afgeleid` met formule en onderliggende feiten.
- **Rekeninvoer:** elke invoerpost is een snapshotverwijzing, een berekening met formule, of een aanname met reden en
  bron. Een lege herkomst bestaat niet meer.
- **Gereedheid:** vóór de analyse meldt `overview` per vereist begrip feit, berekening, ontbrekend of verouderd
  (een bron bevat op de peildatum volgens de bestaande uitlijning een nieuwer verslagkwartaal dan de opening).
  Na geslaagde P0-controle vraagt de analyse de agent om ontbrekende invoer.
  Vóór het advies telt een aanname met reden en bron mee.
  Bij veroudering of resterende tekorten volgt **geen oordeel** met de lijst. De rest van de analyse loopt door.
- **Rapport:** elke bronnoot noemt haar soort (feit, berekening, aanname). Het oordeel noemt de aannames waarop het
  rust, met reden. De eigenaar ziet in één oogopslag waarom een advies er wel of niet is.

## Meetbare acceptatie

- `sh scripts/verify-select.sh` groen op de branch.
- Per regel één normaal en één faalgeval: herschaalde TTM wordt `afgeleid` met formule; werkkapitaal uit de basislijn
  krijgt herkomst berekening; een nieuwer verslagkwartaal geeft **geen oordeel**. Zonder P0 in de rekenvaluta
  stopt de analyse vóór de agentvraag. Bij andere tekorten noemt het advies de aanname.
  Zonder aanname volgt **geen oordeel**.

## Beoordeelbare acceptatie

- Een lezer zonder code ziet bij elk getal in het rapport of het feit, berekening of aanname is.
- Geen tweede route: de gereedheid is de bestaande volledigheidscontrole, geen nieuwe module.

## Beschermde invarianten

- Geen getal in een bestaand oordeel verandert, behalve dat een advies op verouderde of ontbrekende data **geen oordeel**
  wordt.
- Oude snapshots en runs blijven leesbaar; `keuze` blijft leesbaar zoals nu.
- Bronvolgorde D2 en de 0,5%-tolerantie blijven.

## Acceptatietest eigenaar

`sh scripts/verify-proefset-live.sh --acceptatie --alleen ASML.AS,LULU.US`

Erwin opent daarna de rapporten van ASML en Lululemon. ASML toont EBIT en afschrijvingen als berekening met de
werkelijk gebruikte formule en onderliggende feiten. Bij herschaling volgens de bestaande grondslagtoets staat ook
de factor in de formule. Lululemon toont **geen oordeel** bij een opening op Q2 terwijl Q3 bekend is, of een advies op Q3
als Q3 in het snapshot staat.
