# Eén route naar een analyse

**Doel** — Elke analyse ontstaat langs één route in `application`, of ze nu uit CLI, Eerste analyse of het
Analyse-formulier komt.

**Vereiste kwaliteit** — De [principes](../../../../CLAUDE.md#principes) en [testing.md](../../../../.claude/rules/testing.md).
DRY; geen nieuwe poort.

**Aanleiding.** `use_cases.analyse_run` (`application/use_cases.py:1909`, aangeroepen uit `cli.py:1090` en
`eerste_analyse.py:397`) roept `analytics.maak` aan. `nieuwe_analyse` (`application/nieuwe_analyse.py:63`,
aangeroepen uit `http.py:3065`) roept `slotkoersweigering` en dan `analytics.nieuwe_analyse` aan. Beide delen
`snapshot_invoer`; de volledige slotkoerscontrole zit alleen op de tweede route.

## Resultaat

1. Alle drie de ingangen maken de run via dezelfde functie in `application`.
2. De bestaande slotkoerscontrole (`slotkoersweigering`, `use_cases.py:2118`) geldt voor elke ingang.

## Buiten deze opdracht

Rekenregels in `analytics` en de AI-opstelling van Eerste analyse.

## Meetbare acceptatie

- `sh scripts/check.sh` slaagt, net als de integratietests die `sh scripts/verify-select.sh main` noemt.
- De aanroeppaden vanuit `cli.py`, `eerste_analyse.py` en `http.py` komen vóór Analytics samen in de functie die de run maakt.

## Beoordeelbare acceptatie

Wie de route naar een analyse zoekt, vindt één plek.

## Beschermde invarianten

Opgeslagen runs en hun uitkomsten veranderen niet; het aantal testmethoden groeit niet.

## Acceptatietest eigenaar

Erwin maakt voor Ahold een analyse via het Analyse-formulier en een via `aimm analyse` en ziet beide in tabblad Analyse.

Voorbereiding: `sh scripts/verify-ahold-keten-live.sh --acceptatie` zet Ahold met snapshot en ouderrun klaar.
