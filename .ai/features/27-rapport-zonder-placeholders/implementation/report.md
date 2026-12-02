# Bouwverslag — Herstel proefketen voor rekenversie 10

Deze stap wijzigt alleen de bestaande proefketen in
`scripts/verify-ahold-keten-live.sh` en dit verslag. De rekenkern, rapportcode en
bronselectie zijn niet gewijzigd. De eerdere PDF-herstelacties R1-F1 t/m R1-F4 blijven behouden.

## Gewijzigde controles

| Onderdeel | Herstel en bewijs |
|---|---|
| Versie van nieuwe analyses | Nieuw gemaakte runs worden exact aan rekenversie 10 getoetst, ook in de aansluitende raster-, broncontrole-, profiel-, nieuwe-analyse- en voorpaginaproeven. Een opnieuw gemaakte afgeleide van een oude run krijgt eveneens verwachting 10. De expliciete historische proefinvoer en verwachtingen voor v2, v4 en v6 zijn behouden. |
| Tesco-voorbehoud | De gevoeligheid verwacht nu KOPEN met status `bruikbaar` en de financieringsreden als toelichting. Haar IRR moet exact gelijk blijven aan die van de centrale run. De uitgevoerde proef toont IRR `0.210026239513535650761803407980472` en KOPEN met het Tesco-voorbehoud. De hogere koopnorm blijft HOUDEN. |
| Uitkeringsbedragen | De bestaande formule, tolerantie, uitgifte van 75, periode en grondslag zijn ongewijzigd. De uitgevoerde controle geeft netto uitkeringsrendement `0.06355632671422145106355632671422145`, op het scherm 6,36%. |
| Lege kasbrug | Een kasbrug zonder rijen wordt getoetst aan de korte ontbreekreden, zonder lege eenheids- of tabelkop. Voor een gevulde kasbrug blijven definitie, status, redenen, schaal en alle bedragen gecontroleerd. De kasbuffercontroles zijn behouden. |
| Vaste proefvariant | De gewijzigde verkoopaanname krijgt een expliciete variantreden. Daarmee voldoet de proefinvoer aan de bestaande validatie; die validatie is niet versoepeld. De variantroute slaat de vaste Ahold-run op en de bestaande logfunctie schrijft haar runlink. |

## Uitvoering in de aparte omgeving

Uitgevoerd op bronversie `a03d340`, met een schone werkboom:

```sh
PROMPTMANAGER_TASK_PATH=.ai/features/27-rapport-zonder-placeholders \
  sh .promptmanager/acceptance-start.sh pm36-wt308-bb0f45
```

De hook voert het geplande `sh scripts/verify-ahold-keten-live.sh --acceptatie` uit.
De uiteindelijke uitvoering geeft **exit 0**. De basisimport komt uit de bestaande
momentopname; de geselecteerde stappen duren samen 225,6 seconden, het script 259,4 seconden.
De uitkerings-, R2-rapport-, kasblokken- en beide tekstruimteproeven zijn uitgevoerd,
inclusief de grensproef met lange bedrijfsnaam en onderbouwingsvelden van 300 tekens.

De proef gebruikt uitsluitend het eigen project `pm36-wt308-bb0f45`. De werkinstantie
`aimm-dev` is niet gebruikt. De leverancierstoegang is na het terugzetten van de basis gesloten.

De opgeslagen proefrun heeft acht voorbehouden, geen verkoopmultiple, geen historische
kasbasis, geen aanbeveling en geen aanbevelingsopdracht. Haar gelogde link is:

[Rapport zonder placeholders, run 7d70be89](http://pm36-wt308-bb0f45.localhost:8505/aandelen/01e60063-3113-4859-927b-fc5eacd05e50#analyse/7d70be89-266d-4151-acd2-c7eefbc96578).

Deze link staat in `artifacts/acceptatie/verify-ahold-keten-live.log`.

De eerste uitvoering kwam voorbij de herstelde v10- en Tesco-controles en stopte bij de
verouderde verwachting voor een lege kasbrug. Na dat herstel kwam de tweede uitvoering
bij de ontbrekende variantreden. Een gerichte proef op de opgeslagen ouderrun bewees
vervolgens dat de invoer met reden via de bestaande variantroute wordt opgeslagen.
De volledige geselecteerde keten is daarna opnieuw uitgevoerd en bereikte de gelogde runlink.

## Rapport maken en pagina's 1–6

Chromium heeft precies de gelogde link geopend, ontgrendeld en **Rapport maken** gekozen.
De download geeft **HTTP 200**, bestandsnaam `rapport-analyse-10.pdf`, grootte 113.574 bytes.
De zes pagina's zijn als tekst uitgelezen; p. 4 en p. 6 zijn ook als afbeelding bekeken.

| Pagina | Waarneming |
|---|---|
| 1 | Kwaliteit, Kans en Risico tonen ‘Nog geen oordeel’ met de reden. Het ontbrekende maatstafvak toont één zin; uitkeringen en scenario's volgen op de ingekorte inhoud. |
| 2 | De ontbrekende kasreeks en verkoopmaatstaf krijgen een reden. ‘Wat moet je volgen?’ staat direct onder de korte maatstafmelding; de bestaande modeldrempels en gevoeligheden zijn zichtbaar. |
| 3 | Het waarderingsvak toont de korte maatstafmelding; de bewijskaart staat er direct onder. Geen groot leeg curvevak. |
| 4 | Titel ‘Het bedrijf’. Kasbrugtoets en kasbuffer hebben beide hoogte **134,92 pt**, tegenover de eerdere vaste 196 pt. De kasbrug bevat de ontbreekreden; de vijf kasbufferrijen blijven zichtbaar. |
| 5 | **Alle acht voorbehouden staan volledig op dezelfde pagina**, samen met de bronnen en begrippen. Geen voorbehoud wordt vervangen door een ellips of melding over ruimtegebrek. |
| 6 | ‘Modelzone dan’ staat binnen x=499–549 pt. De onderkant is y=261,17 pt, boven de eerste scheidingslijn op y=266 pt. Geen overlap. |

Nergens in de gedownloade PDF staat `[ontbreekt`. Een tweede rendering vanuit dezelfde
opgeslagen run geeft identieke PDF-bytes. PDF-SHA-256:
`00c807e789aa742a03ffd2f50b9eb3aff8195f3a6d041c0f3461f9966a21b582`.

## Analyse blijft gelijk

Het volledige API-antwoord van de analyse is vóór en na **Rapport maken** gelijk.
De browser doet bij deze handeling geen POST, PUT, PATCH of DELETE.

Ook de volledige opgeslagen run — inclusief aannames, opgeloste invoer, uitvoer en
metadata — heeft vóór en na het rapporteren dezelfde SHA-256:
`95360d887e8b1ee19f1657eab44d402358e349d466aa19066b3382d538f9e93c`.
De aanbeveling en aanbevelingsopdracht blijven afwezig.

## Controles en bestanden

Alle onderstaande bewijsbestanden staan onder
`artifacts/27-rapport-zonder-placeholders/keten-herstel/`.

| Controle | Resultaat en bewijs |
|---|---|
| Geplande ketenproef via hook | Exit 0; `acceptance-hook-3.log` en `artifacts/acceptatie/verify-ahold-keten-live.log`. Het eigen gedetailleerde scriptlog is `artifacts/verify-ahold-keten-live-20261202T191156Z.log`. |
| Eerdere stoppunten | Hook exit 3; `acceptance-hook.log` en `acceptance-hook-2.log`. De fouten en hun herstel staan hierboven. |
| Gerichte variantproef | Exit 0; `variantproef.log`. |
| Echte browserknop | `docker compose --profile tools run --rm -T --no-deps ... e2e node --input-type=module -`: exit 0; `rapport-browser.mjs` en `browser-download.log`. |
| PDF-tekst en geometrie | `python3 artifacts/27-rapport-zonder-placeholders/keten-herstel/pdf-controle.py`: exit 0; `pdf-controle.log`. Bronbestanden: `rapport-browser.pdf`, `rapport-layout.txt`, `rapport-raw.txt`, `rapport-bbox.html`, `pagina-4.png`, `pagina-6.png`. |
| Gelijke kasblokken en tweede rendering | Exit 0; `kaartmaten.py` en `kaartmaten.log`. De gemeten kaartmaten horen bij een rendering met dezelfde PDF-hash als de browserdownload. |
| Opgeslagen run vergelijken | Exit 0; `run-integriteit.py`, `run-voor.log` en `run-na.log`. De twee logs zijn gelijk. |
| Scriptsyntax en behouden controles | `sh -n scripts/verify-ahold-keten-live.sh`: exit 0. De 30 Python-heredocs parsen; uitkeringsbedragen en expliciete historische proeven zijn tegen de vorige scriptversie vergeleken: `scriptcontroles.log`. |
| Diff en bevroren dossier | `git diff --check`: exit 0. Spec en design behouden hun bevroren SHA-256. |

De volledige `sh scripts/check.sh` en integratiesuite zijn in deze stap niet uitgevoerd;
die blijven conform de opdracht aan de server. Deze ronde heeft de gerichte geplande
proefketen en de browserhandeling uitgevoerd. Er zijn geen productcode, testsuites,
beveiligingen of validaties aangepast.
