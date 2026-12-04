# Design Documenten: één woord, een lijst, en een eerlijk vinkje

**Ontwerp:** dit bestand. Het [rapport](report.md) wint van dit bestand. Alles wat hier niet staat, blijft
zoals in [design 10](../.archive/10-documenten-gaten-dichten/design.md).
- Stijl, tokens en badges: [ui.md](../../../.claude/rules/ui.md).

## Wat de belegger hier wil

Zien welke documenten er zijn en of ze cijfers leverden; zoeken in hun tekst. Eén woord: documenten; het halen
ervan heet ophalen (woordenlijst ui.md), zodat het niet lijkt op Zoeken in documenten.

## Indeling

Eén kaart "Documenten":

1. Kaartkop: "Documenten" en **Document toevoegen** (secundair), ongewijzigd
2. Antwoordblok (design 10), met de teksten hieronder
3. Uitzonderingen, nu ook "geen waarde aangenomen"
4. Raster (design 10), met het "!" hieronder
5. ~~Overige documenten~~ vervalt

Daaronder de lezer (alleen als die open is) en ingeklapt **Alle documenten**.

## Teksten

| Was | Wordt |
|---|---|
| Rapporten zoeken (knop) | Documenten ophalen |
| Opnieuw zoeken (knop) | Opnieuw ophalen |
| Nog niet naar rapporten gezocht. | Nog geen documenten opgehaald. |
| Rapporten zoeken mislukt: {reden}. | Documenten ophalen mislukt: {reden}. |
| Rapporten zoeken starten… | Documenten ophalen starten… |
| {Provider} zoekt rapporten… | {Provider} zoekt documenten… |
| Zoeken in documenten (Fold) | Alle documenten |
| {n} documenten met tekst | {n} documenten (enkelvoud bij 1) |

"Documenten ophalen: {n} van {m}" blijft. Te doen noemt "Rapporten zoeken" ook als onderdeel; dat wordt
"Documenten ophalen".

## Raster: geen waarde aangenomen

| Toestand | Cel |
|---|---|
| Actief document, laatste figure-run `gereed`, `accepted` 0, `rejected` ≥ 1 | `.mark` "!" in de err-kleuren, een knop zoals bij een andere uitzondering; naam en `title` "{Soort} {label}: geen waarde aangenomen ({r} afgewezen)" |

De regel onder het antwoordblok: **{Soort} {label}: geen waarde aangenomen**: {r} afgewezen. Daarachter
**Openen** (`btn-sm`), die de lezer opent zoals een klik op de cel. Zonder figure-run, of met `accepted` 0 en
`rejected` 0, blijft het ✓. Niet in Te doen.

## Alle documenten

Ingeklapte sectie volgens ui.md: kop "Alle documenten", titelregel "{n} documenten". Open:

1. Het zoekveld, zoals nu (label "Zoeken in documenten", knop **Zoeken**, treffers eronder).
2. Tabel `table` met naam "Alle documenten" in een `table-box`, nieuwste periode eerst, daarna op naam;
   documenten zonder periode achteraan, op naam. n telt alle rijen, ook ingetrokken. Zonder documenten geen tabel:

| Kolom | Inhoud |
|---|---|
| Document | bestandsnaam als `link`-knop die de lezer opent; een ingetrokken document krijgt de badge `ingetrokken` |
| Soort | brontype (`SOURCE_LABEL`) |
| Perioden | labels in mono, komma-gescheiden; leeg als er geen zijn |
| Cijfers | `figuresText` zonder het tijdstip ("17 waarnemingen · 12 afgewezen", "geen waarden gevonden"); leeg zonder figure-run |

Op een telefoon scrollt alleen de tabel in haar `table-box`; de pagina scrollt niet horizontaal.
