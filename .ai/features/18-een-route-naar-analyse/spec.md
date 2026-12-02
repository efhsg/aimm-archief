# Eén route naar een analyse

**Doel** — Elke analyse ontstaat langs één route in `application`, of ze nu uit CLI, Eerste analyse of het
Analyse-formulier komt.

**Vereiste kwaliteit** — De [principes](../../../CLAUDE.md#principes) en [testing.md](../../../.claude/rules/testing.md).
DRY; geen nieuwe poort.

**Aanleiding.** `use_cases.analyse_run` (`application/use_cases.py:1630`, aangeroepen uit `cli.py:1048` en
`eerste_analyse.py:222`) roept `analytics.maak` aan. `nieuwe_analyse` (`application/nieuwe_analyse.py:52`,
aangeroepen uit `http.py:2692`) roept `slotkoersweigering` en dan `analytics.nieuwe_analyse` aan. Beide delen
`snapshot_invoer`; de slotkoerscontrole zit alleen op de tweede route.

## Resultaat

1. Eén functie in `application` voor alle drie de ingangen; de andere verdwijnt.
2. De slotkoerscontrole (`slotkoersweigering`, `use_cases.py:1683`) geldt voor elke ingang. Ze weigert alleen als de
   slotkoers ontbreekt of bij een ander aandeel hoort; een niet-herleidbare notering wordt een opmerking, zoals in
   [02a](../.archive/02a-marktinvoer-uit-snapshot/spec.md).

## Buiten deze opdracht

Rekenregels in `analytics` en de AI-opstelling van Eerste analyse.

## Meetbare acceptatie

- `sh scripts/check.sh` slaagt, net als de integratietests die `sh scripts/verify-select.sh main` noemt.
- `grep -rn "def nieuwe_analyse\|def analyse_run" backend/src/aimm/application` vindt één functie.

## Beoordeelbare acceptatie

Wie de route naar een analyse zoekt, vindt één plek.

## Beschermde invarianten

Opgeslagen runs en hun uitkomsten veranderen niet; het aantal testmethoden groeit niet.

## Acceptatietest eigenaar

Erwin maakt voor Ahold een analyse via het Analyse-formulier en een via `aimm analyse` en ziet beide in tabblad Analyse.
