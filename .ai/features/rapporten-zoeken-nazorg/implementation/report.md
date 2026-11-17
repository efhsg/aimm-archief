# Verslag herstelronde R4 — rapporten zoeken nazorg

Basis: `24f6d08`. Gewijzigd: `frontend/src/components/security-documents.tsx` (`ReportSearchPanel`).

## Oorzaak

Starten, statuslezingen en automatisch verversen hadden geen gedeelde volgorde.

- **R4-F1:** een lezing die vóór of tijdens een start vertrok, mocht na de start nog `search`
  zetten. Een vertraagd antwoord "run A gereed" overschreef zo de net gestarte run B; de knop
  toonde "Rapporten zoeken" en startte zonder bevestiging.
- **R4-F2:** de pollingtimer hing af van `search` en `readError`. Een tweede leesfout met
  dezelfde melding veranderde geen van beide, dus werd er geen nieuwe timer gepland.

## Herstel

- Een ref `epoch` wordt verhoogd bij het begin én het einde van elke start. Elke lezing
  onthoudt het nummer bij vertrek en negeert haar antwoord (succes of fout) als het nummer
  intussen veranderde. Alleen een lezing die na afloop van de start vertrok, telt dus mee.
- Een teller `reads` loopt op bij elke afgeronde lezing, ook een mislukte. De pollingtimer
  hangt af van `search` en `reads` in plaats van `readError`; elke lezing plant zo de volgende.
- Ongewijzigd: de knop blijft uit tot de laatste zoekrun gelezen is (`readFor`), en een
  mislukte start zet `readFor` op `null` en dwingt een nieuwe lezing af (nu met het nieuwe
  epoch-nummer, dus nooit genegeerd).

## Antwoordvolgorden (doorgelopen tegen de code)

1. Poll A vertrekt (epoch 0) → klik start (epoch 1) → poll antwoordt "A gereed": genegeerd →
   start antwoordt B (epoch 2): `search` = B `bezig`, timer gepland → volgende klik vraagt
   bevestiging "Opnieuw zoeken".
2. Start loopt (epoch 1) → poll vertrekt (epoch 1) → start antwoordt B (epoch 2) → poll
   antwoordt met oude toestand: genegeerd; `search` blijft B.
3. Start mislukt of antwoord gaat verloren (epoch 2, `readFor` null, tick+1) → nieuwe lezing
   (epoch 2) wordt verwerkt → knop pas daarna actief, met de werkelijke run.
4. Run `bezig`, lezing faalt met melding X → `reads`+1, timer → faalt weer met X → `reads`+1,
   timer → lezing slaagt: `search` actueel, `readError` leeg.
5. Lezing 401: vergrendelen zoals voorheen; geen timer.

## Controles

- `pnpm exec eslint --fix src/components/security-documents.tsx`: exit 0 (formatter).
- `sh scripts/verify-select.sh 24f6d08`: selecteert alleen `sh scripts/check.sh`; die draait
  de server. Geen verify-scripts door de bouwer gedraaid.
- Geen nieuwe test: dit is presentatie-/pollinggedrag buiten de kernlijst van `testing.md`.

Zelfcontrole: geen nieuwe punten (Correct: volgorden 1–5; Compleet: `readError` alleen nog als
weergave en bij handmatig opnieuw proberen).

## Open

- Eigenaarstest met echte bronnen: acceptatiefase.
