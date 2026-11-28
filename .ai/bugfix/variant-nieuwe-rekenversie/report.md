# Nieuwe analyse op hetzelfde snapshot weigert een nieuwere rekenversie

**Status:** open
**Vastgelegd:** 29 november 2026 (melding Erwin na de release van rapport-voorpagina)
**Herkomst:** Ahold-run `811126ba` (nr. 14) op aimm-dev, op `9767326`. Alleen gelezen.
**Git-basis bij onderzoek:** `9767326`
**Spec:** [Nieuwe analyse](../../features/.archive/nieuwe-analyse/spec.md)

## Symptoom

Erwin maakt in Analyse een nieuw snapshot en kiest **Nieuwe analyse** op nr. 14 met het snapshot van 28 november
(nieuwste). AIMM meldt: ‘Geen nieuwe analyse: Een variant vereist een nieuw aannamebestand, snapshot of normen’.
Er komt dus geen analyse onder rekenversie 6, en p. 1 van het rapport blijft die van rekenversie 5.

## Oorzaak

- Nr. 14 draait onder rekenversie 5 op snapshot `012faa8e` (28 november, 14:42 UTC). Het nieuwe snapshot heeft
  dezelfde inhoud. `uq_snapshots_content` geeft dan hetzelfde snapshot terug.
- `_valideer_variant` in `backend/src/aimm/analytics/runs.py` (regel 83) weigert als snapshot, aannames en normen
  gelijk zijn. De rekenversie en contractversie van de ouder tellen niet mee.
- `POST …/analyses` belooft ‘de aannames van `ouder_id` op `snapshot_id`, met de huidige rekenversie’
  (`backend/src/aimm/application/http.py`, regel 2529). `herhaal` weigert een run onder een andere versie. Zonder
  nieuwe koers- of jaardata is er dus geen route naar de huidige rekenversie.

## Gewenst gedrag

- `_valideer_variant` weigert alleen als snapshot, aannames en normen gelijk zijn, én de ouder al de huidige
  `CALCULATION_VERSION` en `CONTRACTVERSIE` heeft.
- De melding wordt ‘Een variant vereist een nieuw aannamebestand, snapshot, normen of rekenversie’.
- Verder blijft de variantroute gelijk: dezelfde redenplicht, en 200 met dezelfde run bij een herhaald verzoek.
- Geen migratie: de unieke sleutel van `analytics.runs` bevat de rekenversie al.

## Acceptatie

- **Eenheidstest in `backend/tests/test_nieuwe_analyse.py`:** dezelfde ouder op hetzelfde snapshot.
  - Een ouder onder een oudere rekenversie geeft een run onder de huidige rekenversie.
  - Een ouder onder de huidige rekenversie geeft de nieuwe melding.
- `sh scripts/check.sh` slaagt.

`sh scripts/verify-ahold-keten-live.sh --acceptatie` breidt stap `nieuweanalyse` uit. De stap zet in de
stappentabel `variant-nieuwe-rekenversie` bij zijn mappen. Na de bestaande controle doet het script twee
verzoeken naar `POST …/analyses`:
- **Ouder `na_ouder` (rekenversie 4) op zijn eigen snapshot:** 201, met rekenversie 6, dat snapshot en die ouder.
- **Diezelfde nieuwe run op zijn eigen snapshot:** 422, met de nieuwe melding.

Erwin opent de gemelde run-URL, ziet rekenversie 6 en klikt op **Rapport**.
