# Valuta als gegeven

**Doel** — Valuta is een eigenschap van een waarde, geen poort. Een dossier rekent in de rapportagevaluta van de
onderneming; een afwijkende valuta wordt een melding. AIMM rekent niet om.

**Vereiste kwaliteit** — De [principes](../../../CLAUDE.md#principes) en [testing.md](../../../.claude/rules/testing.md).
Werkt voor elk aandeel, ook buiten de euro.

**Aanleiding (inventaris A6).** De catalogus legt ondernemingsbedragen vast op EUR (`evidence/catalog.py:105`); een
andere valuta wordt "ongeldig" (`completeness.py:355`) en de bruto schuld eist EUR (`:1073`). Vastleggen weigert op
vijf valutaregels (`_record_market`, `api.py:1935`), plus `record_observation` (`:1845`). Een snapshotvariant weigert
bij een andere slotkoersvaluta (`analytics/snapshotvariant.py:183`), terwijl `marktinvoer.py:85` daar al een
opmerking van maakt.

## Resultaat

1. **Dossiervaluta.** Ondernemingsbedragen verwachten de rapportagevaluta van de onderneming, uit ESEF of anders
   EODHD, in plaats van vast EUR. Een waarde in een andere valuta komt het snapshot in met een melding; de bruto
   schuld eist dezelfde valuta als het dossier.
2. **Vastleggen.** Blijft: een bedrag heeft een valutacode van drie letters en een document hoort bij het effect of
   is gedeeld. Weg: de geldigheidsregels rond slotkoersvaluta, documentvaluta en begrip in `_record_market` en
   `record_observation`, en `documents.validity_currency` waar alleen die regels het gebruiken.
3. **Analyse.** `snapshotvariant.py` maakt van een andere slotkoersvaluta een opmerking, zoals `marktinvoer.py`.

De vijf marktbegrippen en hun geldigheid per valuta (`validity="valuta"`) blijven.

## Buiten deze opdracht

Omrekenen tussen valuta, de valutabescherming bij intrekken ([10](../10-verwijderen-zonder-tegenhouders/spec.md)) en
de bron van marktwaarden ([12](../12-marktwaarde-met-url/spec.md)).

## Meetbare acceptatie

- Unit-test: een dossier in USD met USD-bedragen is volledig; één EUR-bedrag daarin geeft een melding en geen
  "ongeldig". Vervangt de EUR-tests; het aantal testmethoden daalt.
- `sh scripts/check.sh` slaagt, net als de integratietests die `sh scripts/verify-select.sh main` noemt.
- aimm-dev, Ahold: een nieuw snapshot is gelijk aan het nieuwste bestaande snapshot (tolerantie 0,5%).

## Beoordeelbare acceptatie

Een valutaverschil leest als melding bij de waarde, nergens als weigering.

## Beschermde invarianten

- Opgeslagen snapshots en runs veranderen niet.
- Marktbegrippen per valuta worden gedeeld tussen ondernemingen met die valuta, zoals nu.

## Acceptatietest eigenaar

Erwin maakt een snapshot voor Ahold en ziet dezelfde waarden als in het vorige snapshot.
