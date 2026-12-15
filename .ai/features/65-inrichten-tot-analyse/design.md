# Design inrichten tot en met de eerste analyse

Bij verschil wint de [spec](spec.md); [ui.md](../../../.claude/rules/ui.md) wint voor tokens en componenten. Dit
ontwerp volgt op [inrichten duidelijk](../.archive/54-inrichten-duidelijk/design.md); de rail en het taakblok blijven.

Canvas, rij "Inrichten tot en met de eerste analyse":
[stap 1](https://claude.ai/artifact/5gZoemjcD8w54wAckSPjqr#artboard-Inrichten-analyse-1-herkennen),
[stap 2](https://claude.ai/artifact/5gZoemjcD8w54wAckSPjqr#artboard-Inrichten-analyse-2-importeren),
[stap 3](https://claude.ai/artifact/5gZoemjcD8w54wAckSPjqr#artboard-Inrichten-analyse-3-opstellen)
([donker](https://claude.ai/artifact/5gZoemjcD8w54wAckSPjqr#artboard-Inrichten-analyse-3-opstellen-donker),
[telefoon](https://claude.ai/artifact/5gZoemjcD8w54wAckSPjqr#artboard-Telefoon-Inrichten-analyse),
[telefoon donker](https://claude.ai/artifact/5gZoemjcD8w54wAckSPjqr#artboard-Telefoon-Inrichten-analyse-donker)) en
[toestanden](https://claude.ai/artifact/5gZoemjcD8w54wAckSPjqr#artboard-Inrichten-analyse-toestanden).
Waarden op het canvas zijn voorbeelden.

## Kaart

De kop toont rechts "stap {n} van 3 · AIMM is bezig" of "· jij bent aan zet". Badges komen uit de bestaande lijst.

## Stap 1 en 2, AIMM bezig

- Onder de taaktitel: "Jij hoeft nu niets te doen. Laat deze pagina open tot de import klaar is." De browser start
  de onderdelen na elkaar.
- Stap 2 toont eerst wat bezig is met waarvoor het dient, dan "{n} onderdelen klaar" met hun namen, dan wat is
  overgeslagen met de reden ("geen Amerikaanse registratie" in plaats van "geen CIK").

## Stap 3

Twee groepen onder elkaar:

- **Waarop de analyse rust**: vier vakken (Laatste cijfers, Rente, Risicopremie, Bèta sector), op telefoon twee
  per rij. Per vak het label, de waarde in mono en groot, en daaronder datum en bron. Rechts **Bekijken** naar
  Bedrijfsdata. Een marktwaarde ouder dan haar grens krijgt één regel eronder met datum en
  grens. Stap 2 blijft dan `klaar`: de waarde is opgehaald, alleen oud.
- **Jouw keuze**: links **Horizon** met de bestaande waarschuwing bij 1 of 2 jaar; rechts de koopnorm met
  **Wijzigen** en "Bepaalt of het aandeel bij jou past, niet of het duur is." Daaronder de primaire knop
  **Eerste analyse opstellen** en de link **Alleen een snapshot maken**.

De koers staat niet in deze stap; de koerskaart toont hem al. Na de start neemt de bestaande voortgang het over.

## Toestanden

| Situatie | Wat de belegger leest | Hoofdknop |
|---|---|---|
| Meer ondernemingen gevonden | De bestaande kandidatentabel en "Geen van deze: verder zonder ESEF" | Bevestigen |
| Register niet bereikbaar | De bestaande melding; de import start na het herkennen | Opnieuw proberen |
| Geen ESEF-land | Het Europese register geldt hier niet; bron van de jaarcijfers | geen, stap 1 is klaar |
| Marktgegevens mislukt | De oorzaak en welke waarden ontbreken | Marktgegevens opnieuw proberen |
| Benodigde waarde ontbreekt | Begrip en boekjaar | Jaarverslag laten zoeken |
| Zoekrun bezig | Wat AIMM zoekt en sinds wanneer | geen |
| Zoekrun leverde niets | De agent probeert een onderbouwde aanname; lukt dat niet, dan geen oordeel | Eerste analyse opstellen |
| Openingscijfers verouderd | Welk kwartaal al bekend is; zonder die cijfers geen oordeel | Bedrijfsdata opnieuw importeren |
| Buiten de modelvorm | "AIMM kan dit bedrijf niet betrouwbaar waarderen." met de bestaande reden | geen primaire; **Toch opstellen, met deze beperking** |

Bij een gat opent **Toch verder** stap 3 met beide groepen. Zonder P0 in de rekenvaluta geldt
resultaat 4. Anders staat er "Je kunt verder. De kans is groot dat AIMM dan geen oordeel geeft."
