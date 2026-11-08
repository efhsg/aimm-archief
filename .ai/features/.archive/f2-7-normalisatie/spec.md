# F2.7 normalisatie — Fundamentals naar financiële waarnemingen

**Status:** ontwerpkeuzes door Erwin akkoord bevonden (7 november 2026); specreview 1
verwerkt (FN-001 t/m FN-007, besluit Erwin bij FN-006); financiële review 2 verwerkt
(FN-001 rest, FN-008, FN-009, besluit Erwin bij FN-009); klaar voor de lus van
PromptManager.
**Plan:** [plan van aanpak §5, F2.6/F2.7](../../../../project/aimm_plan_van_aanpak.md#5-fase-2--aandelendossier-en-eerste-data-import).
**Aanleiding:** de [todo](../../../../project/aimm_todo.md): de import bewaart `fundamentals`
alleen ruw ([`normalization.py`](../../../../backend/src/aimm/evidence/normalization.py)), en
de bronregels uit [F2.7, Buiten deze proef](../../f2-7/spec.md#buiten-deze-proef) wachten op
genormaliseerde leverancierswaarden. F2.9 (bronselectie en snapshots) en fase 3 bouwen hierop.
**Bronnen:** [canonical-validatie](../../../../project/aimm_canonical_validatie.md) §2
(gegevenslijst), §3 (mapping, tekens, nullen, kwartalen, kalender) en §4 punten 6–7;
[MVP → Lokale bedrijfsdata](../../../../project/aimm_mvp.md#lokale-bedrijfsdata-als-analysebron);
[codestandaard](../../../../.claude/rules/coding-standards.md);
[testing](../../../../.claude/rules/testing.md).
**Cyclus:** [lus van PromptManager](../../../../.claude/rules/workflow.md#lus-van-promptmanager);
de voortgang staat alleen in de todo.

## Resultaat

Een geslaagde `fundamentals`-import levert naast de ruwe levering financiële
waarnemingen per begrip en leveranciersperiode. Een pure koppelfunctie zet ze met een
expliciete periodekoppeling om naar invoer voor de volledigheidscontrole. De controle
past vier bronregels toe die tot nu toe ontbraken.

### 1. Catalogusversie 4

- **Teken per begrip.** `Concept` krijgt `sign`: `niet-negatief` of `vrij`. Niet-negatief
  zijn: `netto_omzet`, `afschrijvingen_amortisatie`, `aandelengebaseerde_beloning`,
  `rentelasten_totaal`, `rentebaten`, `capex_totaal`, `leasebetalingen`,
  `leaseaflossingen`, `betaald_dividend`, `liquide_middelen`,
  `kortlopende_beleggingen`, `bruto_schuld_zonder_leases`, `leaseverplichtingen`,
  `voorraden`, `handelsvorderingen`, `schulden_aan_leveranciers` en `aandelen_uitstaand`.
  Alle andere begrippen zijn `vrij`. Bij een uitgave of last noemt de definitie dat
  positief de uitgave of last is (bijvoorbeeld "Capex totaal (materieel en immaterieel),
  positief is uitgave").
- **Netto aandeleninkoop** (besluit Erwin, 7 november, FN-006). `inkoop_eigen_aandelen`
  krijgt de definitie "Netto inkoop eigen aandelen (inkoop min uitgifte), positief is
  uitgaand" en teken `vrij`. Een jaar met netto uitgifte is een negatieve, bruikbare
  waarde. Bron (E→D) en verplichting (V) blijven.
- **Bundels gesplitst.** `resultaat_voor_belasting_en_belastinglast` wordt
  `resultaat_voor_belasting` en `belastinglast` (`vrij`; positief is last).
  `werkkapitaalposten` wordt `voorraden`, `handelsvorderingen` en
  `schulden_aan_leveranciers`. Bron, perioden en verplichting blijven die van de
  oorspronkelijke rij (E, V), behalve bij `resultaat_voor_belasting` (hieronder).
  Andere bundels blijven één begrip.
- **Resultaat vóór belasting wordt D** (FN-008). Definitie: "Resultaat vóór belasting
  zoals gerapporteerd; bij Ahold exclusief het aandeel in het resultaat van joint
  ventures en deelnemingen". `incomeBeforeTax` telt dat aandeel wel mee: 2.913/2.245 mln
  tegenover gerapporteerd 2.895/2.222 mln in 2025/2024 (jaarverslag 2025, p. 211); het
  verschil is precies 18/23 mln. De waarde komt uit het document. De rij in
  canonical-validatie §2 is hierop bijgewerkt; de catalogus volgt haar.
- **Liquide middelen zonder geblokkeerde kas, bron E→D** (FN-009, besluit Erwin,
  7 november). Definitie: "Liquide middelen exclusief geblokkeerde kas, zoals in het
  kasstroomoverzicht". Het veld `cash` volgt die definitie in 2025 (3.547 mln), maar in
  2024 de balansdefinitie inclusief 12 mln geblokkeerde kas (6.169 tegenover 6.157 mln;
  jaarverslag 2025, Note 28). Een leverancierswaarde telt daarom pas na bevestiging.
  Ook deze rij in canonical-validatie §2 is bijgewerkt.
- **Versie.** `CATALOG_VERSION` gaat naar 4. De moduledocstring vervangt de zin dat de
  splitsing bij de normalisatie hoort door de splitsing zelf, met reden.
- **Soort** komt niet als veld: een begrip met boekjaren en kwartalen is een stroom, een
  begrip met jaar- en kwartaalultimo een stand. Dat staat al in de periode-eis.

### 2. Normalisatie van `fundamentals`

`normalize("fundamentals", …)` levert `FinancialObservation`s in een nieuw veld
`NormalizedFacts.financials`, alleen voor de velden in de tabel hieronder. Elke
waarneming heeft: begrip, periodesoort (`boekjaar` voor `yearly`/`annual`, `kwartaal`
voor `quarterly`), leverancierssleutel (de datum), decimale waarde, eenheid, valuta en
bronpad (bijvoorbeeld `Financials.Cash_Flow.yearly.2025-12-31.capitalExpenditures`).

| Begrip | Veld | Waarde |
|---|---|---|
| `netto_omzet` | `Income_Statement.totalRevenue` | gelijk |
| `brutomarge` | `Income_Statement.grossProfit` | gelijk |
| `bedrijfsresultaat_ifrs` | `Income_Statement.operatingIncome` (niet `ebit`) | gelijk |
| `afschrijvingen_amortisatie` | `Income_Statement.depreciationAndAmortization` (niet `Cash_Flow.depreciation` of `reconciledDepreciation`) | gelijk |
| `rentelasten_totaal` | `Income_Statement.interestExpense` | gelijk |
| `rentebaten` | `Income_Statement.interestIncome` | gelijk |
| `belastinglast` | `Income_Statement.incomeTaxExpense` (niet `taxProvision`) | gelijk |
| `nettowinst_gewone_aandeelhouders` | `Income_Statement.netIncome` | gelijk |
| `resultaat_beeindigde_activiteiten` | `Income_Statement.discontinuedOperations` | gelijk |
| `aandelengebaseerde_beloning` | `Cash_Flow.stockBasedCompensation` | gelijk |
| `operationele_kasstroom` | `Cash_Flow.totalCashFromOperatingActivities` | gelijk |
| `capex_totaal` | `Cash_Flow.capitalExpenditures` (leverancier: positief is uitgave) | gelijk |
| `mutatie_werkkapitaal` | `Cash_Flow.changeInWorkingCapital` | gelijk |
| `betaald_dividend` | `Cash_Flow.dividendsPaid` (leverancier: positief is uitgave) | gelijk |
| `inkoop_eigen_aandelen` | `Cash_Flow.salePurchaseOfStock` (leverancier: saldo; negatief is netto inkoop) | × −1 |
| `liquide_middelen` | `Balance_Sheet.cash` (`cashAndEquivalents` is bij Ahold leeg; definitie wisselt per jaar, dus E→D) | gelijk |
| `kortlopende_beleggingen` | `Balance_Sheet.shortTermInvestments` | gelijk |
| `leaseverplichtingen` | `Balance_Sheet.capitalLeaseObligations` | gelijk |
| `voorraden` | `Balance_Sheet.inventory` | gelijk |
| `handelsvorderingen` | `Balance_Sheet.netReceivables` | gelijk |
| `schulden_aan_leveranciers` | `Balance_Sheet.accountsPayable` | gelijk |
| `eigen_vermogen` | `Balance_Sheet.totalStockholderEquity` | gelijk |
| `aandelen_uitstaand` | `outstandingShares.annual`/`quarterly`, veld `shares`, sleutel `dateFormatted` | gelijk, eenheid `aantal`, geen valuta |

Regels:

- Getallen direct als decimaal, ook zonder decimalen (`"2564000000"`); nooit via float.
- `null` of `""` geeft geen waarneming. `"0"` en `"0.00"` geven de waarde 0; de
  controle beoordeelt die (regel R1 hieronder).
- Een niet-numerieke waarde, een sleutel die geen datum is, of een sectie met waarden
  zonder `currency_symbol` maakt de levering ongeldig (`InvalidDeliveryError` met het
  pad). De valuta komt uit `currency_symbol` van de sectie, nooit uit een standaard of
  uit de notering.
- Een omgerekend teken wordt niet gecorrigeerd: een negatieve capex blijft negatief en
  wordt door de controle afgekeurd (R2).
- Bewust niet gemapt, met reden uit §2/§3: `bruto_schuld_zonder_leases` (de
  documentafleiding heeft voorkeur; geen impliciete mapping van `shortLongTermDebtTotal`
  of `shortTermDebt`), `leasebetalingen` en `leaseaflossingen` (geen passende post;
  `otherCashflowsFromFinancingActivities` is afgewezen), `opname_aflossing_schuld_bruto`
  (`netBorrowings` is netto), `minderheidsbelangen` (`minorityInterest` staat
  structureel op nul), `resultaat_voor_belasting` (`incomeBeforeTax` bevat het aandeel
  in joint ventures; FN-008), en de onbruikbare velden `freeCashFlow`, `ebit` en
  `Highlights.EBITDA`. Ook `Earnings` en `Highlights` vallen buiten deze opdracht.
- `NORMALIZATION_VERSION` gaat naar 2. Het gedrag van `eod`, `div` en `splits` wijzigt niet.

### 3. Opslag en lezen

- Migratie `0010`: tabel `evidence.financial_observations` met levering,
  normalisatieversie, notering, begrip, periodesoort, leverancierssleutel, waarde
  (`numeric`, verplicht), eenheid, valuta (leeg alleen bij `aantal`) en bronpad. Uniek
  per levering, normalisatieversie, begrip, periodesoort en sleutel. Zoals de rest van
  schema `evidence`: `aimm_app` mag alleen lezen en toevoegen.
- `add_facts` en `facts` in de adapter slaan `financials` op en lezen ze terug, binnen
  de bestaande transactie van de import. Een gelijke levering met dezelfde
  normalisatieversie maakt geen nieuwe rijen.
- Het bestaande leespad (`DatasetContent` van `fundamentals`) levert de waarnemingen,
  zonder leveranciersaanroep. HTTP-antwoord, OpenAPI en frontend blijven ongewijzigd.

### 4. Koppeling aan verslagperioden

Een pure functie in Evidence, bijvoorbeeld `couple_financials(financials, links)`,
geeft `Observation`s voor de controle. `links` is expliciete invoer: per
periodesoort en leverancierssleutel de `ReportingPeriod` uit de boekjaarkalender
(canonical-validatie §3: de sleutels zijn kalenderlabels, geen einddatums). Er is geen
afleiding uit datums: Ahold-Q1 eindigt rond 20 april, de sleutel is 31 maart.

- Een waarneming zonder link telt niet mee; zo blijft `"2026"` van `outstandingShares`
  (een lopend jaar) buiten de controle.
- De bron van een link is het paar (periodesoort, leverancierssleutel). Jaar en Q4
  mogen dus allebei sleutel `2025-12-31` hebben, met elk een eigen periode. Een link
  waarvan de soort niet bij de periode past, twee links met hetzelfde paar, of twee
  links naar dezelfde periode, geeft een `ValueError`.
- Een stroom krijgt de periode; een stand krijgt `on_date` = einde van de periode.
- **Kwartaalherkomst** (FN-001). `Observation` krijgt een vlag, bijvoorbeeld
  `quarterly`, die waar is voor elke waarneming uit een kwartaalrij. Een datum bewijst
  geen jaarbron: een Q4-stand op het boekjaareinde houdt de vlag.
- Geven een jaar- en een kwartaalrij voor hetzelfde begrip een stand op dezelfde datum
  met dezelfde waarde, eenheid en valuta, dan telt die één keer, als jaarwaarneming
  (vlag onwaar). Wijkt een van die vier af, dan blijven beide staan, ongeacht de
  volgorde van de invoer.
- Elke waarneming heeft bron `leverancier`, `chosen` onwaar en `document_confirmed`
  onwaar. Kiezen en bevestigen horen bij F2.9.

### 5. Bronregels in de volledigheidscontrole

- **R1 Leveranciersnul.** Een waarneming van de leverancier met waarde 0 en zonder
  documentbevestiging is ongeldig, met de reden "leveranciersnul zonder bevestiging".
  Na bevestiging telt ze normaal.
- **R2 Teken.** Een negatieve waarde bij een `niet-negatief` begrip is ongeldig, met de
  reden "teken past niet bij het begrip".
- **R3 Kwartaalaansluiting.** Voor een bedragbegrip met boekjaren en kwartalen: als voor
  een boekjaar het jaar en alle vier kwartalen binnen dat jaar een bruikbare gekozen
  waarneming hebben, en de som van de kwartalen wijkt af van het jaar, dan krijgen de
  vereiste kwartaalcombinaties van dat jaar de status conflicterend, met het verschil in
  de reden. Het jaar blijft beschikbaar. Er is geen afrondingsmarge en niets wordt
  gecorrigeerd. Zonder vier bruikbare gekozen kwartalen volgt geen toets.
- **R4 Kwartaalwaarde van de leverancier** (canonical-validatie §3: EODHD-kwartalen
  zijn standaard E→D). Een waarneming van de leverancier met de kwartaalvlag telt pas
  na documentbevestiging, ook bij een begrip met bron E, en ook als haar datum een
  boekjaareinde is. Zonder bevestiging is ze ongeldig met de reden "waarde niet
  bevestigd tegen het document". Waarnemingen uit een jaarrij volgen de bron van het
  begrip.

## Meetbare acceptatie

1. `sh scripts/check.sh` eindigt met exit 0 (`LAAG 1 GESLAAGD`);
   `docker compose run --build --rm test` eindigt met exit 0; de controles uit
   `sh scripts/verify-select.sh` eindigen met exit 0.
2. **Normalisatie** (synthetische fixture, geen echte leveringsdata): elk gemapt veld
   geeft één waarneming met de juiste sleutel, soort, valuta en het bronpad;
   `salePurchaseOfStock` `"-100.00"` wordt 100; `"2564"` zonder decimalen wordt gelezen;
   `null` geeft geen waarneming en `"0.00"` de waarde 0; `ebit`, `taxProvision`,
   `incomeBeforeTax` en `freeCashFlow` geven geen waarneming; een tekst als waarde en een ontbrekende
   `currency_symbol` geven `InvalidDeliveryError` met het pad.
3. **Opslag** (integratie, met de nepleverancier): een `fundamentals`-import bewaart de
   waarnemingen bij de levering en normalisatieversie 2; een tweede import met dezelfde
   inhoud maakt geen nieuwe rijen; lezen met geblokkeerde leverancier geeft dezelfde
   waarnemingen en nul requests; een ongeldige levering laat de actuele dataset staan.
   Twee gerichte varianten:
   - **Fout tijdens opslaan** (FN-004): bij een geldige vorige dataset faalt de volgende
     import via de adaptergrens nadat de financiële rijen zijn toegevoegd en vóór de
     importregistratie. Daarna bestaan geen nieuwe financiële rijen en geen nieuwe
     geslaagde import, en het leespad levert de vorige levering.
   - **Versieovergang** (FN-005): een levering die al met normalisatieversie 1 is
     gepubliceerd (zonder financials) wordt met dezelfde inhoud opnieuw geïmporteerd.
     De levering-ID blijft gelijk, de versie-2-waarnemingen ontstaan één keer, de
     import met versie 1 blijft bestaan en het leespad levert versie 2. Een tweede
     import onder versie 2 voegt niets toe.
4. **Koppeling:** sleutel `2025-12-31` (`boekjaar`) koppelt via de link aan een boekjaar
   van 30 december 2024 tot 28 december 2025; links voor (`boekjaar`, `2025-12-31`) en
   (`kwartaal`, `2025-12-31`) naar jaar en Q4 zijn samen toegestaan; een sleutel zonder
   link ontbreekt in de uitvoer; een herhaald paar, een tweede link naar dezelfde
   periode of een soortfout geeft `ValueError`; een gelijke jaar- en kwartaalstand op
   dezelfde datum telt één keer, zonder kwartaalvlag; jaarstand 100 EUR en
   kwartaalstand 100 USD blijven allebei staan, in beide invoervolgorden; een
   Q4-stand op het boekjaareinde zonder jaarrij houdt de kwartaalvlag.
5. **R1–R4:**
   - Een gekozen leveranciersnul is ongeldig en na bevestiging beschikbaar.
   - Een gekozen negatieve capex is ongeldig; een gekozen negatieve
     `inkoop_eigen_aandelen` (netto uitgifte), bevestigd, is beschikbaar.
   - Vier gekozen, bruikbare kwartalen die niet optellen tot het gekozen jaar geven
     conflicterend met het verschil; het jaar blijft beschikbaar. Kwartalen die wel
     optellen blijven beschikbaar.
   - R3 toetst niet (FN-007): bij jaar 100 en bevestigde gekozen kwartalen 20/20/20
     geeft een ontbrekend vierde kwartaal "ontbrekend", een gekozen onbevestigde
     leveranciersnul "ongeldig" met de R1-reden, en een bevestigde maar niet gekozen 40
     "ontbrekend" wegens de ontbrekende keuze. In alle drie blijven de drie kwartalen en
     het jaar beschikbaar.
   - Een gekozen leverancierskwartaal voor `netto_omzet` (bron E) zonder bevestiging is
     ongeldig, ook als R3 niet toetst, en na bevestiging beschikbaar. Een gekozen
     jaarwaarde voor `netto_omzet` zonder bevestiging is beschikbaar (R4).
   - Een gekozen Q4-stand voor `voorraden` (bron E) op het boekjaareinde, zonder jaarrij
     en zonder bevestiging, is ongeldig; dezelfde stand uit een jaarrij is beschikbaar.
6. **Keten:** een synthetische fixture, genormaliseerd, gekoppeld met een synthetische
   kalender en in de test als gekozen gemarkeerd, geeft bij de controle: E-begrippen
   uit de tabel beschikbaar als ze uit een jaarrij komen, maar ongeldig met de
   kwartaalvlag (R4); E→D-begrippen ongeldig met "waarde niet bevestigd tegen het
   document"; niet-gemapte D-begrippen ontbrekend; uitkomst onvolledig. Geen netwerk- of
   databaseaanroep in normalisatie, koppeling en controle.

## Beoordeelbare acceptatie

- De mappingtabel in de code komt overeen met deze spec en met canonical-validatie §2/§3;
  elke bewust niet gemapte post heeft haar reden in de code of het verslag.
- Normalisatie, koppeling en controle zijn rekenkern zonder infrastructuur; de
  opslag zit in de Postgres-adapter, zonder commit; geen repository per begrip.
- Tests zijn kort en toetsen onderscheidend gedrag (mapping, teken, nul, koppeling,
  R1–R4), geen implementatiedetails.

## Beschermde invarianten

- Onbekend blijft onbekend: geen nul, standaardvaluta, afgeleide periode of benadering
  voor ontbrekende invoer.
- Geen leveranciersaanroep buiten het importpad; normalisatie gebeurt uit de
  opgeslagen payload.
- `eod`, `div` en `splits`, het HTTP-antwoord en OpenAPI wijzigen niet in gedrag; de
  bestaande tests blijven groen.
- Schema `evidence` blijft alleen toevoegen; de migratie is uitsluitend vooruit. Een
  merge met migratie zet `release.sh --revert` niet terug; herstel gaat via de back-up
  die de deploy vooraf maakt.
- De normalisatie zet nooit `chosen` of `document_confirmed`.
- Geen echte leveranciersdata in Git; fixtures zijn synthetisch.
- De beschermde paden uit `.ai/loop.json` blijven ongewijzigd.

## Acceptatietest eigenaar

Erwin voert na de release uit en beoordeelt:

1. Importeert op aimm-dev de fundamentals van Ahold opnieuw, in de hoofdmap (ongeveer
   10 API-calls):
   `docker compose run --rm -e EODHD_API_KEY api aimm import eodhd <effect-id> --dataset fundamentals --force`.
2. Bekijkt in DBeaver `evidence.financial_observations` van die levering voor sleutel
   `2025-12-31`, soort `boekjaar`, en vergelijkt met het jaarverslag 2025
   (canonical-validatie §2/§3): `netto_omzet` 92.352 mln, `bedrijfsresultaat_ifrs`
   3.542 mln, `afschrijvingen_amortisatie` 3.586 mln, `capex_totaal` 2.564 mln,
   `leaseverplichtingen` 11.974 mln, `liquide_middelen` 3.547 mln en
   `inkoop_eigen_aandelen` 1.008 mln, positief.
3. Draait `cd backend && uv run --locked pytest -m "not integration" -v -k "volledigheid or normalis"`
   en ziet R1–R4 en de keten slagen.

## Buiten deze opdracht

- Opslag van de boekjaarkalender en van de periodekoppeling: documentinvoer, met F2.9.
- Kiezen, bevestigen, handmatige aanvullingen en snapshots (F2.9); de uitkomst van de
  controle bij het snapshot bewaren (F2.7 afronden).
- Koersen, dividenden en splitsingen als invoer voor de controle; `Earnings`,
  `Highlights` en consensus.
- Revisievergelijking tussen leveringen, grondslag en consolidatiekring op de
  waarneming (§4 punt 7): alle gemapte velden zijn gerapporteerde groepscijfers.
- Een scherm of API-route voor de waarnemingen; fase 3 bepaalt waar ze nodig zijn.
