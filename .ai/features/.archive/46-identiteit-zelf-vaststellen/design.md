# Design identiteit zelf vaststellen

Bij een verschil wint de [spec](spec.md); [ui.md](../../../../.claude/rules/ui.md) wint voor tokens, componenten en
tekst. Canvas "Dossier inrichten – herontwerp", versie 10:
[Nieuw aandeel](https://claude.ai/artifact/43cjhGPasWzCizNYyb5eNt#artboard-NieuwAandeel),
[dossier na aanmaken, klikbaar](https://claude.ai/artifact/43cjhGPasWzCizNYyb5eNt#artboard-Main),
[keuze nodig](https://claude.ai/artifact/43cjhGPasWzCizNYyb5eNt#artboard-Kiezen),
[zonder ESEF buiten de EU](https://claude.ai/artifact/43cjhGPasWzCizNYyb5eNt#artboard-ZonderEsef),
[zonder ESEF met EU-ISIN](https://claude.ai/artifact/43cjhGPasWzCizNYyb5eNt#artboard-ZonderEsefEu) en
[later geopend](https://claude.ai/artifact/43cjhGPasWzCizNYyb5eNt#artboard-LaterGeopend). Te doen toont bij een lege
lijst de bestaande tekst, niet ‘Niets buiten Inrichten.’ van het canvas.

## Nieuw aandeel

- Kaartkop **Notering kiezen** zonder stapnummer; de kaart Gegevens verschijnt alleen na **Gegevens wijzigen**,
  **Gegevens zelf invullen** of bij een ontbrekend verplicht veld, en houdt dan haar huidige inhoud.
- Onder het zoekveld in tekst 2: ‘AIMM zoekt bij EODHD. De notering die je kiest, bepaalt de koersen.’
- De legend van de keuzetabel eindigt met ‘Kies bij voorkeur de primaire notering.’ De tabel blijft zoals in spec 42.
- Onder de tabel: primaire knop **Aandeel aanmaken**, tekstknop **Gegevens wijzigen** en in tekst 2 ‘Als gewoon
  aandeel, met {ticker, mono} op {beurs}.’ Zonder keuze: de bestaande `alert` ‘Kies eerst een notering.’ Stap 1 klapt
  niet in. Tijdens het opslaan de bestaande statusregel.
- `card-note`: ‘Na het aanmaken zoekt AIMM met naam en ISIN zelf de onderneming die de jaarverslagen publiceert, en
  start de import.’

## Inrichten, stap 1

- Tijdens het vaststellen: `role="status"` ‘AIMM zoekt met naam en ISIN welke onderneming de jaarverslagen
  publiceert…’ en zolang de stap open is in tekst 2: ‘AIMM legt dit zelf vast als naam en ISIN het antwoord geven;
  anders kies jij.’ Badge `nu`.
- Later geopend en nog open: dezelfde tekst 2 en de primaire knop **Zoeken bij het register**.
- `choice`: badge `keuze nodig`, de tekst 2-regel, de `notices` als gewone tekst, dan het bestaande zoekveld op naam
  en de kandidatentabel met **Bevestigen** (spec 43); naast **Bevestigen** de nieuwe tekstknop **Geen van deze:
  verder zonder ESEF**.
- Register niet bereikbaar (503): de bestaande melding als `alert`, in tekst 2 ‘Stap 2 wacht tot de
  rapportage-identiteit bevestigd is.’ en de nieuwe knoppen **Opnieuw proberen** (primair) en **Zoeken op naam**
  (tekstknop, opent het bestaande zoekveld).
- Klaar met identiteit: tekst 2 ‘{juridische naam} · LEI {mono} · op {ticker mono} {beurs}’, badge `klaar`. Zonder
  opgeslagen juridische naam: zoals nu.
- Klaar zonder ESEF, ISIN buiten de EU en de EER: badge `klaar`, tekst 2 ‘Zonder ESEF: AIMM gebruikt geen
  jaarverslagen uit het ESEF-register; ESEF geldt alleen voor noteringen in de EU en de EER. De jaarcijfers komen
  uit de fundamentals van EODHD.’ en de link **Toch zoeken in Gegevens**.
- Klaar zonder ESEF, ISIN uit de EU of de EER (EU27, IS, LI, NO): badge `onvolledig`, gewone tekst ‘Zonder ESEF:
  ongebruikelijk voor een ISIN uit de EU.’ en in tekst 2 ‘De jaarcijfers komen nu alleen uit de fundamentals van
  EODHD.’ met dezelfde link.
- Deze teksten gelden ook na **Geen van deze: verder zonder ESEF**; de teksten op het canvas wijken hier af.

## Inrichten, stap 2

- Tot de stap klaar is, in tekst 2: ‘Koersen, dividenden, splitsingen en fundamentals komen van EODHD, voor de
  notering {ticker mono} {beurs}.’ en, zonder "zonder ESEF", ‘Jaarverslagen komen uit het ESEF-register, voor de
  onderneming uit stap 1.’
- Zonder ESEF staat ESEF niet in de voortgang en telt het niet mee. Verder zoals spec 43.

## Telefoon

Zoals spec 42 en 43: knoppen stapelen, de tekstknop staat onder **Aandeel aanmaken**.
