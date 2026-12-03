# Herstelverslag R3 — Voortgang van de eerste analyse

## Wat nog niet vaststaat

- **De volledige `--acceptatie`-route draait pas op de vastgelegde versie.** Ik heb haar in deze worktree
  gestart (`PROMPTMANAGER_TASK_PATH=.ai/features/.archive/35-voortgang-eerste-analyse sh scripts/verify-ahold-keten-live.sh
  --acceptatie`). Stap 0 weigert een werkboom met wijzigingen: ‘commit eerst de werkboom; verify test de gecommitte
  HEAD’ (exit 1, `artifacts/acceptatie-r3.out`). Committen laat deze stap aan de server over. De acceptatiehook
  draait de route op de vastgelegde herstelversie. Daarna toont `artifacts/acceptatie/verify-ahold-keten-live.log`
  de regels `ADVIESMETINGEN BIJ DEMO-RUN`, `AHOLD ZONDER ANALYSE` en `GEMETEN DUREN KLAARGEZET` met de medianen
  600, 30, 300 en 240 s. Het script faalt als een van die regels ontbreekt.

## Herstel per bevinding

| Bevinding | Herstel | Bewijs |
|---|---|---|
| R3-F1 | `scripts/verify-ahold-keten-live.sh`: nieuwe functie `python_stdin`, zoals `analyse_stdin`. Die opent het aannamesbestand binnen de opdracht die `must` uitvoert. De klaarzetstap roept `must python_stdin "$aannames" '…' "$security_id" "$snapshot_id"` aan en heeft geen omleiding meer buiten `must`. | `artifacts/r3/proef.sh` gebruikt de echte `run()` uit `verify-lib.sh` en `python_stdin()` uit het script, met een stub voor `dc`. Het bestand is 97.999 bytes. Oude aanroep: `BYTES 0` (de bevinding). Nieuw: `BYTES 97999` (`artifacts/r3/proef.txt`). Het Python-fragment zelf liep in R2 tegen PostgreSQL met de medianen 600, 30, 300 en 240 s (`artifacts/seed35.log`). |
| R3-F2 | Eigenaarsbesluit #6: *Hoe werkt dit?* toont model, poging en bij `overig` de herstelreden, zonder link naar Beheer → Prompts. Die sectie hoort bij spec 34 en is hier niet gebouwd. | `tsc --noEmit` en `eslint` geslaagd; `security-analyses.tsx` bevat geen `/beheer#prompts` meer. |

## Bestanden

`scripts/verify-ahold-keten-live.sh`, `frontend/src/components/security-analyses.tsx`.
