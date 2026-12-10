# Verwijderen zonder tegenhouders

**Vervallen op 10 december 2026 (besluit Erwin).** Er is geen concrete hinder door intrekken, en verwijderen zonder tegenhouders maakt bestaande analyses en citaten minder herleidbaar.

**Doel** — Verwijderen is bevestigen en weg. Wat ernaar verwijst, staat in de bevestiging als melding en houdt
niets tegen. Intrekken verdwijnt; verwijderen vervangt het.

**Vereiste kwaliteit** — De [principes](../../../../CLAUDE.md#principes) en [testing.md](../../../../.claude/rules/testing.md).
Eén gebruiker; geen bescherming tegen gelijktijdige wijzigingen.

**Aanleiding (inventaris A5).** `application/verwijderen.py` (282 regels) zet een document met een tegenhouder
(keuze, snapshot of citaat) om in een intrekking en eist anders een bevestiging met aantallen (409 bij verschil).
De database bewaakt hetzelfde: `evidence.document_blockers`, de telcontrole in `evidence.delete_document` (0033),
`delete_citations` (0031) en `protect_currency_source` (0034). Snapshots en analyses vragen een bevestigde set
afhankelijke analyses (`AnalysesGewijzigdError`). Een snapshot bewaart zijn eigen waarden (`snapshot_values`), een
citaat zijn eigen tekst en vindplaats.

## Resultaat

1. **Document.** Na één bevestiging gaat het document weg met zijn waarnemingen, passages en cijferruns, ook als een
   snapshot of citaat ernaar verwijst. Snapshots en citaten blijven leesbaar uit hun kopie; de bron toont "document
   verwijderd". De bevestiging noemt het aantal verwijzingen.
2. **Waarneming.** Een handmatige waarneming kan weg in plaats van ingetrokken. Een automatische waarneming gaat alleen
   mee met haar cijferrun.
3. **Intrekken weg.** `document_withdrawals`, `observation_withdrawals`, de intrekroutes en -commando's, en de
   triggers en controles die erop leunen (nieuwe migratie, alleen vooruit). Ook de valutabescherming bij intrekken
   (`protect_currency_source`, `protect_currency_document`).
4. **Snapshot en analyse.** De bevestiging noemt de afhankelijke analyses; de server verwijdert de huidige set zonder
   telcontrole. `AnalysesGewijzigdError` en `GevolgenGewijzigdError` vervallen.
5. **Frontend.** `document-delete.tsx` en `history-delete.tsx` zonder tegenhouders en telcontrole.

Het verwijderen van een heel aandeel blijft gelijk: naam typen, en 409 bij een lopende import of een tweede effect.

## Buiten deze opdracht

Keuzes ([04](../../04-bronvolgorde-zonder-keuzes/spec.md)) en valutaregels bij vastleggen ([11](../11-valuta-als-gegeven/spec.md)).

## Meetbare acceptatie

- Integratietest: een document waarnaar een snapshot en een citaat verwijzen, gaat weg (204); het snapshot levert
  dezelfde waarden en het citaat dezelfde tekst. Vervangt de tegenhoudertests; het aantal testmethoden daalt.
- `sh scripts/check.sh` slaagt, net als de integratietests die `sh scripts/verify-select.sh main` noemt.

## Beoordeelbare acceptatie

Elke verwijderknop vraagt één bevestiging met een korte melding van wat ernaar verwijst, en werkt daarna.

## Beschermde invarianten

- Een verwijdering raakt alleen het eigen aandeel (eigenaarscontrole blijft).
- Opgeslagen snapshots, runs, citaten en aanbevelingen houden hun waarden.

## Acceptatietest eigenaar

Erwin verwijdert in het dossier van Ahold een document waarnaar een snapshot verwijst en opent daarna dat snapshot.
