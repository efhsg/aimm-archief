# Valuta als gegeven

**Doel** — Een dossier rekent in de rekenvaluta van de onderneming. Koersen in een andere noteringsvaluta rekent de
analyse om met de wisselkoers van hun eigen handelsdag uit het snapshot; jaarcijfers nooit. Bijvoorbeeld Shell:
cijfers in USD, notering in Amsterdam in EUR.

**Vereiste kwaliteit** — De [principes](../../../CLAUDE.md#principes), [testing.md](../../../.claude/rules/testing.md)
en het [besluit valuta](../../../project/aimm_canonical_validatie.md#besluit-valuta-erwin-4-december-2026), dat
leidend is bij verschil. Werkt voor elk aandeel, ook met een pence-notering. Gestructureerde bron (EODHD) via de
bestaande `eod`-ophaling (`evidence/api.py:713`) en de datumregel van de slotkoers (`api.py:2651`); geen tweede route.

**Aanleiding.** Ondernemingsbedragen staan vast op EUR (`catalog.py:111`, slotkoers `:410`); een andere valuta is
"ongeldig" (`completeness.py:356`). Shell krijgt zo 174 afkeuringen en 0 van 132 verplichte waarden telt. Rente, ERP
en indexrendement volgen de noteringsvaluta (`evidence/api.py:2074`). Bèta (`marktinvoer.py:85`) en historische
multiples (`use_cases.py:1804`) zetten EUR-koersen naast USD-cijfers.

## Resultaat

1. **Rekenvaluta.** Het nieuwste boekjaar met einde op of vóór de peildatum telt. Met ESEF is de rekenvaluta de
   valuta van `ifrs-full:Assets` en `ifrs-full:ProfitLoss` zonder dimensies in de filing van dat jaar, als beide
   dezelfde valuta dragen. Zonder ESEF is het de `currency_symbol` van `Financials.Income_Statement`, alleen als dat
   jaar het nieuwste jaar in de EODHD-levering is. Anders is zij onbekend: Bevestiging meldt "rekenvaluta onbekend"
   en geen bedrag telt. Het snapshot legt jaar, valuta en bron vast.
2. **Bedragen.** Ondernemingsbedragen verwachten de rekenvaluta. Een bedrag in een andere valuta telt niet;
   Bevestiging meldt "valuta X, rekenvaluta Y" en de combinatie valt terug op een bron in de rekenvaluta. De bruto
   schuld eist de rekenvaluta (`completeness.py:1073`). De valutanotitie van de catalogus (`catalog.py:22`) verwijst
   naar het besluit.
3. **Wisselkoers.** Nieuw begrip `wisselkoers`: rekenvaluta per eenheid noteringsvaluta, `close` van
   `{noteringsvaluta}{rekenvaluta}.FOREX`, dagelijks over 5 jaar zoals de slotkoers. **Marktgegevens** (de laatste
   importrij, na ESEF) haalt de reeks vóór het zoekwerk, alleen als de valuta's verschillen. Het snapshot neemt de
   reeks op, met per koers de gekozen FX-datum.
4. **Marktbegrippen.** Rente, ERP en indexrendement gelden per rekenvaluta; Marktgegevens vraagt ze daarin.
5. **Omrekening, één functie in de rekenkern.** Koers in rekenvaluta = koers × koerseenheid (pence 0,01) ×
   wisselkoers van de handelsdag van die koers. Dat geldt voor P0, de slotkoersen per boekjaareinde (historische
   multiples) en het koersbereik (eerst elke dag omrekenen, dan laagste en hoogste kiezen). Een dividend houdt in
   het snapshot bedrag, valuta en eenheid van zijn bron; de koerseenheid geldt alleen voor koersen. Voor het
   dividendrendement op P0 wordt het dividend eerst hele eenheden van zijn valuta (27,03 pence = 0,2703 GBP). In de
   rekenvaluta deelt het direct door P0; in de noteringsvaluta krijgt het exact de wisselkoers en FX-datum van P0;
   anders is het rendement "niet beschikbaar" met reden. De herkomst noemt oorspronkelijke koers, koerseenheid, valutapaar en beide datums.
   Ontbreekt een wisselkoers, dan is die multiple of P0 "niet beschikbaar" met reden; zonder P0 wordt Eerste analyse
   vóór elke AI-beurt ‘mislukt’ met "Wisselkoers ontbreekt. Importeer Marktgegevens en maak een nieuw snapshot."
6. **Vastleggen.** Blijft: een bedrag heeft een valutacode van drie letters en een document hoort bij het effect of
   is gedeeld. Weg: de geldigheidsregels rond slotkoersvaluta, documentvaluta en begrip in `_record_market`
   (`api.py:1976`) en `record_observation` (`:1851`), en `documents.validity_currency` waar alleen zij hem gebruiken.
7. **Architectuur.** `ARCHITECTURE.md` noemt bij Evidence de rekenvaluta en bij Analytics de omrekening, met een
   link naar het besluit.

Erwin ziet daarna bij Shell in Bevestiging geen valuta-afkeuringen; in Snapshots de rekenvaluta en de wisselkoers.

## Buiten deze opdracht

Jaarcijfers omrekenen, segmentcijfers in vreemde valuta, de valutabescherming bij intrekken
([10](../10-verwijderen-zonder-tegenhouders/spec.md)) en de bron van marktwaarden ([12](../12-marktwaarde-met-url/spec.md)).

## Meetbare acceptatie

- Unit-test bronregel. Normaal: `Assets` en `ProfitLoss` in USD, met meer EUR- dan USD-feiten in de toelichting,
  geven rekenvaluta USD; een EUR-omzet telt niet en meldt "valuta EUR, rekenvaluta USD". Faal: `Assets` in USD en
  `ProfitLoss` in EUR geven "rekenvaluta onbekend".
- Unit-test rekenregel (fictief). Normaal: slotkoers 2.500 pence, wisselkoers 1,25 USD/GBP op de handelsdag en 1,30
  op de latere peildatum: P0 = 31,25 USD; dividend 27,03 pence geeft rendement 1,0812% met de FX-waarneming van P0.
  Faal: zonder wisselkoers op of vóór de handelsdag zijn P0 en rendement "niet beschikbaar"; 1,30 vult niet aan.
  Vervangt de EUR-tests; het aantal testmethoden daalt.
- `sh scripts/check.sh` slaagt, net als de integratietests die `sh scripts/verify-select.sh main` noemt. De bestaande
  Ahold-tests (EUR = EUR, koerseenheid 1) slagen zonder gewijzigde verwachte waarden en zonder wisselkoers.
- Live: Shell netto-omzet 2024 telt als 284 312 mln USD uit ESEF (`ifrs-full:Revenue`, tolerantie 0,5%). De
  wisselkoers op de peildatum is de EODHD-`close` van `EURUSD.FOREX` op de vastgelegde FX-datum (exact).

## Beoordeelbare acceptatie

Een valutaverschil leest als melding bij de waarde. Geen analyse zet een koers naast een waarde in een andere valuta.

## Beschermde invarianten

- Opgeslagen snapshots en runs veranderen niet.
- Marktbegrippen per valuta worden gedeeld tussen ondernemingen met dezelfde rekenvaluta.
- Rekenvaluta gelijk aan noteringsvaluta (Ahold): dezelfde snapshotwaarden en P0 als nu, geen wisselkoers nodig.
- Geen webrequest bij lezen of analyse; wisselkoersen komen alleen uit het snapshot.
- Eén eigenaar per valutataak: Evidence bepaalt de rekenvaluta op één plek; één functie in de rekenkern rekent om.
  Geen catalogusbegrip heeft nog een vaste valuta.

## Acceptatietest eigenaar

`sh scripts/verify-valuta-live.sh --acceptatie` maakt Shell (XAMS, EUR) aan, importeert alle bedrijfsdata en maakt een snapshot op vandaag.
Erwin opent Shell in de acceptatieomgeving en ziet in Bevestiging geen valuta-afkeuringen en netto-omzet 2024 als
telt, en in het snapshot rekenvaluta USD en de wisselkoers EUR → USD met haar datum.
