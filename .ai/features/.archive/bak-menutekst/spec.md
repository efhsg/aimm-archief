# Juiste toelichting in het back-upmenu

**Sluit:** geen acceptatie-ID. Herstel van bevinding BAK-2026-01 uit het
[moduleverslag Backups](../../../../project/onderhoud/backups.md).
**Status:** opgesteld op 12 november 2026; tekst door Erwin goedgekeurd, klaar voor de lus van
PromptManager.
**Bronnen:** [techstack → Back-up — vastgesteld](../../../../project/aimm_techstack.md#back-up--vastgesteld),
[README → Back-up en herstel](../../../../README.md#back-up-en-herstel).
**Cyclus:** [lus van PromptManager](../../../../.claude/rules/workflow.md#lus-van-promptmanager).

## Aanleiding

Het menu op `/beheer` zegt "Alleen de database. Dagelijks automatisch; de 30 nieuwste blijven
bewaard." Sinds F2.4 kopieert elke back-up ook de documenten. De rotatie op 30 geldt alleen voor
de databasedumps; de documentkopie voegt alleen toe. Herstel via het menu zet alleen de database
terug.

## Resultaat

De toelichting onder **Back-ups** in `frontend/src/components/backups-view.tsx` luidt:

> De database en de documenten. Dagelijks automatisch; van de database blijven de 30 nieuwste
> back-ups bewaard. Herstellen zet alleen de database terug.

Verder verandert er niets.

## Budget

Herstelrondes: 1

## Meetbare acceptatie

1. `sh scripts/check.sh` eindigt met exit 0; `docker compose run --build --rm test` eindigt met
   exit 0.
2. `grep -rn "Alleen de database" frontend/src` geeft geen uitvoer.

## Beoordeelbare acceptatie

- Alleen deze tekst wijzigt; geen nieuwe test, component of stijl.

## Beschermde invarianten

- Aanvragen, polling, foutafhandeling en het herstelvenster van het menu blijven gelijk.
- Back-up en herstel zelf (`docker/backup.sh`) wijzigen niet.
- De beschermde paden uit `.ai/loop.json` blijven ongewijzigd. Niet testen tegen `aimm-dev`.

## Acceptatietest eigenaar

Browsercontrole in de acceptatieomgeving van de branch (`ACCEPTANCE_URL`).

1. Open `/beheer` op 1280 px breed. Verwacht: onder **Back-ups** staat de tekst uit Resultaat,
   en nergens "Alleen de database".
2. Bekijk dezelfde pagina op 375 × 812 px. Verwacht: de tekst is volledig leesbaar, zonder
   horizontaal scrollen van de pagina.

Akkoord als elke stap de verwachte uitkomst heeft.

## Buiten deze opdracht

- De verouderde zinnen in techstack en chatontwerp (BAK-2026-02 en -03); die staan in de todo.
- Herstel van documenten via het menu.
