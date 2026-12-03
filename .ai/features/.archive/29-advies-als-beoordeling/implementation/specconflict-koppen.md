# Specconflict — kans- en risicokoppen buiten pagina 1

## Afhandeling met de gewijzigde spec

De huidige spec (`580ec122ea81680b3e62ccf6cb1255356a1054469532b4decd7265a84269413c`)
staat de gerichte opmaakcorrectie in `backend/src/aimm/report/cover.py` toe. Deze bouwstap
verwijdert de onbegrensde kaarthoogte op basis van de ontbreekreden; de reden had al een
begrensd tekstvak. Met de bewaarde voorpagina-invoer van #5114 zijn de kwaliteitsduiding
en beide koppen na de correctie zichtbaar, zonder overlap met andere inhoud of voettekst.
Een gebruikelijke prijskaart levert vóór en na de correctie identieke PDF-bytes op.
Zie het [bouwverslag](report.md) en `artifacts/29-advies-als-beoordeling/r6/`.
De onderstaande beschrijving bewaart de eerdere oorzaak en toenmalige scopegrens;
die scopegrens is met de huidige spec voor deze specifieke correctie opgeheven.

## Eerder vastgesteld conflict

Resultaat 4 vraagt zichtbare kans- en risicokoppen op pagina 1. De beschermde invarianten
houden rapport en rapportindeling gelijk. De proefgegevens tonen een opmaakprobleem dat
binnen uitsluitend de adviesvraag niet opgelost kan worden.

## Bewijs uit de opgeslagen proefrun

Run `0bbc2cf0-7f08-4735-881b-58d091ca4b0a`, Ahold-proef #5114:

| Stap | Waarneming |
|---|---|
| Ruwe kans | Begint met `Herstelruimte: `, geldige kop van 13 tekens |
| Ruw risico | Begint met `Zwaarte: `, geldige kop van 7 tekens |
| `rapport_schema.py:730`, `_kop` | Selecteert de tekst vóór `: `; beide koppen voldoen |
| `cover.judgments` | `KANS · O` heeft `text=Herstelruimte`; `RISICO · O` heeft `text=Zwaarte` |
| Visuele pagina 1 | Kwaliteitskop zichtbaar; onderaan alleen randen van de oordeelvakken, zonder kans-/risicokoppen |
| Tekstextractie pagina 1 | `Herstelruimte` en `Zwaarte` ontbreken; ze staan wel op pagina 3 en 5 |

De PDF is via de ongewijzigde rapportleesroute van de draaiende proefimage opgehaald,
zonder nieuwe LLM-beurt of gewijzigde gegevens. Bewijs staat onder
`artifacts/29-advies-als-beoordeling/r5/`: `advies-en-cover.json`, `rapport-5114.pdf`,
`rapport-5114-p1.png`, `rapport-5114.txt` en `plaatsing-koppen.json`.

## Oorzaak in de beschermde rapportcode

`cover._price_card` (`backend/src/aimm/report/cover.py:655`) vergroot de kaart bij een
ontbrekend totaaluitkeringsrendement op basis van de gemeten hoogte van de reden.
De hoogte wordt hier 536,8 eenheden. In `cover.draw` (vanaf regel 274) wordt de canvas
voor `_judgments` verschoven met
`min(300 - price_height, 560 - quality_height - switch_height)`, hier −236,8.

`cover._judgments` (`cover.py:1226`) tekent de vakken op vaste lokale posities:

| Onderdeel | Effectieve positie vanaf bovenkant |
|---|---|
| Bovenrand vak | 1266,8 |
| Label | 1274,8 |
| Kop | 1292,8 |
| Hoogte pagina | 1273 |

Daarmee staan labels en koppen buiten de pagina, ondanks geldige en korte advieskoppen.
De verplaatsing ontstaat uit de prijskaart, onafhankelijk van de teksten van kans en risico.
De `Pen.text`-hoogtecontrole gebruikt bovendien de lokale y-waarde vóór deze verschuiving.
Er is geen reden om de opgeslagen financiële beperkingen of geldige advieskoppen te
veranderen om dit opmaakprobleem te verbergen.

## Benodigde scopebeslissing

Voor dit proefgeval vereist het zichtbaar maken van de koppen een correctie in de
rapportgeometrie van `backend/src/aimm/report/cover.py`. De geldende spec noemt dat
bestand niet als te wijzigen bestand en beschermt het rapport. Daarom is die code
ongemoeid gelaten. De Supervisor moet bepalen hoe deze uitzondering in de opdracht
wordt toegestaan; deze bouwstap wijzigt de spec niet.

Dit conflict staat los van rapportvalutabevinding R5-F2 en van de herstelde
instructie voor het kwaliteitsoordeel.
