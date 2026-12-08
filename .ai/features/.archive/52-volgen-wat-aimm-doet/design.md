# Ontwerp — Volgen wat AIMM doet

Canvas "Dossier – volgen wat AIMM doet" (<https://claude.ai/artifact/4eVwi8a42FmpXqPv8FrDRn>), versie 3, 8 december
2026: borden Fout, Vastgelopen en bezig, Tijdens het inrichten, Alles klaar, Telefoon, Ander tabblad en Lijst Aandelen.
Bij verschil gelden deze tekst en [ui.md](../../../../.claude/rules/ui.md).

**Afwijkingen van het canvas.** Geen "Door jou" of "Vanzelf" (niet opgeslagen); geen status `vastgelopen`: een
onderbroken taak is `mislukt` met haar reden; geen rij Rapportage-identiteit (geen run opgeslagen; Inrichten toont
haar).

## Kaart Activiteit

- Op het overzicht onder Te doen, kop "Activiteit". Per taak één rij: naam, statusbadge, rechts het tijdstip
  (`formatTime` vandaag, anders `formatDateTime`; bij `bezig` de duur, "12 min"), daaronder één regel uitkomst in
  13 px met bron en peildatum van de waarde ("risicovrije rente 2,4% (Damodaran, 1 dec 2026)").
- Volgorde: `mislukt`, dan `bezig`, dan de rest in deze vaste volgorde: Bedrijfsdata importeren, Marktgegevens
  aanvullen, Documenten zoeken, Documenten lezen, Eerste analyse opstellen, Aanbeveling opstellen. `nog niet gestart`
  staat grijs met "Start jij in {tabblad}." of "Start na de import.".
- `mislukt`: lichte foutachtergrond, de reden in foutkleur, "**Gevolg:** …", knop **Opnieuw proberen** en de link
  "Naar {tabblad}". `onvolledig`: alleen de regel "**Gevolg:** …".
- `nieuwer_dan_snapshot`: een gele regel met badge `verouderd` en "Het laatste snapshot ({datum, tijd}) is ouder dan
  deze gegevens." met de link **Snapshot maken**.
- Een klare taak met resultaat linkt ernaar: "{document} openen", "Analyse openen".
- Niets `bezig` of `mislukt`: ingeklapt als titelbalk volgens ui.md, titelregel "Niets bezig, niets mislukt · laatste:
  {taak}, {tijd}" of "… · nieuwe gegevens na het laatste snapshot".

## Gevolg per taak (uit opgeslagen velden, geen afhankelijkhedenmodel)

| Taak | `mislukt` of `onvolledig` | Gevolg |
|---|---|---|
| Bedrijfsdata importeren | een dataset met `last_failure` | "{dataset} niet bijgewerkt; de analyse gebruikt de stand van {laatste succes}." |
| Marktgegevens aanvullen | `mislukt`, `deels mislukt` | "{begrippen zonder waarde} ontbreken voor de analyse." |
| Documenten zoeken | `mislukt` | "Geen nieuwe documenten; de analyse gebruikt de bestaande." |
| Documenten lezen | laatste extractie of cijferrun `mislukt` | "De cijfers uit {document} tellen niet mee." |
| Eerste analyse, Aanbeveling | `mislukt` | "Er is geen nieuwe analyse; de vorige blijft gelden." of "Nog geen analyse." |

## Elders

- **Statusregel** boven de tabbladen, op elk tabblad behalve Overzicht, alleen bij `bezig` of `mislukt`: badge, "AIMM
  werkt aan {n} taak/taken." en/of "{taak} mislukt.", link "Naar Activiteit" (opent Overzicht).
- **Te doen**: per mislukte taak een punt (onderdeel = tabblad van de taak, badge `mislukt`, tekst "De oorzaak en
  Opnieuw proberen staan in Activiteit.", knop "Naar Activiteit"); bij `snapshot_verouderd` het punt "Snapshot",
  badge `verouderd`, "Na het laatste snapshot ({datum, tijd}) kwamen nieuwe gegevens.", knop "Naar Snapshots".
- **Lijst Aandelen**: kolom "AIMM" met badge en taaknaam, mislukt eerst; leeg als niets loopt en het snapshot actueel
  is. Een voetregel legt de kolom uit.
- **Inrichten stap 2** tijdens de import: "AIMM haalt de bedrijfsdata op. De voortgang per onderdeel staat in
  Activiteit." Een mislukt onderdeel na de import blijft zoals nu.
- **Telefoon**: Te doen en Activiteit staan vóór Kerncijfers, Koers en Dividend.
