# Rapport weigert geldige aanbevelingen en lange effectnamen

**Status:** opgelost in `5694e21` (27 november 2026)
**Vastgelegd:** 26 november 2026 (verzoek Erwin: rapport van de nieuwe Ahold-run)
**Herkomst:** Ahold-run `519e64a2` met aanbeveling `d1f8f78d` op aimm-dev; rapport alleen-lezend gegenereerd in de
API-container, varianten alleen in het geheugen.
**Git-basis bij onderzoek:** `8804ff8b8141bcc77ceed67102cf3e0b27e849d0`
**Spec:** [R2-rapport](../../../features/.archive/r2-rapport/spec.md), vijf pagina’s met herleidbare onderbouwing.

## Symptoom

De aanbeveling voor ‘Koninklijke Ahold Delhaize NV’ werd zonder fout vastgelegd. Bij het genereren van het rapport
liepen de onderzochte varianten op drie plaatsen vast.

1. ‘Pagina 3: tekst te lang’ bij een risicotekst van 210 tekens met één bron.
2. ‘Het bedrijf: oordeelkop en duiding overlappen de inhoud’ bij een kwaliteitsoordeel van 60 tekens. Een variant
   met een oordeel van één woord paste.
3. ‘Verantwoording: tekst te lang’ bij ‘M · Koninklijke Ahold Delhaize NV’, welke aanbeveling ook.

Met de naam ‘Ahold Delhaize’ en vier onderbouwingen van hooguit 45 tekens komt er wel een PDF.

## Oorzaak

Vastleggen staat per onderbouwingsveld 300 tekens toe (`ONDERBOUWING_MAX_LENGTH`), maar het rapport heeft daar geen
ruimte voor:

1. `backend/src/aimm/report/valuation.py` (regel 128): risico en kans krijgen met de bronvermelding hooguit drie regels
   van 246 pt bij 9 pt.
2. `backend/src/aimm/report/company.py` (regel 98): het kwaliteitsoordeel is de kop (19,5 pt vet, twee regels). Bij
   twee regels houdt de vaste duiding uit `rapport_schema.py` (regel 1168, met twee `[ontbreekt: …]`) één regel over,
   terwijl ze er twee nodig heeft.
3. `backend/src/aimm/report/audit.py` (regel 142): het label van de aandeelrij is één regel van 130 pt vet. De
   volledige effectnaam past daar niet in.

Dezelfde invoer staat op meer plaatsen. Op de voorpagina deelt de effectnaam een kopregel met de ticker en staan
kans en risico elk in een vak met vaste hoogte (`cover.py`, `_header` en `_event`). Op pagina 2 deelt de naam
de kopregel met het advies en de datumaanduiding (`price_quality.py`, `draw`). Ook pagina 3 en 4 hebben een vaste
hoogte voor de naam. Op pagina 5 delen de vier oordelen, hun vindplaatsen en de begrippenlijst de ruimte boven de
voettekst. Deze grenzen tellen mee bij de proef met de langste invoer.

## Gewenst gedrag

- Bij een verder rapporteerbare run passen een effectnaam tot en met 80 tekens en één tot vier ingevulde
  onderbouwingsvelden van elk 1 tot en met 300 tekens tegelijk op de vijf bestaande pagina’s. Dit geldt bij één
  bronmarkering per ingevuld veld en vindplaatsen die op de bronnenpagina passen. Ook de bestaande R2-proef
  met twee vindplaatsen bij één risico blijft een volledig rapport geven. Securities staat namen tot 200 tekens toe;
  een langere naam die niet past, geeft HTTP 409 met de paginanaam uit `ReportError`.
- Elke bestaande weergave toont de volledige naam of veldtekst met de bijbehorende bronmarkeringen. De tekst mag
  over regels lopen. Naam, onderbouwing en bijbehorende markeringen blijven na schaling in de uiteindelijke PDF
  minimaal 7,5 pt, binnen het afdrukgebied en vrij van overlap. Let op de voorpagina: die schaalt met
  `A4[0] / 900` (`cover.py`, regel 257), en kans en risico staan in `_event` op 11 in paginamaat, effectief
  7,3 pt. Die tekst gaat naar minimaal 11,4 in paginamaat; het vak groeit mee.
- Vastleggen behoudt zijn bestaande tekstgrenzen en accepteert meerdere bronnen per veld. De renderer gebruikt de
  opgeslagen aanbeveling ongewijzigd. Extra bronnen worden volledig weergegeven zolang ze passen. Als de
  bronvermeldingen of overige inhoud overlopen, geeft de download HTTP 409 met de paginanaam uit `ReportError`.

## Reproduceerbare proefinvoer

Gebruik de v5-proefrun, de publicatie en de upload uit het bestaande R2-acceptatiescript. Alle onderstaande
teksten zijn synthetisch. Herhaal de zin uit de tabel met telkens een spatie ertussen. Neem de eerste
`n - 1` tekens en voeg een punt toe om een veld van precies `n` tekens te krijgen.

| Veld | Zin | Vindplaats | Lengte in de Ahold-proef |
| --- | --- | --- | ---: |
| Kwaliteitsoordeel | De winkelomzet ondersteunt het oordeel over de marge | Upload, passage 1 | 183 |
| Risico | De winkelmarges komen onder druk door hogere inkoopprijzen | Publicatie, passage 1 | 210 |
| Kans | Een hogere winkelomzet geeft ruimte voor herstel | Upload, passage 2 | 189 |
| Volgmoment | Volg de ontwikkeling van de winkelmarge bij de jaarcijfers | Publicatie, passage 1 | 186 |

De Ahold-proef gebruikt de effectnaam `Koninklijke Ahold Delhaize NV`. De grensproef gebruikt dezelfde zinnen
met `n = 300` voor elk veld en de effectnaam
`Koninklijke Proefmaatschappij voor Voedingsmiddelen en Supermarkten Nederland NV` (80 tekens).
Vul hiervoor het veld `name` van het aandeel in. De rapportkoppen en de aandeelrij lezen dat veld.

## Acceptatie

- Beide gecombineerde proeven geven een PDF van vijf pagina’s; met de huidige code weigert de Ahold-proef.
- Vergelijk in beide gecombineerde proeven de uitgelezen tekst per pagina met de proefinvoer. Normaliseer
  witruimte bij regelafbrekingen. Controleer de volledige effectnaam in alle vijf koppen én in de aandeelrij op
  pagina 5. Controleer kans en risico op pagina 1 en 3, het kwaliteitsoordeel op pagina 4 en alle vier velden op
  pagina 5. Volg per veld de markering naar het juiste document en de juiste passage op pagina 5.
- Controleer in de grensproef de effectieve lettergrootte van de betrokken tekst in de PDF en hergebruik de
  bestaande R2-controles op overlap en afdrukgebied. De bestaande R2-proef met twee bronmarkeringen bij één
  risico slaagt. De bestaande proef met een te lange vindplaats geeft 409 met ‘Verantwoording’.
- `sh scripts/check.sh` slaagt.

`sh scripts/verify-ahold-keten-live.sh --acceptatie` uitbreiden zodat het in de acceptatieomgeving beide
gecombineerde proeven voorbereidt, de PDF’s via de rapportdownload ophaalt en hun paginatekst controleert.
De grensproef draait eerst; daarna krijgt het aandeel de naam ‘Koninklijke Ahold Delhaize NV’ en blijft de
Ahold-proef klaarstaan. Latere opdrachten op dit script, zoals nieuwe-analyse, treffen die naam aan. Erwin opent
de gemelde run-URL, klikt op **Rapport** en kan de volledige naam, de vier onderbouwingen en hun vindplaatsen lezen.

## Buiten deze opdracht

These, tegenbewijs en dragende aannames (vastleggen tot 2.000 tekens) en verdere lay-out van het rapport.

## Reparatie

De vaste teksthoogtes hielden geen rekening met het aantal regels na afbreken. Daardoor liepen
de effectnaam, de oordelen of hun bronmarkeringen uit hun vak. Op de voorpagina kwam 11 pt
door de paginaschaling bovendien uit op circa 7,3 pt.

De vijf PDF-pagina’s geven de naam en de onderbouwingen ruimte om over regels te lopen.
Aangrenzende onderdelen schuiven mee waar dat nodig is. Op de voorpagina staan kans en risico
op 11,4 pt vóór schaling (circa 7,54 pt in de PDF). De opgeslagen teksten en bronnen blijven
de invoer van de renderer. In het bestaande Ahold-script volgen na de tweebronnenproef de
grensproef en daarna de Ahold-proef. Het script haalt beide PDF’s op via de rapportdownload,
toetst de paginatekst en laat de Ahold-naam en -aanbeveling op de gemelde run staan.

- De gerichte rapportproeven in Docker slaagden (31 tests). Via HTTP leverden de twee
  gecombineerde proeven elk vijf pagina’s met de volledige naam, de vier velden en
  bronmarkeringen die naar de juiste documenten en passages verwijzen. De bestaande R2-proef
  met twee markeringen slaagde. Een te lange vindplaats gaf 409 met ‘Verantwoording’ en een
  niet-passende naam van 200 tekens gaf 409 met ‘Voorpagina’.
- De bestaande R2-controles vonden in beide PDF’s geen overlap of tekst buiten het afdrukgebied.
  Poppler bevestigde in de grensproef minstens 7,5 pt voor de naam, velden en bronmarkeringen
  op alle betrokken pagina’s. Ook één en vier velden van 300 brede tekens pasten.
- Shellsyntax, Ruff-formatcontrole en -lint voor de rapportmodule, mypy, de 15 importcontracten
  en `git diff --check` slaagden.

### R1-F3

Op pagina 2 voegde een globale tekstvervanging ook bij ‘advies ’ en ‘ (p.1)’ in de
effectnaam opmaaktags toe. Bij ‘Financieel advies Groep NV’ bleef daardoor een
`<font>`-tag open en stopte ReportLab, waardoor de PDF met de volledige naam uitbleef.
De renderer splitst de kop nu bij het laatste ‘ · advies ’. Eerdere treffers blijven
gewone tekst. De bestaande opmaak geldt voor het advies en de afsluitende paginaverwijzing.

- De bestaande vijfpaginatest met ‘Financieel advies Groep NV’ gaf vóór de wijziging
  de parsefout. Na de reparatie slaagden alle 30 tests in `tests/test_rapport.py`.
- Poppler las bij de gemelde naam, de Ahold- en grensproef en een tweede naam van
  80 tekens met ‘ · advies ’, ‘(p.1)’ en ‘&’ alle vijf koppen en de aandeelrij volledig uit.
  Het advies en de paginaverwijzing stonden in alle vier PDF’s op pagina 2 binnen het
  afdrukgebied en zonder overlap. De getoetste veldteksten en bronmarkeringen verwezen
  naar de verwachte documenten en passages, ook bij het risico met twee bronnen.
  Een niet-passende naam van 200 tekens gaf een `ReportError` met ‘Voorpagina’.
- Ruff-formatcontrole en -lint voor beide gewijzigde Python-bestanden en
  `git diff --check` slaagden.
