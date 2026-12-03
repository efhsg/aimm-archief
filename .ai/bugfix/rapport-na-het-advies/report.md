# Rapport zonder advies terwijl het advies nog wordt opgesteld

**Status:** open
**Vastgelegd:** 3 december 2026 (rapport-1 van Ahold, run `4ce334c5`; besluit Erwin, optie A)
**Herkomst:** code op `main`, alleen gelezen; geldt voor elk aandeel.
**Git-basis bij onderzoek:** `bd20ec8`

## Symptoom

Erwin maakte op 3 december 2026 een rapport van run `4ce334c5` terwijl de eerste adviesopdracht nog liep (status
`bezig`, gereed drie minuten later). Kwaliteit, kans, risico en de onderbouwing op p. 1, 4 en 5 toonden ‘de aanbeveling
is niet opgesteld’. Dezelfde tekst staat er ook als het advies nooit startte of mislukte.

## Oorzaak

- **Rapport maken** staat alleen uit tijdens het eigen downloadverzoek (`report.busy`,
  `frontend/src/components/security-analyses.tsx`, kop van de Analyse-kaart), niet zolang
  `run.aanbevelingsopdracht.status` `bezig` is.
- Het rapport leest alleen de aanbevelingen van de run (`application/rapport.py`, `_lees`), niet de laatste
  aanbevelingsopdracht. `_oordeelreden` (`application/rapport_schema.py`) kent daardoor alleen ‘niet opgesteld’ en
  ‘geen onderbouwing’.

## Gewenst gedrag

1. Zolang de laatste aanbevelingsopdracht van de analyse `bezig` is en er nog geen aanbeveling is, staat **Rapport
   maken** uit, met ernaast ‘Wacht op het advies (gestart {tijd})’. Bestaat er al een aanbeveling (**Opnieuw
   opstellen**), dan blijft de knop aan en gebruikt het rapport die, zoals nu.
2. `_lees` neemt de laatste aanbevelingsopdracht mee. Zonder aanbeveling noemt het rapport de echte stand: ‘het advies
   wordt opgesteld (gestart {tijd})’, ‘het advies is mislukt: {reden}’ of ‘de aanbeveling is niet opgesteld’. Met een
   aanbeveling zonder onderbouwing blijft ‘de aanbeveling bevat hiervoor geen onderbouwing’.
3. De API weigert een rapport niet om de adviesstand; een rapport dat toch tijdens `bezig` wordt gemaakt, noemt die stand.

Ontwerp: [design.md](design.md).

## Acceptatie

`sh scripts/verify-ahold-keten-live.sh --acceptatie` draait `eersteanalyse` met zijn afhankelijkheden; de map van
deze bugfix staat daarvoor bij die stap in de stappentabel.

- Eén eenheidstest: `_oordeelreden` geeft bij een opdracht `bezig` zonder aanbeveling ‘het advies wordt opgesteld’ en
  bij `mislukt` de reden.
- `sh scripts/check.sh` en `sh scripts/verify-invoerbehoud.sh` slagen; `scripts/invoerbehoud.mjs` toetst dat **Rapport
  maken** uit staat bij een opdracht `bezig` zonder aanbeveling.
- Erwin klikt **Eerste analyse opstellen**, ziet **Rapport maken** uit met de wachttekst, en na het advies een rapport
  met kwaliteit, kans en risico.

## Buiten deze opdracht

Automatisch een rapport maken na het advies, en de inhoud van advies en rapport.

## Reparatie

**Oorzaak.** De knop keek alleen naar het eigen downloadverzoek (`report.busy`), en `_lees` las de
aanbevelingsopdracht niet, zodat `_oordeelreden` geen ‘bezig’ of ‘mislukt’ kon onderscheiden van ‘niet opgesteld’.

**Wijziging.**
- `application/rapport.py`, `_lees`: leest in dezelfde leestransactie `dossier.opdrachten.laatste(run.id)` en geeft die
  als `opdracht` mee in `Rapportinvoer` (`rapport_schema.py`, nieuw optioneel veld).
- `rapport_schema.py`, `_oordeelreden`: met een aanbeveling blijft ‘de aanbeveling bevat hiervoor geen onderbouwing’;
  zonder aanbeveling ‘het advies wordt opgesteld (gestart {d mmm jjjj}, {uu:mm})’ (Europe/Amsterdam), ‘het advies is
  mislukt: {reden}’ of ‘de aanbeveling is niet opgesteld’. Alle plaatsen op p. 1, 4 en 5 gebruiken deze functie al.
  De API weigert niets nieuws.
- `security-analyses.tsx` (kop van de Analyse-kaart): **Rapport maken** staat uit zolang
  `aanbevelingsopdracht.status` `bezig` is en `aanbevelingen` leeg is, met `aria-describedby` naar de `StatusLine`
  ‘Wacht op het advies (gestart {formatDateTime})’ direct onder de knoppen. `StatusLine` kreeg een optioneel `id`;
  `globals.css` zet die regel op een eigen rij. De bestaande verversing van 2 s zet de knop weer aan.
- `verify-ahold-keten-live.sh`: `rapport-na-het-advies` staat bij de stap `eersteanalyse`.

**Bewijs.**
- `backend/tests/test_rapport.py::test_oordeelreden_noemt_de_stand_van_de_adviesopdracht` (bezig en mislukt); zonder
  de fix kent `Rapportinvoer` geen `opdracht` en geeft `_oordeelreden` ‘de aanbeveling is niet opgesteld’. Niet gedraaid.
- `scripts/invoerbehoud.mjs` (analyse nr. 11): met advies blijft **Rapport maken** aan; zonder advies en opdracht
  `bezig` staat de knop uit met de wachttekst, en gaat weer aan zodra het advies er is.
- Gedraaid door deze stap: `ruff format`/`ruff check` op de gewijzigde Python-bestanden, `mypy`, `lint-imports`,
  `tsc --noEmit`, `eslint` op de twee componenten: alle groen. Geen tests gedraaid.
