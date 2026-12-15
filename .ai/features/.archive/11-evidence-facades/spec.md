# Evidence-facades

**Vervallen op 15 december 2026.** De [architectuurreview](../../../../project/evaluaties/vijf-stappen.md#bouwvolgorde) brengt de noodzakelijke vereenvoudiging onder bij 07.

**Doel** — `aimm.evidence` biedt kleine facades, elk over één smalle opslag-interface, in plaats van één klasse met
67 publieke methoden. Gedrag blijft gelijk. Stap 8, de laatste van het opsplitsen van `evidence`.

**Vereiste kwaliteit** — De [principes](../../../../CLAUDE.md#principes) en [testing.md](../../../../.claude/rules/testing.md).
Alleen structuur; geen nieuwe test.

**Aanleiding.** `Evidence` (`evidence/api.py:1604–3530`) heeft 67 publieke methoden over imports, documenten,
snapshots en cijferruns. Kleine voorbeelden bestaan al: `DocumentStorage` (`api.py:1455`) en `DocumentReader`
(`api.py:1511`).

## Resultaat

1. **Facades** `Imports`, `Documents`, `Snapshots` en `Runs` (cijferruns en rapporten zoeken), elk over de
   deel-interface uit [07](../../07-evidence-opslag-interfaces/spec.md). Na [04](../04-bronvolgorde-zonder-keuzes/spec.md)
   is er geen facade voor bevestigen nodig.
2. **`application`** krijgt per gebruik alleen de facade die het nodig heeft; `bootstrap` bouwt ze.
3. `Evidence` verdwijnt.

## Buiten deze opdracht

Gedragswijzigingen. Bouw dit als laatste, na [07](../../07-evidence-opslag-interfaces/spec.md)–10.

## Meetbare acceptatie

- `sh scripts/check.sh` slaagt, net als de integratietests die `sh scripts/verify-select.sh main` noemt.
- Geen facade heeft meer dan 20 publieke methoden.

## Beoordeelbare acceptatie

Wie één stap wijzigt, leest één facade en één interface.

## Beschermde invarianten

HTTP, CLI, database en het aantal testmethoden blijven gelijk.

## Acceptatietest eigenaar

Erwin doorloopt op aimm-dev voor Ahold import, document, snapshot en analyse en ziet alles zoals voor de release.
