# Ontwerp — Overzicht zonder schijnalarm

Uitgangspunt: het [ontwerp van spec 52](../../../features/.archive/52-volgen-wat-aimm-doet/design.md) en het canvas
"Dossier – volgen wat AIMM doet". Bij verschil gelden deze tekst en [ui.md](../../../../.claude/rules/ui.md).

## Volgorde in de rechterkolom

| Toestand | Volgorde |
|---|---|
| Een taak `bezig` of `mislukt` | Activiteit (open), Te doen, Laatste notitie, Dekking |
| Anders | Te doen, Laatste notitie, Dekking, Activiteit (ingeklapt) |

Op een telefoon staat de rechterkolom vóór de hoofdkaarten, in dezelfde volgorde (spec 52).

## Te doen

- Geen punten voor mislukte taken; die staan in Activiteit. Het punt "Snapshot · verouderd" blijft.
- Tijdens het inrichten geen punten van een tabblad waarvan de stap van Inrichten nog niet klaar is. Leeg: de
  bestaande tekst "Niets vraagt nu een handeling."

## Activiteit

- `onvolledig`: gele badge, de reden in gewone tekst (geen foutkleur), "**Gevolg:** …", en wel **Opnieuw proberen**.
  Bij een import noemt het gevolg welke periode niet meetelt en waar de jaarcijfers vandaan komen, bijvoorbeeld
  "ESEF 30-09-2026 telt niet mee; de andere ESEF-rapportages wel."
- De ingeklapte titelregel noemt een onvolledige taak: "Niets bezig, niets mislukt · Bedrijfsdata importeren
  onvolledig".
- De uitkomstregel wordt niet afgekapt; hij loopt door over meer regels.
