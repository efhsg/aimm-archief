# Omgekeerde toets telt één oplossing meermaals

**Status:** open, vastgelegd 21 november 2026 (besluit Erwin bij acceptatie van Loop #178)
**Herkomst:** Loop #178 (opdracht 6, rekenkern), Review R10-F1 en R11-F1, specvoorstel #3
**Git-basis bij onderzoek:** `7337a91cfde92a64370ba79c1635c6d76e0ef755` (release van Loop #178)
**Spec:** [rekenkern](../../features/.archive/06-rekenkern/spec.md), Resultaat 3 en Meetbaar 8

## Symptoom

De omgekeerde toets (A.11) meldt rond één economische oplossing twee of drie
"bevestigde oplossingen" die een fractie van een procentpunt uit elkaar liggen. Bij het
eenjarige geval van Meetbaar 8 met P0 = 209,0909092 telt hij 10% en 10,00000006% als twee
oplossingen. De kleinste groei en de terugrekening kloppen; alleen `aantal_oplossingen`
is te hoog.

## Oorzaak

`backend/src/aimm/analytics/api.py`, functie van de omgekeerde toets (regels 418–440):

```python
oplossingen = {p.groei: p for p in rooster if p.bevestigd}
...
        if kandidaat is not None and kandidaat.bevestigd:
            oplossingen[kandidaat.groei] = kandidaat
...
        aantal_oplossingen=len(oplossingen),
```

Elk bevestigd roosterpunt en elke bevestigde halveringskandidaat telt als eigen oplossing
zodra hun groei verschilt. Resultaat 3 zegt niet wanneer twee kandidaten dezelfde
oplossing zijn. Review eiste in R10-F1 het ene en in R11-F1 het andere; Build ronde 11
verwijderde daarop het samenvoegen.

De tests leggen het huidige gedrag vast:

| Test | Geval | Verwacht nu |
|---|---|---|
| `test_omgekeerde_toets_telt_roosterpunt_en_nabije_halveringskandidaat` | Meetbaar 8 met P0 iets boven 230/1,10 (R11-F1) | 2 oplossingen |
| `test_omgekeerde_toets_vindt_raakpunt_binnen_interval` | raakpunt bij 10% met P0 198,790001 en 198,7900000001 (R9-F1, R10-F1) | 3 oplossingen |
| `test_omgekeerde_toets_zoekt_door_na_afgewezen_kandidaat` | R7-F1: roosterpunt 45% en een halveringskandidaat er net links van | 45%, 2 oplossingen |

## Bekende grens van het rooster (specvoorstel #3)

Het rooster van 0,5 procentpunt mist een raakpunt tussen twee roosterpunten en twee
oplossingen in één deelinterval met hetzelfde teken aan beide uiteinden. Erwin accepteerde
deze afzwakking bij de release van Loop #178. Deze bugfix verandert dat niet.

## Gewenst gedrag

- Bevestigde kandidaten die binnen één roosterstap (0,5 procentpunt) van elkaar liggen,
  vormen één oplossing. De toets meldt per groep de kleinste groei met terugrekening.
- `aantal_oplossingen` telt groepen, niet kandidaten.
- Resultaat 3 krijgt die regel in één zin.

## Herleidbaarheid van Meetbaar 8

Meetbaar 8 van de gearchiveerde spec verwijst naar de reviewgevallen R3-F1 tot en met
R7-F1 van Loop #178; hun invoer staat alleen in de Review-uitvoer. R7, R9 en R10 hebben in
de tests een label, R3–R6 niet. Zet bij elke test van de omgekeerde toets het reviewlabel
als commentaar, zodat de gevallen zonder Loop-historie te volgen zijn.

## Acceptatie

1. Meetbaar 8 met P0 = 209,0909092 geeft 10% en `aantal_oplossingen` 1.
2. Het raakpuntgeval met P0 = 198,790001 geeft 9,9% en `aantal_oplossingen` 1.
3. R7-F1 geeft 45% en `aantal_oplossingen` 1.
4. Twee echte oplossingen blijven twee: de R7-F1-invoer met P0 = 100 + 1/440 geeft 30% en
   40%, want V0 − 100 = 1,1(x − 1,25)(1,45 − x)/3,63 met x = 1 + groei; de toets meldt
   30% en `aantal_oplossingen` 2.
5. Alle andere tests van de omgekeerde toets slagen ongewijzigd; elke test noemt zijn
   reviewlabel.
6. `sh scripts/check.sh` slaagt.
