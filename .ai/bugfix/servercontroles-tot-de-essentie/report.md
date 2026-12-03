# Servercontroles draaien meer dan de essentie

**Status:** open
**Vastgelegd:** 3 december 2026 (lusrun 302, servercontroles item 5348; besluit Erwin: eerst tot de essentie beperken)
**Herkomst:** code op `main`, alleen gelezen; geldt voor elke lusrun.
**Git-basis bij onderzoek:** `57463ae`

## Symptoom

De servercontroles van lusrun 302 (spec 33) duurden 3:02, tegen een norm van hooguit 2 minuten. Ze startten alle vier
om 21:58:38 en liepen parallel: `verify-invoerbehoud.sh` 171 s, `verify-f2.6.sh` 163 s, de integratiesuite 159 s
(30 van de 31 bestanden, met `--build`) en `check.sh` 70 s.

## Oorzaak

- **Browserproef buiten haar doel.** `scripts/invoerbehoud.mjs` begon als ‘de enige browserproef’ voor invoerbehoud
  (proef 1: notitie bij 401; proef 2: open blok in Bevestiging bij een mislukte herlezing). Er kwamen proeven en
  controles bij voor presentatie en stromen: nieuwe analyse met 503, geblokkeerde zone, knophiërarchie, badges,
  **Rapport maken**, verwijderen op 375 px en documentaantallen (`analysis`, `deletion`, `documentDeletion`), samen
  212 `expect`-regels. `scripts/verify-select.sh` selecteert de proef ook bij elke wijziging aan
  `frontend/src/components/security-analyses.tsx`.
- **`verify-f2.6.sh` te breed geselecteerd.** Het script dekt volgens zijn kop alleen wat de integratiesuite niet dekt:
  de import via de CLI over het netwerk met een nepleverancier, nul leveranciersrequests bij lezen en geen sleutel in
  logs. De selector start het ook bij `evidence/api.py`, `contracts.py`, `normalization.py` en `adapters/postgres.py`.
- **Integratiesuite niet tot de kern beperkt.** `scripts/relevante-tests.py` volgt de importgraaf transitief; vrijwel
  elke test importeert Evidence. [testing.md](../../../.claude/rules/testing.md) houdt alleen essentiële tests (‘Een
  niet-essentiële test gaat weg’), maar de 31 integratiebestanden zijn daar niet op getoetst.

## Gewenst gedrag

1. **Browserproef.** `invoerbehoud.mjs` houdt alleen proef 1 en 2 (invoerbehoud bij 401 en bij een mislukte
   herlezing). `analysis`, `deletion` en `documentDeletion` en hun hulpfuncties verdwijnen. De selector start
   `verify-invoerbehoud` alleen bij de componenten van die twee proeven en `api-client.ts`, niet meer bij
   `security-analyses.tsx`. De kop van het script en `testing.md` blijven ‘de enige browserproef: invoerbehoud’.
2. **`verify-f2.6.sh`.** De selector start het alleen bij `evidence/adapters/eodhd.py`,
   `application/cli.py` (`aimm import eodhd`) en `scripts/eodhd-fake.mjs`.
3. **Integratiesuite.** Elk integratiebestand wordt getoetst aan de kern van `testing.md`: rekenregels en bronregels,
   dataverlies en snapshots, toegang en geheimen, back-up, release en deploy. Een bestand of test daarbuiten gaat weg;
   per regel blijft één normaal en één faalgeval. De Reparatie noemt per bestand ‘blijft’ of ‘weg’ met de reden.
4. Geen versnelling in deze opdracht (gedeelde stacks, `--build`); die volgt alleen als de servercontroles daarna nog
   boven 2 minuten liggen.

## Acceptatie

- `sh scripts/check.sh` slaagt.
- `sh scripts/verify-select.sh` op de padenset van lusrun 302 (`git diff --name-only 57463ae...` van
  `delivery/run-302-33-opening-op-de-peildatum`) noemt `check.sh` en de integratiesuite, zonder `verify-invoerbehoud`
  en zonder `verify-f2.6`.
- `sh scripts/verify-invoerbehoud.sh` slaagt met alleen proef 1 en 2.
- De servercontroles van de eerstvolgende lusrun met een Evidence-wijziging duren hooguit 2 minuten (loopfeiten).

## Buiten deze opdracht

Versnellen van de verify-scripts, de unittests in `check.sh`, en live-proeven (`verify-*-live.sh`).
