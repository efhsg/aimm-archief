# Design Documenten: één antwoord

**Ontwerp:** dit bestand, met de artboards
[Documenten per periode](https://claude.ai/artifact/5gZoemjcD8w54wAckSPjqr#artboard-Documenten-taakgericht)
(1280 px) en
[Telefoon](https://claude.ai/artifact/5gZoemjcD8w54wAckSPjqr#artboard-Telefoon-Documenten-taakgericht)
(375 px, lezer open) in het canvas "AIMM schermen". Wijkt het canvas af, dan wint dit bestand; het
[rapport](report.md) wint van beide. Alles wat hier niet staat, blijft zoals in
[design 09](../.archive/09-documenten-taakgericht/design.md).
- Stijl, tokens en badges: [ui.md](../../../.claude/rules/ui.md). Het raster volgt Dekking op Overzicht
  (`.coverage`, `.mark`).

## Wat de belegger hier wil

Zien: kan ik verder (actueel voor een advies?), en zo niet, wat ontbreekt en waarom. Doen: het gat laten vullen,
een bron openen. Alles wat daar niet aan bijdraagt, staat niet op de pagina.

## Indeling

Eén kaart "Documenten":

1. Kaartkop: "Documenten" en **Document toevoegen** (secundair)
2. Antwoordblok
3. Uitzonderingen (alleen bij een mislukte figure-run of extractie, zoals in 09; de regel begint met soort en
   periode, zoals de `title` van de cel)
4. Raster
5. Overige documenten (één regel, zoals in 09)
6. Voet (`card-note`): rechts **Alle cijfers opnieuw lezen** (secundair, `btn-sm`), alleen als er een
   jaarverslag of kwartaalbericht is

Daaronder de lezer (alleen als die open is) en ingeklapt Zoeken in documenten.

## Antwoordblok

`card-b`, eerste regel `--fs-4`, de rest `--fs-3`, knop eronder.

| Situatie | Inhoud |
|---|---|
| Verouderd | badge `verouderd` + "Niet actueel voor een advies: {labels} ontbreekt." (meervoud "ontbreken") |
| Actueel | "Actueel tot {label}." |
| Onbekend | "Actualiteit onbekend: nog geen periode gedekt." of "Actualiteit onbekend: geen periode verwacht in de laatste twaalf maanden." |
| Andere open perioden | "Ook {labels} ontbreken." na Verouderd, anders "{labels} ontbreken." (enkelvoud bij één) |
| Oorzaak | Eén oorzaak: "{oorzaak}." Meer: "{oorzaak} ({labels})." per oorzaak. Mislukte zoekrun: "Rapporten zoeken mislukt: {reden}." |
| Gebruik | "Bron voor {w} waarnemingen in Bevestiging en voor de tekst van analyse en advies." (enkelvoud bij 1); "{w} waarnemingen in Bevestiging" is een link naar `#bevestiging`. w = som van `figures.accepted` van actieve documenten; bij 0: "Bron voor de tekst van analyse en advies." Tekst 2, `--fs-2`, direct boven de knop |
| Knop | **Opnieuw zoeken** primair bij een open periode of mislukte zoekrun; anders **Rapporten zoeken** secundair. Tijdens een zoekrun de bestaande voortgang op de plek van de knop |
| Geen zoekrun | Alleen "Nog niet naar rapporten gezocht." en **Rapporten zoeken** primair; geen raster |

Labels oudste eerst, in mono.

## Raster

Tabel `table coverage` met naam "Documenten per periode". Kolommen: "Periode" en de laatste vijf jaren met een
gevraagde of gedekte periode (oud naar nieuw). Rijen: "Jaarverslag", "Kwartaal 1" tot en met "Kwartaal 4".

| Toestand | Cel |
|---|---|
| Document | `.mark` "✓" in de ok-kleuren, in een knop van minstens 32 × 32 px zonder eigen achtergrond; naam "{Jaarverslag \| Kwartaalbericht} {label} openen". Het open document krijgt de focusring |
| Uitzondering | `.mark` "!" in de err-kleuren, ook een knop; naam en `title` "{Soort} {label}: {cijfers lezen mislukt \| uitlezen mislukt \| geen tekst}" |
| Bezig | `.mark` "…" in de info-kleuren, ook een knop; naam en `title` "{Soort} {label}: {extractie bezig \| wordt gelezen}" |
| Ontbreekt | `.mark` "✕" in de err-kleuren; naam "{Jaarverslag \| Kwartaalbericht} {label} ontbreekt" |
| Niet gevraagd | Leeg; verborgen tekst "niet gevraagd" |

Geen legenda. Op een telefoon gelden de regels van Dekking: geen vaste kolombreedte, 2 px
zijruimte, kleine jaarkoppen, en de laatste kolom houdt rechts 12 px ruimte tot de kaartrand (gemeten op de
artboards: op 375 px is het raster 341 px breed zonder overloop).
