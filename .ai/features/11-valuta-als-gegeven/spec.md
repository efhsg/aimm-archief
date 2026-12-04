# Valuta als gegeven

**Doel** — AIMM volgt het [besluit valuta](../../../project/aimm_canonical_validatie.md#besluit-valuta-erwin-4-december-2026):
een dossier rekent in de rekenvaluta, alleen koersen worden omgerekend. Het besluit is de regel; deze spec zegt
alleen waar de code verandert. Proefgeval Shell: cijfers in USD, notering in Amsterdam in EUR.

**Vereiste kwaliteit** — De [principes](../../../CLAUDE.md#principes) en [testing.md](../../../.claude/rules/testing.md).
Werkt voor elk aandeel. EODHD via de bestaande `eod`-ophaling (`evidence/api.py:713`) en de datumregel van de
slotkoers (`api.py:2651`); geen tweede route.

**Aanleiding.** Bedragen staan vast op EUR (`catalog.py:111`, slotkoers `:410`) en een andere valuta is "ongeldig"
(`completeness.py:356`): bij Shell telt 0 van 132 verplichte waarden. Marktbegrippen volgen de noteringsvaluta
(`evidence/api.py:2074`); bèta (`marktinvoer.py:85`) en historische multiples (`use_cases.py:1804`) zetten
EUR-koersen naast USD-cijfers.

## Resultaat

1. **Rekenvaluta (Evidence, één plek).** Bepaald volgens de tabel van het besluit uit de bewaarde ESEF-payload, zonder
   ophaling of catalogusbegrip. Het snapshot legt jaar, valuta en bron vast. Onbekend (besluit 2):
   Bevestiging meldt "rekenvaluta onbekend". Een snapshot van vóór deze opdracht leest als rekenvaluta = noteringsvaluta.
2. **Bedragen (besluit 2).** De verwachte valuta in `completeness.py:356` en `:1073` wordt de rekenvaluta; de
   melding is "valuta X, rekenvaluta Y". Geen catalogusbegrip houdt een vaste valuta; de valutanotitie
   (`catalog.py:22`) verwijst naar het besluit.
3. **Wisselkoers (besluit 3).** Begrip `wisselkoers`, dagelijks over 5 jaar. **Marktgegevens** (laatste importrij,
   na ESEF) haalt de reeks bij elke import tot de importdatum, zoals Koersen, als de valuta's verschillen, vóór de
   controle op ontbrekende marktbegrippen; het snapshot neemt haar op met per koers de FX-datum.
4. **Marktbegrippen (besluit 4).** `evidence/api.py:2074` en Marktgegevens gebruiken de rekenvaluta.
5. **Omrekening (besluit 3 en 5, één functie in de rekenkern).** Voor P0, bèta-herlevering, slotkoersen per
   boekjaareinde en koersbereik (eerst per dag omrekenen, dan laagste en hoogste). Dividend: de normalisatie
   (`normalization.py:136`) zet `GBX`, `GBp` en `ZAc` om; zonder eigen valuta krijgt een dividend noteringsvaluta ×
   koerseenheid. Zonder wisselkoers is die waarde "niet beschikbaar" met reden; zonder P0 wordt Eerste analyse vóór
   elke AI-beurt ‘mislukt’ met "Wisselkoers ontbreekt. Importeer Marktgegevens en maak een nieuw snapshot."
6. **Vastleggen.** Weg: de valutageldigheidsregels in `_record_market` (`api.py:1976`) en `record_observation`
   (`:1851`), en `documents.validity_currency` waar alleen zij hem gebruiken. Blijft: een valutacode van drie letters.
7. **Architectuur.** `ARCHITECTURE.md` noemt bij Evidence de rekenvaluta en bij Analytics de omrekening, met link
   naar het besluit.

Erwin ziet daarna bij Shell in Bevestiging geen valuta-afkeuringen; in Snapshots de rekenvaluta en de wisselkoers.

## Buiten deze opdracht

Jaarcijfers omrekenen, segmentcijfers in vreemde valuta, een rendementseis per valuta (de eis van het beslisprofiel
geldt in de rekenvaluta), de valutabescherming bij intrekken ([10](../10-verwijderen-zonder-tegenhouders/spec.md)) en
de bron van marktwaarden ([12](../12-marktwaarde-met-url/spec.md)).

## Meetbare acceptatie

- Unit-test bronregel. Normaal: `Assets` en `ProfitLoss` in USD, met meer EUR- dan USD-feiten in de toelichting,
  geven USD; een EUR-omzet telt niet en meldt "valuta EUR, rekenvaluta USD". Faal: `Assets` in USD en `ProfitLoss`
  in EUR geven "rekenvaluta onbekend".
- Unit-test rekenregel (fictief). Normaal: slotkoers 2.500 pence, wisselkoers 1,25 USD/GBP op de handelsdag en 1,30
  op de latere peildatum: P0 = 31,25 USD; dividend 27,03 GBX geeft rendement 1,0812%. Faal: zonder wisselkoers op of
  vóór de handelsdag zijn P0 en rendement "niet beschikbaar"; 1,30 vult niet aan. Vervangt de EUR-tests.
- `sh scripts/check.sh` slaagt, net als de integratietests die `sh scripts/verify-select.sh main` noemt. De Ahold-tests
  slagen zonder gewijzigde verwachte waarden en zonder wisselkoers.
- Live: Shell netto-omzet 2024 telt als 284 312 mln USD uit ESEF (`ifrs-full:Revenue`, tolerantie 0,5%). De
  wisselkoers van P0 is de EODHD-`close` van `EURUSD.FOREX` (exact) op de handelsdag van P0, of de laatste FX-dag
  daarvóór binnen de zeven dagen van de slotkoersregel.

## Beoordeelbare acceptatie

Een valutaverschil leest als melding bij de waarde. Geen analyse zet een koers naast een waarde in een andere valuta.

## Beschermde invarianten

- Opgeslagen snapshots en runs veranderen niet en tonen dezelfde multiples als nu.
- Marktbegrippen per valuta worden gedeeld tussen ondernemingen met dezelfde rekenvaluta.
- Rekenvaluta gelijk aan noteringsvaluta (Ahold): dezelfde snapshotwaarden en P0 als nu.
- Geen webrequest bij lezen of analyse; wisselkoersen komen alleen uit het snapshot.

## Acceptatietest eigenaar

`sh scripts/verify-valuta-live.sh --acceptatie` maakt Shell (XAMS, EUR) aan, importeert alle bedrijfsdata en maakt een snapshot op vandaag.
Erwin opent Shell in de acceptatieomgeving en ziet in Bevestiging geen valuta-afkeuringen en netto-omzet 2024 als
telt, en in het snapshot rekenvaluta USD en de wisselkoers EUR → USD met haar datum.
