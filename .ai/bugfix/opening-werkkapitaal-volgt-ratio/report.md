# Openingswerkkapitaal volgt de ratio

**Status:** open
**Methode met bron:** De mutatie in operationeel werkkapitaal is een investering; stand en verhouding tot de omzet
gebruiken dezelfde posten op hetzelfde balansmoment, zodat de mutatie alleen de omzetgroei volgt (McKinsey
*Valuation*, Koller e.a., H. 9; Aswath Damodaran, *Investment Valuation*, H. 10).
**Doel:** Een analyse rekent in jaar 1 geen kasstroom die alleen ontstaat doordat het openingswerkkapitaal en de
werkkapitaalratio verschillende posten of balansmomenten gebruiken. Dat geldt voor elk aandeel met kortlopende
contractverplichtingen boven de schulden aan leveranciers en een kwartaalopening.
**Vereiste kwaliteit:** de [principes](../../../CLAUDE.md#principes), [codestandaard](../../../.claude/rules/coding-standards.md)
en [testing.md](../../../.claude/rules/testing.md); het bestaande mechanisme hergebruiken (`werkkapitaalratio * opening.omzet`
in `analytics/basislijn.py`); geen UI-wijziging.
**Vastgelegd:** 11 december 2026, uit de beoordeling van het analysescherm van ASML (analyse nr. 1, `2be2fcae`,
snapshot 11 december 2026, rekenversie 22).

## Symptoom

De analyse toont **4,17% kasrendement jaar 1**, terwijl de FCFE-referentie van dezelfde analyse €8,4 mrd is (1,85% van
de beurswaarde). De runinvoer verklaart het verschil:

| Post | Waarde | Vindplaats |
|---|---|---|
| `opening.werkkapitaal` | €6.730,4 mln | voorraden + vorderingen per 30-9-2026 (EODHD) − contractverplichtingen per 31-12-2025 (ESEF 23718, €16.006,3 mln) |
| `werkkapitaalratio` Basis, jaar 1–5 | −1,258% | basislijn: (11.429,3 + 4.166,0 − 16.006,3) / 32.667,3, alles per 31-12-2025 |
| `opening.omzet` | €39.473,5 mln | twaalf maanden t/m 30-9-2026 |

De projectie zet het werkkapitaal in jaar 1 op ratio × omzet (`analytics/projection.py:62-63`): −1,258% × €44,2 mrd
= −€0,56 mrd. Tegen de opening van €6,73 mrd is dat een kasinstroom van ongeveer €7,3 mrd in één jaar, zonder
bedrijfseconomische oorzaak. Bescheiden tegenvaller, Basis en Positief dragen die sprong alle drie.

## Oorzaak

`_vul_opening_in` (`analytics/_run_input.py:501-507`) laat bij een kwartaalopening met extra aftrek het werkkapitaal
de basislijn volgen, behalve als de schulden aan leveranciers uit de jaarbalans komen. Dan telt het de activa van het
kwartaal op en trekt de contractpost van het boekjaareinde af. Die uitzondering komt uit
[werkkapitaalpost uit de jaarbalans](../../features/.archive/werkkapitaalpost-uit-jaarbalans/spec.md), resultaat 1.
De ratio blijft volledig op het boekjaareinde staan, dus stand en ratio lopen negen maanden en één definitie uiteen.

## Gewenst gedrag

1. **Opening volgt de basislijn.** Bij een kwartaalopening met extra aftrek voor contractverplichtingen is
   `opening.werkkapitaal` altijd `werkkapitaalratio * opening.omzet`, met het voorbehoud "contractverplichtingen alleen
   per boekjaar". Dat geldt ook als de schulden aan leveranciers uit de jaarbalans komen. Een eigen waarde van de
   agent wint zoals nu. *Erwin ziet bij ASML onder Openingswaarden een werkkapitaal van ongeveer −€0,50 mrd en een
   kasrendement jaar 1 zonder de eenmalige vrijval.*
2. **Rekenversie.** Verhoog `CALCULATION_VERSION` één stap.

## Acceptatie

- `sh scripts/verify-kwartaalopening-uit-kwartaalbericht-live.sh --acceptatie` opent ASML op 30 september 2026 en logt
  de eerste analyse; `opening.werkkapitaal` is daar `werkkapitaalratio * opening.omzet` uit dezelfde runinvoer
  (tolerantie 0,5%). Verwacht het script nog de contractregel met jaarposten, pas het dan aan.
- `backend/tests/test_werkkapitaal_jaarbalans.py` en `backend/tests/test_basislijn.py`, per regel één normaal en één
  faalgeval, door bestaande tests aan te passen: een kwartaalopening met schulden aan leveranciers uit de jaarbalans
  en een contractpost boven die schulden geeft `werkkapitaalratio * opening.omzet` met het voorbehoud; dezelfde
  opening zonder contractpost houdt de bestaande regel met de jaarpost in de herkomst.
- Bij vlakke omzet is de werkkapitaalmutatie in jaar 1 nul, ook met schulden aan leveranciers uit de jaarbalans.
- `sh scripts/check.sh` slaagt, net als de integratietests die `sh scripts/verify-select.sh main` noemt.

## Beschermde invarianten

- Bestaande snapshots en analyses veranderen niet; alleen een nieuwe analyse rekent met de nieuwe opening.
- Een opening zonder extra aftrek, en een opening op het boekjaareinde, houden exact hun werkkapitaal en herkomst.
- Het snapshot opent bij ASML op het kwartaal, met kas en schuld van dat kwartaal.

## Buiten deze opdracht

- Een opening zonder contractpost waarin één werkkapitaalpost uit de jaarbalans komt: daar blijft het verschil in
  balansmoment bestaan, zoals de eerdere opdracht koos.
- Een eigen werkkapitaalratio van de agent in een scenario (Negatief rekent hier met 5–8%).
- Contractverplichtingen per kwartaal uit het kwartaalbericht.
