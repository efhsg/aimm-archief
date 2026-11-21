# Omgekeerde toets telt één oplossing meermaals

**Status:** gerepareerd op branch `bugfix/omgekeerde-toets-telling`, 21 november 2026; review open
**Vastgelegd:** 21 november 2026 (besluit Erwin bij acceptatie van Loop #178)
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
Sinds deze bugfix tellen ook echte oplossingen die niet meer dan 0,5 procentpunt uit
elkaar liggen als één oplossing, zoals 9,9% en 10,1% bij R9-F1; de toets meldt de kleinste.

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

## Diagnose en reparatie (21 november 2026)

De oorzaak in dit rapport klopt. `_omgekeerde_toets` in `backend/src/aimm/analytics/api.py`
telde `len(oplossingen)`: elke bevestigde groei apart. Een roosterpunt en een
halveringskandidaat die hetzelfde nulpunt weergeven, telden dus dubbel.

Reparatie: de toets sorteert de bevestigde groeien en begint een nieuwe groep bij elk gat
groter dan `_ROOSTERSTAP` (0,5 procentpunt). `aantal_oplossingen` telt de groepen. De
gemelde groei en terugrekening blijven die van de kleinste bevestigde groei; dat is de
kleinste groei van de eerste groep. `itertools.pairwise` mag niet in de rekenkern
(import-linter), dus de code vergelijkt opeenvolgende waarden met een indexlus.

Gewijzigd:

- `backend/src/aimm/analytics/api.py`: telling per groep.
- `backend/tests/test_analytics.py`: verwachte telling 1 bij Meetbaar 8, R11-F1, R9-F1,
  R10-F1 en R7-F1; nieuw geval R7-F1 met P0 = 100 + 1/440 (30%, 2 oplossingen); een
  reviewlabel als commentaar bij elke test van de omgekeerde toets. De R11-F1-test heet nu
  `test_omgekeerde_toets_voegt_roosterpunt_en_nabije_halveringskandidaat_samen`.
- `.ai/features/.archive/06-rekenkern/spec.md`: Resultaat 3 kreeg de groepsregel in één zin.

Afwijking van acceptatie 5: `test_omgekeerde_toets_varieert_omzet_en_herinvestering`
(Meetbaar 8 met P0 = 230/1,10 op 28 cijfers) stond niet in de tabel hierboven, maar eiste
ook 2 om dezelfde reden. Die verwachting is nu 1, volgens acceptatie 1. De overige asserts
van die test zijn ongewijzigd.

Reviewlabels: R1-F1 en R2-F1 (met R8-F2) bij `vindt_bovengrens_bij_afrondingsruis`, R3-F1
tot en met R6-F1 bij de vier tests die hun geval in het verslag van Loop #178 dragen,
R7-F1 bij `zoekt_door_na_afgewezen_kandidaat`, R9-F1 en R10-F1 bij het raakpunt, R11-F1 bij
het samenvoegen en Meetbaar 8 (R8-F3) bij `varieert_omzet_en_herinvestering`.
`begint_pas_bij_geldige_eindfase` heeft geen eigen reviewgeval; het commentaar zegt dat.

## Validatie

| Commando | Resultaat | Log |
|---|---|---|
| `uv run --locked pytest -q tests/test_analytics.py -k omgekeerde` (backend/) met de oude `api.py` | Exit 1: 5 gefaald, 7 geslaagd; de vijf eisen de nieuwe telling | `artifacts/bugfix-omgekeerde-toets-voor.log` (niet in Git) |
| Zelfde commando met de reparatie | Exit 0: 12 geslaagd | `artifacts/bugfix-omgekeerde-toets-pytest.log` (niet in Git) |
| `sh scripts/check.sh` | Exit 0, "LAAG 1 GESLAAGD" | `artifacts/bugfix-omgekeerde-toets-check.log` (niet in Git) |
| `docker compose run --build --rm test` op commit af40c01, Compose-project `pm36-wt230-e9f26c` | Exit 0: 170 geslaagd, 510 gedeselecteerd | `artifacts/bugfix-omgekeerde-toets-integratie.log` (niet in Git) |

| Acceptatie | Verwacht | Berekend | Status |
|---|---|---|---|
| 1. Meetbaar 8, P0 209,0909092 | 10% en 1 | 0,100 en 1 | afgerond |
| 2. Raakpunt, P0 198,790001 | 9,9% en 1 | 0,09899999999999999999999999998707529 en 1 | afgerond |
| 3. R7-F1 | 45% en 1 | 0,4499999999999999999999999999994951 en 1 | afgerond |
| 4. R7-F1, P0 100 + 1/440 | 30% en 2 | 0,2999999999999999999999991000008364 en 2 | afgerond |
| 5. Overige tests ongewijzigd, labels | geslaagd | 12 geslaagd; zie afwijking hierboven | afgerond met afwijking |
| 6. `check.sh` | exit 0 | exit 0 | afgerond |

Open: review door een andere sessie (`/review-changes`).

## Review

Reviewer: anthropic/claude-opus-5-5, letterlijk:

> PASS (t/m 23c0ded; scope 7205d27..23c0ded).
>
> Bevindingen
>
> backend/src/aimm/analytics/api.py:437 — laag — De groepsregel voegt ook twee echte, exacte nulpunten samen als ze minder dan één roosterstap uit elkaar liggen en de halvering ze elk in een eigen deelinterval al heeft gevonden.
>
> R9-F1 is zo'n geval. Daar heeft (x − 1,1)² = 0,000001 twee exacte nulpunten, 9,9% en 10,1%, en die tellen nu als één oplossing.
>
> Dat volgt het gewenste gedrag van het verslag en de nieuwe zin in Resultaat 3.
>
> Het staat echter niet bij de bekende grens van het rooster. Daar staan alleen een gemist raakpunt en twee oplossingen in één deelinterval met hetzelfde teken aan beide uiteinden.
>
> Herstel: voeg aan "Bekende grens" in het verslag één zin toe. Die zin zegt dat oplossingen die dichter dan 0,5 procentpunt bij elkaar liggen, als één oplossing tellen. [ZEKER]
>
> Open vóór merge
>
> Het verslag noemt een integratierun op af40c01. check.sh en pytest noemen geen commit; 23c0ded wijzigt alleen het verslag. De logs in artifacts/ staan niet in Git. Ik heb ze niet gelezen.
>
> Gecontroleerd (op 23c0ded)
>
> Telling: de gevonden groeien worden gesorteerd en een nieuwe groep begint bij een gat groter dan _ROOSTERSTAP.
>
> Twee aangrenzende roosterpunten die allebei bevestigd zijn, liggen precies 0,005 uit elkaar en vormen één groep. Dat klopt met "binnen één roosterstap".
>
> Een reeks bevestigde punten, zoals bij een plateau, wordt aaneengeschakeld tot één groep.
>
> Een roosterpunt dat gelijk is aan een halveringskandidaat, ontdubbelt via de dict-sleutel.
>
> Gemelde oplossing: dat is ongewijzigd oplossingen[min], dus de kleinste groei en de terugrekening blijven gelijk. Bij nul bevestigde kandidaten blijft de uitkomst 0 met "geen oplossing in het interval".
>
> Acceptatie:
>
> Acceptatie 1 t/m 4 volgen statisch uit de code: Meetbaar 8 en R11-F1, het raakpunt bij R9/R10, R7-F1 met 45% en zijn kandidaat ernaast, en 30%/40% met een gat van 0,10 > 0,005, dus 2.
>
> De afwijking op acceptatie 5 is terecht. varieert_omzet_en_herinvestering is hetzelfde geval als acceptatie 1, en de andere asserts van die test zijn ongewijzigd.
>
> Spec en tests:
>
> Resultaat 3 kreeg de regel in één zin.
>
> Het geval met twee oplossingen is toegevoegd aan een bestaande test, zonder nieuwe testmethode.
>
> Bij elke test van de omgekeerde toets staat het reviewlabel: R1 t/m R11 plus de testcomment zonder reviewgeval.
>
> Modulegrens: de indexlus vermijdt itertools, zoals de import-linter eist. De berekening van het gat loopt binnen de precisie van 34 cijfers van bereken.

## Triage

**Review:** anthropic/claude-opus-5-5, PASS t/m `23c0ded`; actuele HEAD `23c0ded`
**Geldig:** 1 (laag 1) | **Afgewezen:** 0

### Geldig

- `backend/src/aimm/analytics/api.py:437` — laag — De groepsregel voegt echte nulpunten
  binnen één roosterstap samen; "Bekende grens" noemde dat niet. Bewijs: de R9-F1-test
  (`backend/tests/test_analytics.py:781`) heeft exacte nulpunten op 9,9% en 10,1% en eist nu
  1 oplossing. Herstel: één zin onder "Bekende grens" in dit verslag. Geen codewijziging.

"Open vóór merge" is geen bevinding. `check.sh` en de 12 tests draaiden op de werkboom
vóór commit af40c01, met dezelfde code als die commit; 23c0ded wijzigt alleen dit verslag.
Het herstel hieronder draait de controles van `verify-select.sh 23c0ded` op de triagecommit.

| Commando | Resultaat | Log |
|---|---|---|
| `sh scripts/verify-select.sh 23c0ded` op de triagecommit | Exit 0, lege set: het herstel wijzigt alleen `*.md` | Terminaluitvoer, geen log |

Zelfcontrole: de nieuwe zin onder "Bekende grens" klopt met `api.py:437-442` (gat
`> _ROOSTERSTAP` begint een nieuwe groep) en met de R9-F1-verwachting van 1. Volgende stap:
`/finalize-changes`.
