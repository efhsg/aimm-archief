# Notering kiezen

**Doel** — Bij **Nieuw aandeel** kiest de belegger de juiste notering en maakt het aandeel aan. AIMM vat bekende
gegevens samen. Alleen de aandelenklasse ligt nog bij hem. De gekozen notering bepaalt de koersen die AIMM
importeert (`import_target`) en daarmee P0; daarom toont de keuze per notering de laatste slotkoers met datum.

**Vereiste kwaliteit** — De [principes](../../../../CLAUDE.md#principes): Evidence vertaalt het zoekantwoord, het scherm
toont; zoeken blijft precies één leveranciersrequest en slaat niets op. Het scherm volgt [ui.md](../../../../.claude/rules/ui.md)
en het patroon van de rapportage-identiteit (rondje in de kolom **Kies**). Ontwerp: [design.md](design.md).

**Aanleiding** (Erwin, 4 december 2026). Vinkjes suggereren meerdere noteringen, maar alleen de eerste krijgt een
leveranciersidentifier. Na **Formulier invullen** moet Erwin scrollen en begint de aandelenklasse leeg, terwijl zoeken
alleen gewone aandelen toont en niets met de klasse rekent. "ASML" geeft twee ondernemingen met dezelfde ticker en
een slotkoersverschil van 2,4% tussen Frankfurt en Amsterdam. Dit vervangt de regel uit
[F2.1 aandelenklasse](../f2-1-aandelenklasse/spec.md) dat de aandelenklasse altijd leeg begint.

## Resultaat

1. **Zoekvoorstel (Evidence).** `ListingProposal` krijgt `exchange_name` (beursnaam voor een bekende beurscode, naast
   `_EXCHANGE_MIC`: AS Euronext Amsterdam, BR Euronext Brussel, PA Euronext Parijs, LSE London Stock Exchange, XETRA
   Xetra, F Frankfurt, STU Stuttgart, US Verenigde Staten; anders `None`), `previous_close` (`previousClose` als
   getal groter dan nul, anders `None`), `previous_close_date` (`previousCloseDate` als datum, anders `None`) en
   `close_currency` (`Currency` zoals geleverd, ook `GBX`; leeg is `None`). Frontendtypen via `api-types.sh`.
2. **Kiezen.** Volgens [design.md](design.md): één rondje over alle ondernemingen, niets vooraf gekozen, per
   onderneming eerst de eerste primaire notering in API-volgorde (zonder primaire: de eerste) en de gekozen;
   **Gegevens zelf invullen** staat onder het zoekveld zolang niets gekozen is, ook zonder treffers;
   **Deze notering gebruiken** vult stap 2, klapt stap 1 in tot één regel en zet de focus op de kop van stap 2. Vinkjes en **Formulier invullen** vervallen.
3. **Gegevens.** Na de keuze een samenvatting met **Gegevens wijzigen**; de aandelenklasse begint op **Gewoon**.
   Ontbreekt na het invullen een verplicht veld (MIC bij `US`, valuta bij `GBX`), dan staan de velden direct open.
   Het formulier heeft één notering: **Notering toevoegen** en **Laatste notering verwijderen** vervallen.
   README §*Aandeel zoeken bij het aanmaken* beschrijft het nieuwe verloop.
4. **Regel.** `ui.md` krijgt onder *Ingeklapte secties*: "Een keuzetabel met meer dan één rij per groep toont eerst
   de eerste primaire rij; de rest staat achter de tekstknop ‘{n} andere … tonen’ met `aria-expanded`; een gekozen
   rij blijft zichtbaar."
5. **Wat Erwin ziet.** Bij **Nieuw aandeel** na zoeken op "ASML" onder meer `NL0010273215` en `USN070592100`, elk met naam, ISIN met land en
   één notering met beurs, ticker en laatste slotkoers met valuta en datum; na **Deze notering gebruiken** direct
   onder de keuze de samenvatting, aandelenklasse **Gewoon** en **Aandeel aanmaken**, zonder te scrollen.

## Meetbare acceptatie

- `backend/tests/test_security_search.py`: één normaal geval (ASML.AS geeft slotkoers 1235, datum 2026-12-04,
  `close_currency` EUR) en één faalgeval (`previousClose` ontbreekt of is geen getal: `None`, de notering blijft).
- `sh scripts/check.sh` slaagt, met de controle op frontendtypen.
- Kies in de browser een niet-primaire notering uit synthetische zoekdata en klik **Aandeel aanmaken**. De opgevangen
  aanmaakaanvraag bevat alleen die notering met haar bij aanmaken geldige EODHD-code (besluit Erwin, 5 december 2026,
  [bugfix 13](../../../bugfix/.archive/13-invoerbehoud-zonder-api/report.md)).

## Beoordeelbare acceptatie

Op 375 en 1280 px, licht en donker: de keuzetabel past zonder horizontaal schuiven; na de keuze staan samenvatting,
aandelenklasse en **Aandeel aanmaken** direct onder de ene regel van stap 1; de teksten volgen design.md.

## Beschermde invarianten

- `POST /api/v1/securities` en zijn validatie blijven gelijk, ook voor meer noteringen; `SHARE_CLASSES` blijft gelijk.
- Zoeken doet precies één request en slaat niets op; bestaande meldingen blijven letterlijk.
- Import, normalisatie, snapshot en analyse veranderen niet.

## Buiten deze opdracht

De volgorde van ondernemingen (blijft die van de API), een omrekenverhouding voor certificaten (pas als een ADR een
analyse blokkeert), handelsvolume, een badge
`verouderd` bij een oudere slotdatum (Amerikaanse noteringen sluiten later), automatisch een notering aanraden, en
de rapportage-identiteit (Inrichten, stap 1).

## Acceptatietest eigenaar

`sh scripts/verify-notering-kiezen-live.sh --acceptatie`
Het script zoekt via de API van de acceptatieomgeving één keer op "ASML" en eist minstens de ondernemingen
`NL0010273215` en `USN070592100`; bij `NL0010273215` de primaire notering `ASML.AS` met beursnaam Euronext
Amsterdam, `close_currency` EUR, een slotkoers binnen 0,5% van `previousClose` van `ASML.AS` uit een eigen
EODHD-zoekrequest direct erna, en een slotdatum hoogstens 7 dagen voor vandaag. Het log noemt per eis de uitkomst.
Erwin opent **Aandelen → Nieuw aandeel**, zoekt "ASML" en ziet resultaat 5; hij kiest Euronext Amsterdam en
**Deze notering gebruiken**. Aanmaken hoeft niet.
