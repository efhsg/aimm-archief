# Design notering kiezen

Bij een verschil wint de [spec](spec.md); [ui.md](../../../../.claude/rules/ui.md) wint voor tokens, componenten en
tekst. Canvas: [desktop, klikbaar](https://claude.ai/artifact/CLsUZJbSSupPrRaXQmRUCK#artboard-Main),
[telefoon, kiezen](https://claude.ai/artifact/CLsUZJbSSupPrRaXQmRUCK#artboard-TelefoonKiezen) en
[telefoon, na de keuze](https://claude.ai/artifact/CLsUZJbSSupPrRaXQmRUCK#artboard-Telefoon). Het scherm blijft
`frontend/src/components/security-create.tsx`.

## Stap 1 — Notering kiezen

- Kaartkop: stap 1, **Notering kiezen** (was Zoeken). Het zoekveld blijft gelijk.
- Boven de resultaten, als `legend` van één `fieldset`: ‘{n} ondernemingen gevonden. Kies de notering waarvan AIMM
  koersen en cijfers importeert. Vergelijk beurs en laatste slotkoers.’ (bij één: ‘1 onderneming gevonden.’)
- Per onderneming, in de volgorde van de API: h3 met de naam (‘Naam onbekend’ zonder naam); daaronder in tekst 2
  ‘ISIN {isin, mono} · {land} · {n} noteringen’. Het land komt uit de eerste twee letters van het ISIN via
  `Intl.DisplayNames('nl', { type: 'region' })`; een onbekende code blijft de code.
- Tabel in een `table-box`, drie kolommen:
  - **Kies**: rondje (`name="notering"`), klikdoel 44 px, `aria-label` ‘{ticker}, {beurs}, {valuta} ({naam})’.
  - **Beurs**: beursnaam, anders de beurscode; daarachter in tekst 2 ‘{beurscode} · {MIC}’ (zonder MIC alleen de
    code); op een tweede regel in tekst 2 de ticker in mono en, bij de primaire, ‘ · primaire notering’.
  - **Laatste slot** (rechts): slotkoers in mono met twee decimalen en daarachter `close_currency`; eronder in tekst 2
    `formatDate(previous_close_date)`. Ontbreekt de slotkoers, dan ‘onbekend’.
- Per onderneming eerst alleen de eerste primaire notering in API-volgorde (zonder primaire: de eerste) en de
  gekozen; daaronder de tekstknop ‘{n} andere noteringen tonen’ (‘1 andere notering tonen’) of ‘Andere noteringen
  verbergen’, met `aria-expanded`. Een gekozen rij krijgt achtergrond `--muted`.
- Niets is vooraf gekozen. Primaire knop **Deze notering gebruiken**; zonder keuze een `alert` ‘Kies eerst een
  notering.’
- Onder het zoekveld, zolang niets gekozen is (ook vóór zoeken en bij ‘Geen gewone aandelen gevonden.’): ‘Staat de
  juiste notering er niet bij? **Gegevens zelf invullen**’ (`button.link`): opent stap 2 met lege velden. Bij een
  zoekfout blijft de bestaande melding letterlijk en staan de velden open.
- Na de keuze wordt stap 1 één regel: ‘Gekozen: **{naam}** · {ticker, mono} · {beurs} · {valuta}’ met rechts
  **Andere notering kiezen** (`button.link`), dat de resultaten met de keuze terugzet. De focus gaat naar de kop van
  stap 2 (`tabIndex={-1}`).

## Stap 2 — Gegevens

- Vóór de keuze in tekst 2: ‘Kies eerst een notering. AIMM vult de gegevens dan zelf in; jij kiest alleen nog de
  aandelenklasse.’
- Na de keuze: ‘AIMM vulde deze gegevens in vanuit de leverancier.’ en een `dl.detail`:
  Naam · ISIN (‘{isin, mono} · {land}’) · Notering (‘{ticker, mono} · {beurs} ({MIC}) · {valuta} · koerseenheid
  {mono}’) · Leveranciersidentifier (‘EODHD {code, mono}, geldig vanaf {formatDate}’). Daaronder
  **Gegevens wijzigen** (`button.link`) dat de bestaande velden opent, voor één notering.
- Ontbreekt na het invullen een verplicht veld, dan geen samenvatting maar direct de velden.
- Blok met achtergrond `--elevated`: **Aandelenklasse** met **Gewoon** gekozen en ernaast in tekst 2: ‘Kies bij
  voorkeur het gewone aandeel op de thuisbeurs. Bij een certificaat rekent AIMM met de koers per certificaat; een
  omrekenverhouding kent AIMM nog niet.’
- Primaire knop **Aandeel aanmaken** rechts; de `card-note` blijft.

## Telefoon

Op 375 px blijft de tabel binnen de kaart: de beurscode mag afbreken, de kolom Laatste slot niet. De hint ‘Veeg opzij
voor de hele tabel.’ vervalt. Knoppen en samenvatting stapelen; de regel ‘Gekozen: …’ breekt af en **Andere notering kiezen** staat eronder.
