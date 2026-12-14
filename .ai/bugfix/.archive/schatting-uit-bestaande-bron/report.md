# Schatting uit bestaande bron

**Status:** na opdracht `/merge-deploy` gemerged en uitgerold op `aimm-dev` (`c0aa032c`) op 14 december 2026; onafhankelijke review PASS op `cfc5b8d8`.

## Symptoom

De Diageo-ketenproef van 14 december 2026 wijst de schatting van minderheidsbelangen
per 30 juni 2026 af: de agent gebruikt de opgeslagen stand per 30 juni 2025
($ 2,09 mrd), motiveert gelijkblijven en noemt onzekerheid rond EABL. De controle
eist dezelfde bron- en doelperiode en behandelt de schatting daardoor als bronfeit.

## Resultaat

Controleer de bestaande brongegevens op hun eigen waarde, eenheid, valuta en periode.
Laat de analyseagent de overname naar de doelperiode motiveren. Bewaar bronperiode,
doelperiode en motivering herkenbaar als schatting in analyse en rapport. Gebruik
de bestaande bewijs- en aannameopslag; geen nieuwe controlelaag of bronophaling.
Begin met deze overname van een bestaande waarde; geen rekenexpressietaal toevoegen.

## Acceptatie

Een vaste analyseproef met de Diageo-bronstand uit 2025 laat de gemotiveerde
schatting voor 2026 meetellen. Na teruglezen blijven bronperiode, schatting en
motivering zichtbaar in analyse en rapportgegevens. Een verzonnen bronwaarde blijft
ongeldig. Bestaande snapshotfeiten blijven ongewijzigd. Geen test tegen aimm-dev.

## Herstel en bewijs

De bestaande snapshotroute controleert nog steeds de aangewezen waarde, eenheid en
valuta. De bron hoeft niet uit de doelperiode te komen. Het bewijs bewaart nu ook
de feitelijke bronwaarde en bronperiode/-datum naast het bestaande doel. De agent
motiveert de exacte overname en de onzekerheid in het bestaande veld `reden`.
Analyse en rapport gebruiken dezelfde bestaande invoerverantwoording, nu met beide
datums. Het oorspronkelijke snapshot blijft ongewijzigd.

De broncontrole buiten de analyse bevestigt **USD 2.088 miljoen per 30 juni 2025**,
Diageo Annual Report 2025, gedrukte pagina 150, geconsolideerde balans, regel
Non-controlling interests. De eerdere proeftekst rondde dit af tot $ 2,09 mrd.
[Primaire bron](https://www.diageo.com/~/media/Files/D/Diageo-V2/Diageo-Corp/investors/results-reports-and-events/annual-reports/2025/annual-report-2025.pdf#page=77).
De wijziging haalt tijdens analyseren geen bronnen op.

Op broncommit `cfc5b8d8` slagen laag 1 (439 geselecteerde unitgevallen) en alle 130
integratiegevallen uit de selectie van `scripts/verify-select.sh main`.
Logs: `artifacts/diageo-laag1-definitief.log` en `artifacts/diageo-integratie.log`.
De acht gerichte brongevallen slagen eveneens (`artifacts/diageo-na.log`).

De vaste Diageo-regressie gebruikt dit exacte brongetal met de bestaande synthetische
rapportproef. Dit is geen herhaling van de volledige live-analyse. De proef bewaart
USD 2.088.000.000 als aanname voor 30 juni 2026, met bron per 30 juni 2025 en de
motivering over gelijkblijven en EABL. Een afwijkend brongetal wordt geweigerd.
De PDF is handmatig gemaakt uit dezelfde proef; `pdftotext` toont beide datums en de
motivering in de volledige rapportnoot. Voorbeeld: `artifacts/diageo-schatting.pdf`;
uitleesbewijs: `artifacts/diageo-schatting.txt`.

Deze kleine reparatie dekt de gemotiveerde exacte overname uit een ander jaar.
Vrije berekeningen met meerdere brongetallen vallen buiten deze wijziging. De
bestaande controle op documentcellen is ongewijzigd. Geen nieuwe controlelaag.

Releasebewijs: `artifacts/release-20261214T164953Z.log`, exit 0. De bouwlogs en
proef-PDF zijn bewaard in `artifacts/schatting-491/` in de hoofdwerkboom.
