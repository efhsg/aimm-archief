# Design Documenten

**Ontwerp:** dit bestand, met de artboards
[Documenten per periode](https://claude.ai/artifact/5gZoemjcD8w54wAckSPjqr#artboard-Documenten-taakgericht)
(1280 px, lezer dicht) en
[Telefoon](https://claude.ai/artifact/5gZoemjcD8w54wAckSPjqr#artboard-Telefoon-Documenten-taakgericht)
(375 px, lezer open na een klik op jaarverslag 2025) in het canvas "AIMM schermen", met de stand van ASML
op 4 december 2026. Wijkt het canvas af, dan wint dit bestand. Het [rapport](report.md) wint van beide.
- Stijl, tokens, badges, datums en ingeklapte secties komen uit [ui.md](../../../../.claude/rules/ui.md).
  Datums gaan via `formatDateTime`.
- Nieuwe badgetekst in de badgetabel van ui.md: `wordt gelezen` onder `badge-info`.

## Wat de belegger hier wil

Zien: welke perioden een bron hebben, welke ontbreken en waarom. Doen: het gat laten vullen (één knop), een
bron openen. Onderhoud van één document (brontype, opnieuw uitlezen, verwijderen) hoort in de lezer.

## Indeling

Eén kaart "Documenten", daaronder de lezer (alleen als die open is) en de ingeklapte zoekfunctie:

1. Kop: titel, antwoordzin, knoppen
2. Voortgang van een lopende zoekrun (bestaand, alleen tijdens `bezig`)
3. Periodenraster
4. Oorzaken
5. Overige documenten
6. Voet: legenda "– niet gevraagd" en **Alle cijfers opnieuw lezen**
7. Lezer (onder de kaart, volle breedte)
8. Ingeklapt: Zoeken in documenten

| Breedte | Opbouw |
|---|---|
| ≥ 820 px | Alles over de volle breedte; het raster is zo breed als zijn kolommen |
| < 820 px | Knoppen in de kop lopen onder de zin door; het raster scrollt in zijn eigen `table-box` |

Het formulier Document toevoegen en de statusregel van de laatste handeling staan onder de kop, zoals nu.
Op 375 px geldt `scrollWidth` = `innerWidth`.

## Kop

| Element | Inhoud | Opmaak |
|---|---|---|
| Titel | "Documenten" | `h2` |
| Antwoordzin | Met open perioden: "{Jaarverslagen a en b} en {kwartalen c en d} ontbreken." (enkelvoud bij één: "Jaarverslag 2023 ontbreekt."; elk deel valt weg als het leeg is). Meer dan vier open perioden: "{n} perioden ontbreken." Geen open perioden en minstens één document met periode: "Alle gevraagde perioden hebben een document." Nog geen zoekrun: "Nog niet naar rapporten gezocht." | `--fs-4`, tekst |
| Knoppen | **Rapporten zoeken** primair (bestaand; "Opnieuw zoeken" met de bestaande vraag tijdens een lopende zoekrun), **Document toevoegen** secundair | `flex-wrap` |

## Periodenraster

Tabel met toegankelijke naam "Documenten per periode". Kopregel: "Periode" en de jaren, oud naar nieuw, in
mono. Rijen: "Jaarverslag", "Kwartaal 1" tot en met "Kwartaal 4". Cellen gecentreerd, 44 px hoog, minstens
104 px breed.

| Toestand | Vakje |
|---|---|
| Document | Vinkje (stroke-icoon) in een vlak van 44 × 36 px in `--ok-bg`, kleur `--ok`; een link naar de lezer met `aria-label` "{Jaarverslag \| Kwartaalbericht} {label} openen". Het open document krijgt een focusrand in `--brand` |
| Document met uitzondering | Vinkje met erachter de badge: `mislukt`, `geen tekst`, `extractie bezig` of `wordt gelezen` |
| Ontbreekt | Badge `ontbreekt` |
| Niet gevraagd | "–" in `--border-strong`, `aria-label` "niet gevraagd" |

## Oorzaken

Lijst onder het raster, één regel per oorzaak, `--fs-3`:

- "**Niet opgehaald:** {oorzaak} · {perioden}", perioden in mono, oudste eerst.
- "**Rapporten zoeken mislukt:** {reden}"
- "**Cijfers lezen mislukt:** {reden} · {soort periode of bestandsnaam}" met knop **Opnieuw lezen**
  (`btn-sm`, secundair)
- "**Uitlezen mislukt:** {reden} · {soort periode of bestandsnaam}" met knop **Opnieuw uitlezen**

Zonder oorzaak vervalt de lijst.

## Overige documenten

Eén regel met `border-top`: "Overige documenten" (tekst 2, vet), daarna per document de bestandsnaam als
link en de soort als tekst 2; bij een tweede document voor dezelfde periode ook die periode; bij een
ingetrokken document "ingetrokken". Zonder zulke documenten vervalt de regel.

## Lezer

Kaart onder de kaart Documenten, over de volle breedte; de pagina scrolt ernaartoe. Kop: "{Soort} {periode}"
of de bestandsnaam, met **Sluiten**. Daaronder, `--fs-2`:

- bestandsnaam (mono, breekt af waar nodig)
- "Bron: {domein} · opgehaald {datum}", domein als link (nieuw tabblad) alleen bij een http(s)-adres; bij
  een upload "Bron: toegevoegd als bestand"
- "{PDF | HTML | Tekst} · {grootte} · {n pagina's | passages}" en de bestaande zin over pagina's zonder tekst
- "Cijfers: {a} waarnemingen · {r} afgewezen (gelezen {datum})", of "niets gevraagd" / "geen waarden
  gevonden" volgens het rapport, en de bestaande `details` "Afgewezen waarden"
- de acties Opnieuw uitlezen, Cijfers opnieuw lezen, Brontype wijzigen, Downloaden en Verwijderen
  (destructief, rechts)

Dan de bestaande paginabalk en tekst.

## Zoeken in documenten (ingeklapt)

Titelbalk "Zoeken in documenten" met titelregel "{n} documenten met tekst" (extractie `gereed`). Inhoud:
het bestaande formulier en de treffers; een treffer opent de lezer.

## Toestanden

- Laden: `Loading` "Documenten laden…" in de kaart; de antwoordzin wacht op lijst, zoekrun en open
  perioden.
- Fout bij de lijst, de zoekrun of de open perioden: `alert` in de kaart met **Opnieuw proberen**.
- Zonder documenten en zonder zoekrun: `Empty` "Geen documenten" met "Nog niet naar rapporten gezocht."; de
  knoppen in de kop blijven.
- De lijst ververst elke 3 s zolang een extractie, figure-run of zoekrun `bezig` is (zoals nu).
