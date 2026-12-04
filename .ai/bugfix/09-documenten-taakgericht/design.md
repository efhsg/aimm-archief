# Design Documenten

**Ontwerp:** dit bestand, met de artboards
[Documenten taakgericht](https://claude.ai/artifact/5gZoemjcD8w54wAckSPjqr#artboard-Documenten-taakgericht)
(1280 px, rij 2025 open) en
[Telefoon](https://claude.ai/artifact/5gZoemjcD8w54wAckSPjqr#artboard-Telefoon-Documenten-taakgericht)
(375 px, Laatste zoekrun open) in het canvas "AIMM schermen", met de stand van ASML op 4 december 2026.
Wijkt het canvas af, dan wint dit bestand. Het [rapport](report.md) wint van beide.
- Stijl, tokens, badges, datums en ingeklapte secties komen uit [ui.md](../../../.claude/rules/ui.md).
  Datums gaan via `formatDateTime`.
- Nieuwe badgeteksten komen in de badgetabel van ui.md: `wordt gelezen` en `wordt gezocht` onder
  `badge-info`.

## Indeling

Van boven naar beneden, in één kolom:

1. Kop met samenvatting en **Document toevoegen**
2. Formulier Document toevoegen (alleen na de knop, zoals nu)
3. Statusregel van de laatste handeling (`StatusLine`, zoals nu)
4. Aandacht (alleen met regels)
5. Tabel met voet
6. Ingeklapt: Laatste zoekrun
7. Ingeklapt: Zoeken in documenten

| Breedte | Opbouw |
|---|---|
| ≥ 1024 px, lezer dicht | Alles over de volle breedte |
| ≥ 1024 px, lezer open | Tabel links (360 px) met alleen Periode en Document; lezer rechts. Kop, Aandacht en de ingeklapte secties staan boven beide, over de volle breedte |
| < 1024 px, lezer open | Alleen de open rij blijft staan, met de lezer eronder (zoals nu) |
| < 820 px | De tabel scrollt in haar eigen `table-box`. Knoppen lopen onder elkaar door (`flex-wrap`) |

Op 375 px geldt `scrollWidth` = `innerWidth`.

## Kop

| Element | Inhoud en bron | Opmaak |
|---|---|---|
| Titel | "Documenten" | `card-h`, `h2` |
| Samenvatting | "{n} documenten · boekjaren {lijst} · {k} kwartalen · {a} aandachtspunten". Een deel met 0 valt weg, behalve het aantal documenten. Een lijst van boekjaren gebruikt "en" voor de laatste. Bron: `periods` van documenten die niet zijn ingetrokken, en het aantal regels in Aandacht | tekst 2, `--fs-3`; aantallen gewone tekst |
| Knoppen | **Rapporten zoeken** primair: de bestaande knop, die tijdens een lopende zoekrun "Opnieuw zoeken" heet en dan eerst de bestaande vraag stelt. **Document toevoegen** secundair | `flex-wrap`; primair eerst |

Zonder documenten wordt de tabel het `Empty`-blok "Geen documenten" met één zin, "Nog geen document in
dit dossier.". Aandacht blijft staan; daar staat waarom er niets is en welke knop het oplost.

## Aandacht

Kaart met kop "Aandacht" en één regel per punt. Per regel staat links de badge, daarna het onderwerp vet,
daaronder de oorzaak en waarvoor het nodig is als tekst 2, en rechts de knop (32 px, secundair) als de
soort er een heeft. Zoeken gaat via de primaire knop in de kop.

| Soort | Badge | Onderwerp | Oorzaak · nodig voor | Knop |
|---|---|---|---|---|
| Open periode (`open-periods`) | `ontbreekt` | "{Jaarverslag \| Kwartaalbericht} {label}" (boekjaar of kwartaal uit `kind`) | "Niet opgehaald: {oorzaak}. Nodig voor cijfers over {label} die alleen in documenten staan; zie Bevestiging." | geen |
| Zoekrun mislukt | `mislukt` | "Rapporten zoeken" | "{reden}. Nodig om ontbrekende perioden te vullen." | geen |
| Figure-run mislukt | `mislukt` | "Cijfers uit {Soort} {periode of bestandsnaam}" | "{reden}. Nodig om cijfers uit dit document in Bevestiging te krijgen." | **Opnieuw lezen** |
| Extractie mislukt | `mislukt` | "Tekst van {Soort} {periode of bestandsnaam}" | "{reden}. Zonder tekst leest AIMM geen cijfers en vindt Zoeken niets." | **Opnieuw uitlezen** |

De oorzaak bij een open periode komt van `candidate` (de laatste kandidaat over alle zoekruns).
Zonder kandidaat staat er "niet gevonden"; is de laatste kandidaat `toegevoegd` of `al aanwezig`, dan
staat er "document ingetrokken". De vertaling van `HTTP <n>` staat in het rapport, regel 4.
Het domein is de host van de kandidaat-URL. Een bestandsnaam staat er alleen als het document geen
periode heeft.

Volgorde: eerst zoekrun en open perioden (periode-eind nieuwste eerst), dan figure-runs, dan
extracties. Tijdens een lopende zoekrun vervallen de open perioden. De voortgang staat dan in Laatste
zoekrun, die vanzelf open is.

## Tabel

`table-box`, regel ongeveer 38 px, kopregel `th`.

| Kolom | Inhoud | Opmaak |
|---|---|---|
| Periode | Labels uit `periods`, gescheiden door ", "; anders "–" | mono |
| Soort | `SOURCE_LABEL` (met omschrijving bij Overig) | tekst |
| Cijfers | Volgens rapport regel 5, of een badge `wordt gelezen` of `mislukt` | getallen in mono, rechts |
| Document | Bestandsnaam als knop (`link`), afgekapt met "…"; de volledige naam in `title`. Daarachter alleen een badge bij een uitzondering: `extractie bezig`, `geen tekst`, `mislukt` of `ingetrokken` | tekst |

Een klik op de bestandsnaam of de rij zet `aria-expanded` en opent onder de rij een detailregel over de
volle breedte:

- "Bron: {domein} · opgehaald {datum}". Het domein is een link naar `requested_url` (nieuw tabblad), één
  regel per herkomst. Bij een upload: "Bron: toegevoegd als bestand".
- "{PDF | HTML | Tekst} · {grootte} · {n pagina's | passages}" plus de bestaande zin over pagina's zonder
  tekst.
- "Toegevoegd {datum}". "Ingetrokken op {datum}" alleen als dat zo is.
- De tekst van de extractie alleen bij een uitzondering, met de bestaande teksten uit `extractionLabel`.
- Cijfers: "Gelezen {datum}" en de bestaande `details` "Afgewezen waarden".
- De bestaande acties: Opnieuw uitlezen, Cijfers opnieuw lezen, Brontype wijzigen, Downloaden en
  Verwijderen (destructief, apart).

**Voet** (`card-f`): **Alle cijfers opnieuw lezen** (secundair, `btn-sm`), met daarnaast tekst 2: "Leest
alle jaarverslagen en kwartaalberichten opnieuw, na elkaar." De knop staat er alleen als er zo'n document is.

## Laatste zoekrun (ingeklapt)

| Element | Inhoud |
|---|---|
| Kop | "Laatste zoekrun" |
| Titelregel | Bij `gereed`: "{datum} · {x} toegevoegd · {y} al aanwezig · {z} overgeslagen". Overgeslagen telt ook grens bereikt. Bij `mislukt`: badge `mislukt` en "{datum} · {reden}". Bij `bezig`: badge `wordt gezocht` en "gestart {tijd}". Zonder zoekrun: "nog niet gezocht" |
| Open vanzelf | bij `bezig` en `mislukt` |
| Inhoud | Tabel met Periode, Soort, Uitkomst en Bron: één rij per kandidaat, in de volgorde van de zoekrun, plus een rij per gevraagde periode zonder kandidaat. Uitkomst is "wacht…", "toegevoegd", "al aanwezig", "overgeslagen: {oorzaak}", "grens bereikt: {reden}" of "niet gevonden". Soort komt van de gevraagde periode met dat label; bij een niet-gevraagd label "–". Bron is het domein als link naar de volledige URL, alleen bij een http(s)-adres; anders het adres als tekst. Daaronder de bestaande voortgang tijdens `bezig` en tekst 2: "Zoekt kwartaalberichten en jaarverslagen voor de open perioden en voegt ze toe." |

Geen provider en geen model.

## Zoeken in documenten (ingeklapt)

| Element | Inhoud |
|---|---|
| Kop | "Zoeken in documenten" |
| Titelregel | "{n} documenten met tekst" (extractie `gereed`) |
| Inhoud | Het bestaande zoekformulier en de treffers. Een klik op een treffer opent de lezer en klapt de rij van dat document open |

## Toestanden

- Laden: `Loading` "Documenten laden…" in de tabelkaart. Kop en Aandacht wachten op lijst, zoekrun en open
  perioden.
- Fout bij de lijst of de zoekrun: `alert` in alleen dat onderdeel, met **Opnieuw proberen** (zoals nu).
- De lijst ververst elke 3 s zolang een extractie, figure-run of zoekrun `bezig` is (zoals nu).
