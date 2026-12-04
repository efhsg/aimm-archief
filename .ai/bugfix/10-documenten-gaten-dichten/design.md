# Design Documenten: gaten dichten

**Ontwerp:** dit bestand, met de artboards
[Documenten per periode](https://claude.ai/artifact/5gZoemjcD8w54wAckSPjqr#artboard-Documenten-taakgericht)
(1280 px) en
[Telefoon](https://claude.ai/artifact/5gZoemjcD8w54wAckSPjqr#artboard-Telefoon-Documenten-taakgericht)
(375 px, lezer open) in het canvas "AIMM schermen". "[n]" daar is het aantal uit `waiting`. Wijkt het canvas
af, dan wint dit bestand; het [rapport](report.md) wint van beide. Alles wat hier niet staat, blijft zoals
in [design 09](../.archive/09-documenten-taakgericht/design.md).
- Stijl, tokens en badges: [ui.md](../../../.claude/rules/ui.md).

## Kop

| Element | Inhoud | Opmaak |
|---|---|---|
| Antwoordzin | Zoals in 09, met erna (alleen als n > 0): "{n} begrippen in Bevestiging wachten hierop." (bij één: "1 begrip in Bevestiging wacht hierop."). n is het aantal verschillende sleutels in alle `waiting` | `--fs-4`; het deel tot en met "Bevestiging" is een link naar `#bevestiging` |
| Hint | "Rapporten zoeken probeert eerst andere bronnen dan de adressen die vorige keer werden overgeslagen." Alleen als de laatste zoekrun minstens één kandidaat oversloeg | `--fs-2`, tekst 2, onder de knoppen |

## Raster

| Toestand | Vakje |
|---|---|
| Document | Ongewijzigd: vinkje in `--ok-bg`, 44 × 36 px |
| Ontbreekt | Kruis (stroke-icoon, 16 px) in een vlak van 44 × 36 px in `--err-bg`, kleur `--err`; `role="img"` met naam "{Jaarverslag \| Kwartaalbericht} {label} ontbreekt" |
| Niet gevraagd | Ongewijzigd: "–" |
| Uitzondering | Badge achter het vinkje; op < 820 px eronder |

Op ≥ 820 px: vakjes minstens 72 px breed, rijkoppen "Jaarverslag" en "Kwartaal 1"–"Kwartaal 4".

Op < 820 px:
- vakjes minstens 48 px, 2 px binnenruimte; het vlak van 44 × 36 px blijft;
- rijkoppen "Jaar" en "Q1"–"Q4", met de lange naam als toegankelijke naam;
- geen zijmarge rond het raster binnen de kaart;
- een uitzonderingsbadge onder het vinkje.

Zo past een raster van vijf jaren op 375 px; met meer jaren scrollt het in zijn `table-box`.

## Oorzaken

Onder "**Niet opgehaald:** {oorzaak} · {perioden}" een tweede regel in tekst 2, `--fs-2`: "Wachten hierop:
{n} begrippen voor {label}, {m} voor {label}." Enkelvoud bij 1. Alleen perioden met n > 0, oudste eerst.

## Voet

Links de legenda: een klein vinkjesvlak (24 × 20 px) met "document", een klein kruisvlak met "ontbreekt",
en "– niet gevraagd". Rechts, zoals nu, **Alle cijfers opnieuw lezen**.
