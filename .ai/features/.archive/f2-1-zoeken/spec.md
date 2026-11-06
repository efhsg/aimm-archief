# F2.1 — Aandeel zoeken bij het aanmaken

**Status:** klaar voor de lus van PromptManager (6 november 2026).
**Plan:** [plan van aanpak §5](../../../../project/aimm_plan_van_aanpak.md#5-fase-2--aandelendossier-en-eerste-data-import): "echte effecten invoeren/selecteren".
**Bronnen:** [MVP → Lokale bedrijfsdata](../../../../project/aimm_mvp.md#lokale-bedrijfsdata-als-analysebron),
[codestandaard → Leespad voor bedrijfsdata](../../../../.claude/rules/coding-standards.md),
[security](../../../../.claude/rules/security.md). [plan.md](plan.md) werkt dit uit.

**Besluit eigenaar (6 november 2026):** de API-container krijgt de EODHD-sleutel, uitsluitend
voor zoeken. Dit wijzigt de afspraak "geen andere dienst krijgt de sleutel". Importeren
blijft via de CLI. Pas de afspraak aan bij haar eigenaar; zie Resultaat.

## Resultaat

De eigenaar vindt een aandeel op naam, ticker of ISIN, kiest het en krijgt het formulier
vooraf ingevuld. Niets wordt opgeslagen voordat hij bevestigt.

- **Zoeken.** Boven het formulier op `/aandelen/nieuw` staat een zoekvak met een knop. Pas
  een klik of Enter doet de zoekopdracht; typen doet niets. Eén klik is precies één
  leveranciersrequest.
- **Resultaten.** Alleen gewone aandelen, gegroepeerd per ISIN. Elke groep toont de naam en
  het ISIN, en per notering de ticker, beurs en valuta. De primaire notering staat
  bovenaan en is voorgeselecteerd. Een ADR heeft een eigen ISIN en is dus een eigen groep.
- **Kiezen.** De eigenaar kiest één groep en daarin een of meer noteringen. Het bestaande
  formulier wordt ingevuld met onderneming, naam, ISIN en per notering de ticker, valuta,
  leverancier `eodhd`, leverancierscode (zoals `AD.AS`) en als geldig-vanaf de datum van
  vandaag. Alle velden blijven wijzigbaar.
- **Onbekend blijft onbekend.** De aandelenklasse komt niet van de leverancier en blijft leeg.
  Een beurscode zonder bekende MIC laat het MIC-veld leeg. Een valuta die geen ISO
  4217-code is, zoals `GBX`, laat valuta en koerseenheid leeg. De eigenaar vult die zelf in.
- **Bevestigen.** **Aandeel aanmaken** gebruikt de bestaande route en validatie.
- **Terugvallen.** Handmatig invullen blijft altijd mogelijk, ook zonder sleutel of als de
  leverancier niet antwoordt. Het zoekvak meldt dat dan duidelijk.
- **Afspraak bijwerken.** Pas `.env.example`, de README, `.claude/rules/coding-standards.md`,
  de docstring van `EodhdSettings` en de opmerking in `company-data.tsx` aan: zoeken is de
  enige uitzondering; importeren blijft CLI, en het leespad blijft nul leveranciersrequests.

## Meetbare acceptatie

- `sh scripts/check.sh` eindigt met exit 0 (`LAAG 1 GESLAAGD`).
- `docker compose run --build --rm test` eindigt met exit 0.
- Met een nepleverancier: één zoekopdracht geeft precies één request; openen van het
  formulier, typen en het kiezen van een resultaat geven er nul.
- De bedrijfsdata lezen, het dossier openen en een document toevoegen geven nog steeds nul
  leveranciersrequests, ook nu de sleutel in de API staat.
- Met een synthetisch antwoord zoals dat van EODHD: de noteringen met hetzelfde ISIN vormen
  één groep, de primaire eerst; een ander ISIN is een andere groep; andere typen dan
  gewone aandelen ontbreken.
- `AD` op `AS` vult in: MIC `XAMS`, ticker `AD`, valuta `EUR`, code `AD.AS`. Een onbekende
  beurscode laat de MIC leeg. `GBX` laat valuta en koerseenheid leeg. De aandelenklasse blijft
  altijd leeg.
- Een zoekopdracht slaat niets op: geen aandeel, geen levering en geen import.
- Een zoekterm die leeg is of na trimmen korter is dan 2 of langer dan 100 tekens, wordt geweigerd
  zonder request.
- Zonder sleutel, bij een fout van de leverancier of bij een onleesbaar antwoord geeft de route een
  duidelijke melding zonder stacktrace, en werkt het formulier gewoon.
- De sleutel staat nooit in een antwoord, log of melding, ook niet bij een fout.
- Zonder geldige sessie is zoeken niet mogelijk.
- De sleutel staat in de omgeving van `api`, en niet in die van `web`, `db`, `backup` en de browser.

## Beoordeelbare acceptatie

- Bij "Ahold" is de juiste notering in één oogopslag te vinden, ook als er veel beurzen zijn.
- De code volgt de codestandaard: alleen Evidence praat met de leverancier, via een adapter
  achter een poort. Securities en het scherm krijgen een gewoon voorstel, geen leverancierstype.
- De tests zijn kort en toetsen onderscheidend gedrag, geen implementatiedetails.

## Beschermde invarianten

- Importeren blijft uitsluitend via `aimm import eodhd`; er komt geen importknop of importroute.
- De route kan alleen zoeken: ze accepteert geen eindpunt of leverancierscode van buiten.
- Geen enkel leespad doet een leveranciersrequest en geen enkele lees- of analyseactie valt terug
  op de leverancier.
- Geen databasemigratie: een merge blijft met `sh scripts/release.sh --revert <merge-sha>`
  terug te zetten.
- Geen opslag van zoekresultaten; de identiteit ontstaat pas bij het aanmaken.
- De beschermde paden uit `.ai/loop.json` blijven ongewijzigd. De bestaande verify-scripts
  controleren de sleutel in `api` niet; `scripts/eodhd-fake.mjs` is niet beschermd en mag
  het zoekeindpunt krijgen.
- Geen echte leveranciersaanroepen in tests of in de lus: gebruik de nepleverancier.
  `setup-env.sh` vult de sleutel nooit in. Niet testen tegen `aimm-dev`.

## Acceptatietest eigenaar

Erwin voert na de release op `aimm-dev` uit en beoordeelt:

1. Zoekt op `/aandelen/nieuw` naar "Ahold", kiest de Amsterdamse notering en controleert het
   ingevulde formulier. Vult de aandelenklasse in en maakt het aandeel aan, tenzij dat aandeel
   al bestaat; dan hoort de bestaande weigering te verschijnen.
2. Zoekt op een ISIN en een ticker van een ander aandeel, en maakt die niet aan.
3. Controleert in het dossier dat de identifier `AD.AS` klopt en dat het blok bedrijfsdata
   laadt zonder importknop.

## Buiten deze opdracht

- Een lokale lijst met aandelen of suggesties tijdens het typen — te veel onderhoud voor iets wat
  zelden gebeurt.
- Importeren vanuit de web-app — blijft een bewuste CLI-stap.
- Een melding "bestaat al" in de zoekresultaten — de bestaande weigering bij aanmaken is genoeg.
- Andere instrumenten dan gewone aandelen.
