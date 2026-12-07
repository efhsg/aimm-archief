# Rekenvaluta onbekend na een tussentijdse ESEF-filing

**Status:** open
**Doel:** de rekenvaluta komt uit de nieuwste jaarfiling, ook als een onderneming daarna tussentijds in ESEF
rapporteert. Dat geldt voor elk aandeel.
**Vereiste kwaliteit:** de [principes](../../../CLAUDE.md#principes). Gebruik de bestaande boekjaren en
`calculation_currencies`; er komt geen nieuwe controle of bron bij.
**Vastgelegd:** 7 december 2026, uit de [breedteproef Europa](../../../project/evaluaties/breedteproef-europa.md),
bevinding 1 (besluit Erwin: "Bugfix rekenvaluta"). Specreview 293: review 1 verwerkt.
**Git-basis bij onderzoek:** `b5a2b0e8`

## Symptoom

Novo Nordisk (NOVO-B.CO, ESEF `549300DAQ1CVT6CXN342`) in een wegwerpproject op 7 december 2026:
- het snapshot toont "Rekenvaluta onbekend · boekjaar 2026 · ESEF"; 19 van de 23 verplichte combinaties zijn
  "ongeldig: rekenvaluta onbekend";
- de marktimport eindigt "deels mislukt" met "Risicovrije rente: Rekenvaluta onbekend";
- de eerste analyse mislukt met "Wisselkoers ontbreekt. Importeer Marktgegevens en maak een nieuw snapshot."

## Oorzaak

`Evidence._calculation` (`backend/src/aimm/evidence/api.py`) neemt de ESEF-filing met het laatste periode-einde tot
en met de peildatum. Novo Nordisk rapporteert ook per kwartaal en halfjaar in ESEF; de nieuwste filing eindigt op
30 juni 2026. `calculation_currencies` (`normalization.py`) vindt in die filing geen jaarresultaat over een heel
jaar tot dat einde, dus de rekenvaluta is onbekend. Dan telt geen enkel bedrag (catalogusregel sinds versie 19). De
jaarfiling over 2025 (periode-einde 31 december 2025) had DKK gegeven.

## Gewenst gedrag

1. `_calculation` kiest uit de filings tot en met de peildatum de nieuwste waarvan het periode-einde het einde van
   een boekjaar uit de kalender is (`calendar`, al als argument aanwezig). Uit die filing komt de rekenvaluta, op
   dezelfde manier als nu; het jaar is het label van dat boekjaar.
2. Is er geen zo'n filing, dan blijft de rekenvaluta onbekend, zoals nu zonder filing.
3. De docstring van `_calculation` zegt "de nieuwste jaarfiling" in plaats van "de filing van het nieuwste boekjaar".

## Acceptatie

- Eén test via `Evidence.calculation_currency` met een nep-store, zoals in `backend/tests/test_market.py`: een
  jaarfiling in DKK en een nieuwere halfjaarfiling geven rekenvaluta DKK met het jaar van de jaarfiling; met alleen
  de halfjaarfiling blijft de rekenvaluta onbekend. Een geval op `calculation_currencies` alleen zou ook zonder de fix
  slagen.
- `sh scripts/check.sh` slaagt, net als de integratietests die `sh scripts/verify-select.sh main` noemt.
- `sh scripts/verify-rekenvaluta-uit-jaarfiling-live.sh --acceptatie` maakt Novo Nordisk aan met ESEF
  `549300DAQ1CVT6CXN342` (zonder EODHD en zonder modelbeurt, alleen gratis ESEF-filings, naar het voorbeeld van
  `scripts/verify-verplicht-volgt-rekenkern-live.sh`), importeert ESEF en maakt een snapshot op vandaag. Het script
  controleert dat de nieuwste ESEF-filing tussentijds is, en dat de rekenvaluta DKK is met als jaar het label van het
  laatste boekjaar uit de kalender, en dat geen combinatie in het snapshot de reden "rekenvaluta onbekend" heeft.
  Erwin opent Novo Nordisk → Snapshots in de acceptatieomgeving en ziet
  "Rekenvaluta DKK · boekjaar 2025 · ESEF".
- **Wat Erwin daarna ziet** op aimm-dev: bij een aandeel dat tussentijds in ESEF rapporteert, staat bij een nieuw
  snapshot de rekenvaluta van de laatste jaarfiling en tellen de bedragen weer. Een eerder snapshot en een mislukte
  marktimport blijven staan; na een nieuwe marktimport en een nieuw snapshot is de rekenvaluta er. Bij ASML en Ahold
  verandert niets.

## Beschermde invarianten

- `calculation_currencies`, de boekjaren en de regel "ongelijke valuta of geen bewijs is onbekend" blijven gelijk.
- Bestaande snapshots veranderen niet.
- Geen migratie, geen nieuw scherm, geen nieuwe catalogusversie.

## Buiten deze opdracht

- Een overgangsboekjaar van een andere lengte staat niet in de kalender en telt dus niet als jaarfiling; dan bepaalt
  de vorige jaarfiling de rekenvaluta.

- Aandelenstand bij halfjaarrapporteerders, boekjaren die achterlopen op ESEF, valuta als woord, omzet inclusief
  accijns en boekjaarlabels: de andere bevindingen van de breedteproef, elk een eigen punt in de todo.

## Reparatie

**Oorzaak.** `Evidence._calculation` (`backend/src/aimm/evidence/api.py`) nam de ESEF-filing met het laatste
periode-einde tot en met de peildatum, ook als dat een halfjaar- of kwartaalfiling was. Daarin vindt
`calculation_currencies` geen jaarresultaat over een heel jaar tot dat einde, dus bleef de rekenvaluta onbekend.

**Wijziging.** `_calculation` kiest nu alleen uit filings waarvan het periode-einde het einde van een boekjaar uit
`calendar` is, en neemt daarvan de nieuwste tot en met de peildatum. De rekenvaluta komt zoals voorheen uit
`calculation_currencies`; het jaar is het label van dat boekjaar. Zonder zo'n filing is de rekenvaluta onbekend
(`CalculationCurrency(None, None)`). De docstring zegt "de nieuwste jaarfiling". `calculation_currencies` en
`derive_fiscal_years` zijn niet gewijzigd.

**Bewijs.** `test_rekenvaluta_komt_uit_de_jaarfiling_niet_uit_een_nieuwere_halfjaarfiling` in
`backend/tests/test_valuta.py` roept `Evidence.calculation_currency` aan met een nep-store
(`MagicMock(spec=PostgresEvidenceStore)`): een jaarfiling in DKK (boekjaar 2025) plus een nieuwere halfjaarfiling geeft
`CalculationCurrency("DKK", "2025")`; zonder fix kiest de code de halfjaarfiling en geeft onbekend. Met alleen de
halfjaarfiling blijft de rekenvaluta onbekend. Nieuw live-script `scripts/verify-rekenvaluta-uit-jaarfiling-live.sh`
(naar `verify-verplicht-volgt-rekenkern-live.sh`): Novo Nordisk met ESEF `549300DAQ1CVT6CXN342`, ESEF-import zonder
EODHD en zonder modelbeurt, snapshot op vandaag. Het controleert dat de nieuwste filing na het laatste boekjaar eindigt,
dat de rekenvaluta DKK is met het label van dat boekjaar, en dat geen combinatie de reden "rekenvaluta onbekend" heeft.

**Uitgevoerd in deze stap.** `ruff check` en `ruff format --check` op de twee gewijzigde Python-bestanden en `mypy`
(233 bestanden): geslaagd. `sh -n` op het live-script en `sh scripts/verify-select.sh --check`: geslaagd. Geen tests
en geen live-script gedraaid; de test en het script zijn dus nog niet waargenomen.

### Herstelronde: rode integratietests en R1-F1

**Integratietests (7 rood).** De synthetische ESEF-filing in `esef` van `backend/tests/test_market_integration.py`
bevatte alleen `Assets` en `ProfitLoss`. Geen van beide is een catalogusbegrip, dus `derive_fiscal_years` vond geen
boekjaar en volgens regel 1 telde de filing niet meer als jaarfiling. Daardoor was de rekenvaluta onbekend in
`test_valutabron_gedeeld_beschermd_en_behouden_na_dossierverwijdering` en de zes falende tests in
`test_marktgegevens_integration.py`; die maken hun dossier via `security` uit `test_market_integration.py`. Een echte
jaarfiling heeft altijd jaarstromen uit de catalogus; alleen de fixture miste ze. De fixture krijgt nu, net als `_esef`
in `test_waarneming_integration.py`, rentebaten (`RevenueFromInterest`) over boekjaar 2025. De productcode is in deze
ronde niet gewijzigd.

**R1-F1.** Het register meldt 43 fouten in kwartaalfiling 27965 van Novo Nordisk. `report_refusal` weigert die filing,
zoals bedoeld, en `aimm import esef` eindigt daardoor met exit 1. Het live-script brak daarop af. Nu verdraagt het
exit 1 alleen als elke mislukte filing in de uitvoer een weigering met "het register meldt" is. Elke andere mislukte
filing laat de proef nog steeds falen. De controles daarna lezen de lokale selectie (`/reports`) en het snapshot: de
nieuwste geïmporteerde filing is tussentijds, de rekenvaluta is DKK met het label van het laatste boekjaar en geen
combinatie heeft de reden "rekenvaluta onbekend".

**Uitgevoerd in deze ronde.** `ruff check`, `ruff format --check` op `test_market_integration.py` en `mypy`
(233 bestanden): geslaagd. `sh -n` op het live-script en `sh scripts/verify-select.sh --check`: geslaagd. Geen tests
en geen live-script gedraaid.
