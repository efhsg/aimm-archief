# Variant met alleen een nieuwe methodereden toont geen wijziging

**Status:** gerepareerd; review PASS zonder bevindingen
**Vastgelegd:** 22 november 2026 (besluit Erwin na acceptatie van Loop #179)
**Herkomst:** Loop #179 (opdracht 7, runopslag), Review R3-F1 (ernst middel, open bij release)
**Git-basis bij onderzoek:** `3db8f23a155b22220db390b7b187d03e5ea0a314` (na merge `1513ee5` van Loop #179)
**Spec:** [runopslag](../../../features/.archive/07-runopslag/spec.md), Resultaat 4 (Herhalen en varianten)

## Symptoom

Een variant waarin alleen de overkoepelende reden op `methode` verandert, zonder gewijzigde
waarde, wordt bewaard. `toon` laat bij die variant onder "Gewijzigde opgeloste invoer" geen
enkele regel zien. Het effect op V0, P[H], gewogen IRR en gewogen koopgrens is nul. Op het
scherm is de variant zo niet van haar ouder te onderscheiden, terwijl de opgeloste invoer
wel verschilt.

## Oorzaak

`backend/src/aimm/analytics/runs.py`:

```python
def _veldherkomst[T](herkomst: dict[str, T]) -> dict[str, T]:
    # Methode groepeert zelfstandige velden met elk hun eigen reden.
    return {pad: info for pad, info in herkomst.items() if pad != "methode"}
```

Zowel `_valideer_variant` als `invoerverschillen` filteren de sleutel `methode` uit de
herkomst. Dat is terecht voor de validatie: de reden op `methode` vervangt geen veldreden
(R2-F1 van Loop #179). Maar daardoor ziet `invoerverschillen` een gewijzigde reden op
`methode` ook niet. Als er verder niets wijzigt, levert ze een lege lijst op. Die lijst
gebruikt `_variant_regels` in `backend/src/aimm/application/cli.py`.

`_valideer_variant` weigert zo'n variant niet. Het aannamebestand verschilt van dat van de
ouder, en elk gewijzigd veld (geen) heeft een reden.

## Gewenst gedrag

- `invoerverschillen` noemt een gewijzigde, toegevoegde of verwijderde reden op `methode`
  als eigen verschil met pad `methode` en de oude en nieuwe reden.
- De validatie blijft ongewijzigd. De reden op `methode` vervangt nog steeds geen
  verplichte veldreden.
- Verschillen in de velden onder `methode` blijven zoals nu: elk met eigen pad, waarde en
  reden.

## Acceptatie

1. Ouder en variant met dezelfde waarden en alleen een andere reden op `methode`: de variant
   wordt bewaard en `toon` noemt `methode` met de oude en de nieuwe reden.
2. Een methodewissel (`uitkeringsbasis` van `beleid` naar `capaciteit`) met veldreden en
   dezelfde reden op `methode` bij ouder en variant: `toon` noemt alleen
   `methode.uitkeringsbasis`, zoals nu.
3. Een wissel van `uitkeringsbasis` zonder veldreden wordt nog steeds geweigerd met het pad
   `methode.uitkeringsbasis`, ook als de reden op `methode` verandert.
4. Leg geval 1 en geval 3 met een gewijzigde reden op `methode` vast in de bestaande
   tests `test_varianten_en_identiteit` en `test_omhulde_methodewissel` in
   `backend/tests/test_runopslag_integration.py`, zonder nieuwe testfuncties. Geval 2 en
   geval 3 met dezelfde reden op `methode` dekken die tests al.
5. `sh scripts/check.sh` slaagt.

## Reparatie (22 november 2026)

**Diagnose bevestigd.** `invoerverschillen` in `backend/src/aimm/analytics/runs.py` filterde
`methode` via `_veldherkomst` uit de herkomst. Een verschil in alleen die reden bleef zo
onzichtbaar. De herkomst op `methode` heeft de vorm `{"reden": ...}` (`_run_input.py`, regel
260).

**Wijzigingen.**

- `backend/src/aimm/analytics/runs.py`: `invoerverschillen` vergelijkt de herkomst op
  `methode` van ouder en variant apart. Bij een verschil levert ze `Verschil("methode", oud,
  nieuw)`, met `null` voor een ontbrekende reden. De lijst blijft op pad gesorteerd.
  `_veldherkomst` en `_valideer_variant` zijn ongewijzigd.
- `backend/tests/test_runopslag_integration.py`: `test_varianten_en_identiteit` bewaart een
  variant met reden "Beleid als basis" en daarop een variant met alleen "Beleid
  herbevestigd". `toon` moet `methode` met beide redenen noemen (geval 1). De stappen staan
  in de helper `_methoderedenwissel`, omdat ruff de test anders boven 50 statements vindt.
  `test_omhulde_methodewissel` zonder veldreden wijzigt nu ook de reden op `methode` en
  verwacht nog steeds de weigering op `methode.uitkeringsbasis` (geval 3). Geval 2 blijft
  gedekt door de bestaande verwachtingen.

**Validatie.**

- `sh scripts/check.sh`: exit 0, `LAAG 1 GESLAAGD`; log `artifacts/check-methodereden.log`.
- `docker compose run --build --rm test pytest tests/test_runopslag_integration.py -k
  "varianten_en_identiteit or omhulde_methodewissel"` op `2a4e6d0`: exit 0, 3 passed;
  log `artifacts/test-methodereden.log`. Dit dekt acceptatie 1, 2 en 3.

**Acceptatie.** 1–5 afgerond. Review door een andere sessie (`/review-changes`) staat open.
