# Design inrichten duidelijk

Bij een verschil wint de [spec](spec.md); [ui.md](../../../../.claude/rules/ui.md) wint voor tokens, componenten en
tekst. Canvas: artboards
[Inrichten](https://claude.ai/artifact/5gZoemjcD8w54wAckSPjqr#artboard-Inrichten-duidelijk),
[toestanden](https://claude.ai/artifact/5gZoemjcD8w54wAckSPjqr#artboard-Inrichten-duidelijk-toestanden) en
[telefoon](https://claude.ai/artifact/5gZoemjcD8w54wAckSPjqr#artboard-Telefoon-Inrichten-duidelijk). Waarden op het
canvas zijn voorbeelden.

## Kaart

- **Kop**: "Inrichten" en rechts in tekst 2 "stap {n} van 4 · {korte staptitel}". Geen voortgangsbalk.
- **Rail**: per stap een cirkel van 28 px en een lijn van 2 px naar de volgende.
  - klaar: cirkel gevuld met `--ok`, wit vinkje (geen nummer), lijn eronder `--ok`; titel met badge `klaar` of
    `onvolledig`; één regel uitkomst in tekst 2.
  - actief: cirkel gevuld met `--brand` met het nummer; regel met achtergrond `--elevated`; titel met badge.
  - later: omlijnde cirkel met het nummer, titel in `--text-2` zonder vet, één korte regel ("Na stap 2").
- Het nummer staat ook voor schermlezers in de lijst (`ol`, `aria-current="step"` op de actieve stap); de cirkel is
  `aria-hidden`.

## Taakblok (actieve stap)

Omlijnd blok (`--border`, radius 8 px, `--surface`) onder de staptitel.

- **Statusregel** bovenaan, gewicht 500: wat er gebeurt, daaronder in tekst 2 wie aan zet is; rechts in tekst 2 het
  tijdstip als de API het levert (`formatTime`, anders `formatDateTime`). Tijdens werk van AIMM een draaiende cirkel
  van 16 px vooraan, stil bij `prefers-reduced-motion`; de regel is `role="status"`.
- **Stap 1, automatisch vaststellen**: "AIMM zoekt in het ESEF-register" · "Jij hoeft nu niets te doen." Daaronder
  een `dl` volgens resultaat 2, met ISIN in mono. De API levert geen zoektijdstip.
- **Stap 1, keuze nodig**: "Jij kiest", met het bestaande voorstel of de kandidatentabel en de bestaande knoppen.
- **Stap 1, zoeken mislukt**: badge `mislukt`, de bestaande `alert` met de oorzaak en daaronder het bestaande
  zoekformulier. Handmatig zoeken behoudt de bestaande zoek- en keuzetekst.
- **Stap 1, geblokkeerd**: badge `geblokkeerd` en de bestaande zin over de EODHD-identifier; geen taakblok.
- **Stap 2, import**: "AIMM importeert {klaar} van {totaal} onderdelen" · "Jij hoeft nu niets te doen.", rechts
  "gestart {tijd}" uit `startedAt`; daaronder per onderdeel naam en badge (`klaar`, `bezig`, `mislukt`) of "wacht" in
  tekst, in een raster van minstens 150 px per kolom. De bestaande melding over het importslot verhuist mee.
- **Stap 3, nu**: geen taakblok; de bestaande zin over het aantal waarden en rechts **Naar Bevestiging**.

## Klare stappen

- Stap 1: "{juridische naam} · LEI {code in mono}". Zonder ESEF: badge `onvolledig` en de bestaande tekst met
  "Toch zoeken in Gegevens".
- Stap 2: "Laatste import {formatDateTime} · Naar Bedrijfsdata". Met een mislukt onderdeel: badge `onvolledig`,
  "{onderdeel} mislukt: {fout}" en de bestaande knop "{onderdeel} opnieuw proberen".

## Overzicht tijdens het inrichten

- Voor Koers, Dividend en Dekking geldt [resultaat 4](spec.md#resultaat).
- Latere stap 2: "Start vanzelf na stap 1 · EODHD voor {ticker in mono} {beurs} en het ESEF-register." Zonder ESEF
  vervalt "en het ESEF-register".
- Voor Te doen en Activiteit geldt resultaat 3. Laatste notitie blijft zoals die is.

## Telefoon

Eén kolom: Inrichten eerst. Een primaire knop in een stap vult de tekstkolom onder de tekst; de `dl` in het taakblok
zet de term boven de waarde.
