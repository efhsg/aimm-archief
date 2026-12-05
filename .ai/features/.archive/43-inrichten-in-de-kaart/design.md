# Design inrichten in de kaart

Bij een verschil wint de [spec](spec.md); [ui.md](../../../../.claude/rules/ui.md) wint voor tokens, componenten en
tekst. Canvas: [dossier na aanmaken, klikbaar](https://claude.ai/artifact/43cjhGPasWzCizNYyb5eNt#artboard-Main),
[andere kandidaat kiezen](https://claude.ai/artifact/43cjhGPasWzCizNYyb5eNt#artboard-Kiezen),
[register niet bereikbaar](https://claude.ai/artifact/43cjhGPasWzCizNYyb5eNt#artboard-Onbereikbaar),
[importonderdeel mislukt](https://claude.ai/artifact/43cjhGPasWzCizNYyb5eNt#artboard-ImportFout) en
[telefoon](https://claude.ai/artifact/43cjhGPasWzCizNYyb5eNt#artboard-TelefoonVoorstel). De schermen zonder ESEF
en zonder ISIN op het canvas tonen **Verder zonder ESEF**; dat valt buiten deze opdracht. Daar blijft de bestaande
melding staan. De indeling van het overzicht blijft; alleen de kaart Inrichten verandert.

## Stap 1 — Rapportage-identiteit bevestigen

- Staptitel **Rapportage-identiteit bevestigen**, badge `nu` zolang de stap aan de beurt is.
- Begintekst: ‘Zoek bij het register welke onderneming de jaarverslagen van dit aandeel publiceert. Zoeken slaat
  niets op.’ en in tekst 2 ‘AIMM zoekt met naam en ISIN en stelt een onderneming voor; jij bevestigt.’ Primaire
  knop **Zoeken bij het register**. Tijdens zoeken de bestaande statusregel.
- Voorstel: ‘AIMM vond bij het register één onderneming die bij dit aandeel past.’ en in tekst 2 ‘Hiermee kies je
  wiens jaarverslagen de cijfers leveren. Een verkeerde keuze geeft cijfers van een andere onderneming.’ Daaronder
  in een omlijst blok een `dl.detail`: Juridische naam (vet) · LEI (mono) · Land (naam via `Intl.DisplayNames`) ·
  Waarom deze (‘Gekoppeld aan ISIN {isin, mono} · rapportages aanwezig · actieve registratie’; alleen de delen die
  waar zijn; bij een niet-actieve registratie de bestaande waarschuwing) · Koppelen aan (‘{ticker, mono} ·
  {beurs}’). Primaire knop **Bevestigen**, tekstknop **Andere kandidaat kiezen**.
- Kandidatentabel in een `table-box`, als `fieldset` met legend ‘{n} kandidaten. Kies de onderneming die de
  jaarverslagen van dit aandeel publiceert; een verkeerde keuze geeft cijfers van een andere onderneming.’ Kolommen
  **Kies** (rondje, 44 px) · **Onderneming** (naam; in tekst 2 ‘LEI {mono} · {land}’) · **Controle** (‘Gekoppeld aan
  de ISIN’ of ‘Niet aan de ISIN gekoppeld’; in tekst 2 ‘Rapportages aanwezig’ of ‘Geen rapportages’). Daaronder de
  bestaande doelnotering, **Bevestigen** en, als er een voorstel was, **Terug naar het voorstel**. Zoekveld ‘Naam
  van de onderneming’ met **Zoeken** boven de tabel. De hint ‘Veeg opzij voor de hele tabel.’ vervalt.
- Fout bij zoeken: de bestaande melding als `alert` in de stap; **Zoeken bij het register** blijft staan.
- Klaar: in tekst 2 ‘{juridische naam} · LEI {mono} · op {ticker mono} {beurs}’ met badge `klaar`.

## Stap 2 — Bedrijfsdata importeren

- Vóór stap 1 klaar is: ‘Start vanzelf na stap 1.’
- Aan de beurt zonder lopende import en met een ontbrekende poging: de bestaande nu-tekst en de primaire knop
  **Bedrijfsdata importeren**.
- Tijdens de import: `role="status"` ‘AIMM haalt de bedrijfsdata op ({n} van {m} klaar).’ en een raster van de
  vijf onderdelen die tellen (zonder Marktgegevens) (minimaal 170 px per kolom) met per onderdeel de naam en `klaar` (ok), `bezig` (info), `mislukt` (err)
  of de gewone tekst ‘wacht’. Badge van de stap: `bezig`.
- Klaar: in tekst 2 ‘Laatste import {formatDateTime} · Naar Bedrijfsdata’, badge `klaar`.
- Met een mislukt onderdeel: badge `onvolledig` (warn), `alert` ‘{onderdeel} mislukt: {fout uit de API}. De andere
  onderdelen zijn opgeslagen; je kunt verder zonder {onderdeel}.’, de regel Laatste import en een secundaire knop
  **{onderdeel} opnieuw proberen**.

## Stap 3 en 4

Zoals nu.

## Telefoon

`dl.detail` stapelt term en waarde. Primaire knoppen vullen de tekstkolom, zoals `.setup-steps` nu doet. De
kandidatentabel past met drie kolommen op 375 px zonder horizontaal schuiven.
