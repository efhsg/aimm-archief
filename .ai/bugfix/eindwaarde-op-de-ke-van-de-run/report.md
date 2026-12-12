# Eindwaarde op de kₑ van de run

**Status:** open
**Methode met bron:** In een waardering met scenario's en kansen staat het risico in de kasstromen en de gewichten; de
disconteringsvoet is voor elk scenario dezelfde en vergoedt alleen marktrisico (CAPM). Een hogere voet per scenario
telt het risico dubbel (Koller e.a., *Valuation*, H. 35, scenario-DCF tegenover een opslag in de disconteringsvoet;
Damodaran, *Strategic Risk Taking*, H. 6, scenarioanalyse). Het eigen contract zegt hetzelfde: uitkeringen en
eindwaarde staan "op hetzelfde economische k_e-pad" ([MVP A.8](../../../project/aimm_mvp.md)).
**Doel:** De economische waarde (eindwaarde, P[H], V0) rekent in elk scenario met één kₑ: die van de run
(rf + bèta × ERP). V0 en omslag-kₑ staan dan op dezelfde grondslag naast elkaar. Dat geldt voor elk aandeel.
**Vereiste kwaliteit:** de [principes](../../../CLAUDE.md#principes), [codestandaard](../../../.claude/rules/coding-standards.md)
en [testing.md](../../../.claude/rules/testing.md); het bestaande mechanisme hergebruiken (`_omslag_k_e` in
`analytics/api.py` vervangt de terminale kₑ al met `replace(aanname.terminaal, eigenvermogenskosten=k_e)`); een
invoer minder, geen nieuw veld, geen nieuwe bron, geen wijziging in de opbouw van schermen of rapport.
**Vastgelegd:** 12 december 2026, uit bevinding M2 van de controle van ASML (analyse nr. 2, `7e4d29b6`, snapshot
`4d444be8`; [verslag](../../../artifacts/controle/ASML-2026-12-12/verslag-ronde2.md), lokaal).

## Symptoom

ASML, analyse nr. 2: de kₑ van de run is 9,49% (3,26% + 1,354 × 4,6%). De eindwaarde rekent per scenario met
`terminaal.eigenvermogenskosten`, door de agent gekozen als "prudente analistenkeuze" zonder bron:

| Scenario | Gewicht | kₑ in de eindwaarde | P[H] | V0 |
|---|---|---|---|---|
| Negatief | 15% | 13,0% | €177,20 | €169,68 |
| Bescheiden tegenvaller | 25% | 11,5% | €389,14 | €370,70 |
| Basis | 45% | 10,5% | €632,82 | €560,57 |
| Positief | 15% | 10,0% | €1.153,69 | €946,18 |

Het rapport toont "V0 €512,31 bij kₑ 9,5%" en zet daar de omslag-kₑ van 5,5% naast, die wel met één kₑ rekent. De
aanbeveling gebruikt dat verschil om van modelzone KOPEN af te wijken. Het risico telt drie keer: in de kasstromen,
in het gewicht en in de voet. In de controle kwam V0 met één kₑ bij benadering op €572 (+12%). Het Aannames-scherm
meldt het al ("kₑ in de eindwaarde boven CAPM in elk scenario"), maar de berekening verandert daardoor niet.

## Oorzaak

`fcfe_perpetuiteit` (`analytics/valuation.py`) deelt de terminale FCFE door `terminaal.eigenvermogenskosten − g` en
disconteert daarna met de kₑ van de run. De eerste komt uit het aannamebestand per scenario, de tweede uit
`_kapitaalkosten`. `_omslag_k_e` vervangt de terminale kₑ wel; de gewone waardering (`_waardeer_scenario`) niet.

## Gewenst gedrag

1. **Eén kₑ in de economische waarde.** De eindwaarde van elk scenario rekent met de kₑ van de run. Eindwaarde, P[H],
   V0, de impliciete multiple op H en alles wat daarvan afleidt, volgen daaruit. Is de kₑ van de run niet groter dan
   de terminale groei, dan is de eindwaarde onbeschikbaar met de bestaande reden.
2. **Geen kₑ meer als aanname.** De agent krijgt `terminaal.eigenvermogenskosten` niet meer gevraagd. Een waarde in een
   bestaand aannamebestand of van een ouder telt niet mee en geeft geen fout: een variant van een bestaande run slaagt.
3. **kₑ in de eindwaarde.** De strook toont per scenario de gebruikte kₑ, met de omslag-kₑ zoals nu.

*Erwin ziet bij een nieuwe analyse van ASML een hogere V0 dan €512,31 bij dezelfde overige invoer, in Aannames alle
scenariostippen op de CAPM-lijn en geen waarschuwing over de kₑ.*

## Acceptatie

- `backend/tests/test_analytics.py`, door bestaande tests aan te passen of aan te vullen, per regel één normaal en één
  faalgeval: twee invoeren die alleen in `terminaal.eigenvermogenskosten` verschillen, geven dezelfde eindwaarde, P[H]
  en V0, en de eindwaarde is terminale FCFE / (kₑ van de run − g); een kₑ van de run op of onder g geeft
  "onbeschikbaar" met de bestaande reden.
- `backend/tests/test_aannames_beeld.py`: bij een nieuwe run staan alle stippen op de CAPM-lijn, zonder kₑ-waarschuwing.
- Nieuwe runs krijgen rekenversie 24. [MVP bijlage A](../../../project/aimm_mvp.md) (A.7 en A.8) en het rekengeval
  met de eindwaarde noemen één kₑ.
- `sh scripts/check.sh` slaagt, net als de integratietests die `sh scripts/verify-select.sh main` noemt.

## Beschermde invarianten

- Bestaande runs, hun opgeslagen uitkomst, hun rapport en hun kₑ-strook blijven gelijk.
- Bij verkoop op H tegen een multiple veranderen koopgrens, gewogen IRR, houdprijs, modelzone en stressverlies van een
  nieuwe run niet: zij rekenen met die verkoop en met q, niet met de eindwaarde.
- De omslag-kₑ rekent zoals nu.
- Terminale groei, rendement op nieuw eigen vermogen en cashbeloningsratio blijven aannames per scenario.

## Buiten deze opdracht

- De hoogte van rf, ERP en bèta, en de keuze van de studie (todo, controle Ahold M2).
- De strook "kₑ in de eindwaarde" weghalen of anders vormgeven.
- Hoe de aanbeveling V0 en omslag-kₑ weegt tegenover de modelzone.

## Reparatie

**Oorzaak.** `fcfe_perpetuiteit` (`analytics/valuation.py`) deelde de terminale FCFE door
`terminaal.eigenvermogenskosten − g`, een aanname per scenario, en disconteerde daarna met de kₑ van de run.

**Wijziging.**
- `valuation.py`: eindwaarde, voorwaarde "k_e terminaal moet groter zijn dan g." (bestaande reden) en de
  A.13-aansluiting "eindwaarde op N" rekenen met de meegegeven kₑ van de run.
- `contracts.py`: `Terminaal.eigenvermogenskosten` vervalt; daardoor vraagt de aannamevorm (afgeleid van `Invoer`) er
  niet meer om. `eerste_analyse_prompt.py` noemt het veld niet meer.
- `_run_input.rekeninvoer`: een `terminaal.eigenvermogenskosten` in een bestaand aannamebestand of van een ouder valt
  weg vóór het inlezen; een variant van een bestaande run slaagt zonder fout.
- `api.py`: `_omslag_k_e` geeft de kₑ alleen nog als argument mee (zelfde rekenwerk); `CALCULATION_VERSION = 24`.
- `aannames_beeld._kestrook`: vanaf rekenversie 24 staat elke scenariostip op de kₑ van de run (reden
  "kₑ van de run (CAPM)"), dus zonder kₑ-waarschuwing; oudere runs tonen hun opgeslagen terminale kₑ zoals nu.
- `project/aimm_mvp.md` A.7, A.8 en voorbeeld 2: één kₑ, die van de run, met bron.
- `scripts/verify-ahold-keten-live.sh`: de rente-variant zet geen terminale kₑ meer (telde niet meer mee).

**Bewijs.**
- `test_a12_voorbeeld_2_eindwaarde`: twee aannamebestanden die alleen in `terminaal.eigenvermogenskosten` (9% en 13%)
  verschillen, geven dezelfde waardering (eindwaarde, P[N], P[H], V0), met eindwaarde 85 / (9% − 2%) = 1.214,29 bij
  kₑ van de run 3% + 1,2 × 5%.
- `test_ongeldige_eindfase_blokkeert_waarde_en_koopgrens`: nieuw geval g = 10% = kₑ van de run geeft "onbeschikbaar"
  met de reden "k_e terminaal moet groter zijn dan g.".
- `test_ke_stippen_op_de_capm_lijn_vanaf_rekenversie_24`: rekenversie 24 met terminale kₑ 12% in het bestand: alle
  stippen op CAPM, geen waarschuwing; rekenversie 23: eigen kₑ en de waarschuwing.
- `test_omslag_k_e_zoekt_boven_g_en_rekent_terug` aangepast: terugrekenen loopt alleen via rf.

### Herstel R1-F1 en R1-F3

**R1-F1, regel: een variant die de vervallen terminale kₑ weglaat, slaagt (gewenst gedrag 2).** Oorzaak:
`_valideer_variant` (`analytics/runs.py`) vergeleek de ontvouwde aannames van ouder en variant vóór het weghalen
van het vervallen veld; het weglaten telde daardoor per scenario als wijziging zonder reden. Wijziging: de helper
`zonder_terminale_k_e` (`_run_input.py`) haalt het veld weg; `rekeninvoer` en `_valideer_variant` gebruiken hem
allebei, naast het bestaande weghalen van de jaarkasbasis. Een echte aannamewijziging vraagt nog steeds een reden.
Bewijs: `test_vervallen_velden_weglaten_vergt_geen_variantreden` (`test_nieuwe_analyse.py`, voorheen
`test_v10_jaarkasbasis_weglaten_vergt_geen_variantreden`): de ouder draagt de terminale kₑ uit het
aannamebestand, de variant laat die weg en slaagt; het bestaande faalgeval (capexratio zonder reden) weigert nog.
Zonder de wijziging in `runs.py` faalt de test met "Gewijzigde variantvelden vereisen een reden:
scenarios[…].terminaal.eigenvermogenskosten" voor alle vier scenario's.

**R1-F3, regel: de kₑ-strook van bestaande runs blijft gelijk (beschermde invariant).** Het gemengde geval
(12%, 10%, 12%, 12%) is terug. `test_ke_strook_per_rekenversie` (`test_aannames_beeld.py`) vervangt
`test_ke_stippen_op_de_capm_lijn_vanaf_rekenversie_24` en dekt beide versies met beide invoeren: rekenversie 24
geeft vier stippen op CAPM zonder waarschuwing, ook bij gemengde oude waarden; rekenversie 23 toont de eigen
waarden, met waarschuwing bij viermaal 12% en zonder bij het gemengde geval.

R1-F2 (niet blokkerend) is in deze stap niet aangepakt.
