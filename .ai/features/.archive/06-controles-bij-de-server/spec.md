# Bouwer draait alleen bewijs

**Doel** — Een herstelronde van de lus kost minuten, geen kwartier. De bouwer draait alleen wat zijn wijziging
bewijst; wat de server en de acceptatiehook per checkpoint al draaien, draait hij niet nog eens.

**Vereiste kwaliteit** — De [principes](../../../../CLAUDE.md#principes). Alleen een regelwijziging; geen nieuw script,
geen nieuwe servercontrole, geen lagere dekking.

**Aanleiding (run 275).** De server draaide per checkpoint `check.sh` (58 s) en de integratiesuite (72 s), tegelijk.
De bouwer draaide in herstelronde R1 zelf ruim 15 minuten controles (`artifacts/herstel-r1-*`): ruff, mypy,
importgrenzen, API-drift en tsc/eslint, die ook in `check.sh` zitten; integratietests, die de server ook draait;
live proeven, die de acceptatiehook ook draait; en dat per tussenstap opnieuw.

## Resultaat

1. **Regel.** In [testing.md](../../../../.claude/rules/testing.md), sectie Welke controles, vervangt één regel de
   zinnen over de lus: in de lus draait de server laag 1 en de integratiesuite, de acceptatiehook de live-proef. De
   bouwer draait de test die zijn wijziging bewijst en snelle controles op gewijzigde bestanden, en de door
   `verify-select.sh` gekozen verify-scripts één keer op zijn laatste commit. Geen `check.sh`, integratiesuite of
   live-script.

## Buiten deze opdracht

PromptManager, `.ai/loop.json`, `check.sh`, `verify-select.sh`, de verify-scripts en de acceptatiehook.

## Meetbare acceptatie

- Links en Markdown in `testing.md` kloppen. `CLAUDE.md` en de regels zonder `ui.md` blijven onder 8.000 tekens.

## Beoordeelbare acceptatie

In de eerstvolgende looprun noemt het bouwverslag van een herstelronde alleen bewijstests, snelle controles op
gewijzigde bestanden en hooguit één keer de geselecteerde verify-scripts.

## Beschermde invarianten

- Vóór de release draaien laag 1, de integratiesuite, de geselecteerde verify-scripts en de live-proef zoals nu.

## Acceptatietest eigenaar

Erwin leest na de volgende looprun het bouwverslag van één herstelronde.
