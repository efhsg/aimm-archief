# Design Documenten: gaten dichten

**Ontwerp:** dit bestand, met de artboards
[Documenten per periode](https://claude.ai/artifact/5gZoemjcD8w54wAckSPjqr#artboard-Documenten-taakgericht)
(1280 px) en
[Telefoon](https://claude.ai/artifact/5gZoemjcD8w54wAckSPjqr#artboard-Telefoon-Documenten-taakgericht)
(375 px, lezer open) in het canvas "AIMM schermen". "[n]" daar is het aantal uit `waiting`. Wijkt het canvas
af, dan wint dit bestand; het [rapport](report.md) wint van beide. Alles wat hier niet staat, blijft zoals
in [design 09](../.archive/09-documenten-taakgericht/design.md).
- Stijl, tokens en badges: [ui.md](../../../.claude/rules/ui.md). Het raster volgt Dekking op Overzicht
  (`.coverage`, `.mark`, legenda in `card-note`).

## Kop

| Element | Inhoud | Opmaak |
|---|---|---|
| Kaartkop | "Documenten" met rechts "{g} van {v} perioden" | `card-h`, zoals Dekking; telcijfer als `muted` |
| Actualiteit | `actueel`: "Actueel tot {label}." · `verouderd`: badge `verouderd` + "Voor een advies ontbreekt {labels}." · `onbekend`: "Actualiteit onbekend: …" (tekst per reden in het rapport) | `--fs-4`, eerste regel van `card-b` |
| Wachten | "{m} begrippen in Bevestiging wachten op ontbrekende perioden." (enkelvoud bij één), alleen als m > 0 | `--fs-3`; het deel tot en met "Bevestiging" is een link naar `#bevestiging` |
| Knoppen | **Document toevoegen** secundair; **Rapporten zoeken** secundair, alleen zonder open periode en zonder mislukte zoekrun | rechts naast de actualiteit, `flex-wrap` |

Zonder zoekrun: geen raster en geen oorzaken, maar `Empty` "Nog niet naar rapporten gezocht." met **Rapporten
zoeken** primair; documenten staan bij Overige documenten.

## Raster

Tabel `table coverage` met naam "Documenten per periode". Kolommen: "Periode" en de laatste vijf jaren met een
gevraagde of gedekte periode (oud naar nieuw). Rijen: "Jaarverslag", "Kwartaal 1" tot en met "Kwartaal 4".

| Toestand | Cel |
|---|---|
| Document | `.mark` "✓" in de ok-kleuren (zoals "bruikbaar" in Dekking), in een knop van minstens 32 × 32 px zonder eigen achtergrond; naam "{Jaarverslag \| Kwartaalbericht} {label} openen". Het open document krijgt de focusring |
| Uitzondering | `.mark` "!" in de err-kleuren, ook een knop; verborgen tekst "uitzondering" |
| Bezig | `.mark` "…" in de info-kleuren, ook een knop; verborgen tekst "bezig" |
| Ontbreekt | `.mark` "✕" in de err-kleuren; verborgen tekst "{Jaarverslag \| Kwartaalbericht} {label} ontbreekt" |
| Niet gevraagd | Leeg; verborgen tekst "niet gevraagd" |

Op een telefoon gelden de regels van Dekking: geen vaste kolombreedte, 2 px zijruimte, kleine jaarkoppen.

## Oorzaken

Zoals in 09, met twee wijzigingen:
- Onder "**Niet opgehaald:** {oorzaak} · {perioden}" een tweede regel in tekst 2, `--fs-2`: "Wachten hierop:
  {n} begrippen voor {label}, {m} voor {label}; niets voor {labels}." Enkelvoud bij 1; oudste eerst; een
  deel zonder perioden valt weg.
- De regels "Niet opgehaald" en "Rapporten zoeken mislukt" staan samen, met daaronder **Opnieuw zoeken**
  (primair, de enige primaire knop van de kaart). Tijdens een lopende zoekrun staat daar de bestaande
  voortgang. Opnieuw lezen en Opnieuw uitlezen blijven achter hun eigen regel.

## Voet

`card-note` zoals bij Dekking: de legenda (`.legend`) met alleen de tekens die het raster toont, elk met zijn
tekst ("document", "uitzondering", "bezig", "ontbreekt"). Rechts, zoals nu, **Alle cijfers opnieuw lezen**.
