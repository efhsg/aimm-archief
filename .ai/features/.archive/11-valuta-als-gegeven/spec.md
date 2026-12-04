# Valuta als gegeven

**Doel** — AIMM volgt het [besluit valuta](../../../../project/aimm_canonical_validatie.md#besluit-valuta-erwin-4-december-2026):
elk dossier rekent in de rekenvaluta en rekent alleen koersen om. Proefgeval Shell rapporteert in USD en noteert in EUR (XAMS).

**Vereiste kwaliteit** — De [principes](../../../../CLAUDE.md#principes) en [testing.md](../../../../.claude/rules/testing.md).
Werkt voor elk aandeel via de bestaande EODHD-`eod`-ophaling (`evidence/api.py:713`) en slotkoersdatumregel (`api.py:2651`).

**Aanleiding.** Vast EUR sluit alle 132 verplichte waarden van Shell uit. Marktbegrippen volgen de noteringsvaluta.
Bèta en historische multiples mengen EUR-koersen met USD-cijfers.

## Resultaat

1. **Rekenvaluta (Evidence, één plek).** Bepaal volgens de besluittabel uit bewaarde ESEF-payload, zonder ophaling
   of catalogusbegrip. Bewaar jaar, valuta en bron in het snapshot. Bevestiging meldt zo nodig "rekenvaluta onbekend".
   Lees snapshots van vóór deze opdracht met noteringsvaluta als rekenvaluta.
2. **Bedragen (besluit 2).** `completeness.py:356` en `:1073` verwachten de rekenvaluta en melden bij afwijking
   "valuta X, rekenvaluta Y". Schrap vaste catalogusvaluta's en verwijs in `catalog.py:22` naar het besluit.
3. **Wisselkoers (besluit 3).** Bij valutaverschil haalt **Marktgegevens** (laatste importrij, na ESEF) telkens
   `wisselkoers` dagelijks over 5 jaar tot de importdatum op zoals Koersen, vóór controle op ontbrekende
   marktbegrippen. Het snapshot bewaart de reeks met FX-datum per koers.
4. **Marktbegrippen (besluit 4).** Vastleggen, delen en selecteren van valutagebonden marktbegrippen en toegang tot
   hun gedeelde bron volgen de rekenvaluta, ook bij Marktgegevens.
5. **Omrekening (besluit 3 en 5, één functie in de rekenkern).** Voor P0, bèta-herlevering, slotkoersen per
   boekjaareinde en koersbereik (dagelijks omrekenen vóór minimum en maximum). Nieuwe analyse toetst de omgerekende
   P0 aan de rekenvaluta van de ouder en behoudt de controle op de herleidbare notering van het aandeel.
   `normalization.py:136` zet `GBX`, `GBp` en `ZAc` om. Bij dividend zonder eigen valuta geldt noteringsvaluta ×
   koerseenheid. Zonder wisselkoers is de waarde "niet beschikbaar" met reden. Zonder P0 wordt Eerste analyse vóór
   elke AI-beurt ‘mislukt’ met "Wisselkoers ontbreekt. Importeer Marktgegevens en maak een nieuw snapshot."
6. **Vastleggen.** Schrap de oude valutageldigheidsregels in `_record_market` en `record_observation`, en
   `documents.validity_currency` waar het alleen die regels dient. Behoud de valutacode van drie letters.
7. **Architectuur.** Noem rekenvaluta bij Evidence en omrekening bij Analytics in `ARCHITECTURE.md`, met link naar het besluit.

Erwin ziet bij Shell in Bevestiging geen valuta-afkeuringen en in Snapshots rekenvaluta en wisselkoers.

## Buiten deze opdracht

Jaarcijfers omrekenen, segmentcijfers in vreemde valuta, een rendementseis per valuta (de eis van het beslisprofiel
geldt in de rekenvaluta), de valutabescherming bij intrekken ([10](../../10-verwijderen-zonder-tegenhouders/spec.md)) en
de bron van marktwaarden ([12](../../12-marktwaarde-met-url/spec.md)).

## Meetbare acceptatie

- Unit-test bronregel. `Assets` en `ProfitLoss` in USD geven USD ondanks meer EUR-feiten in de toelichting.
  EUR-omzet telt niet en meldt "valuta EUR, rekenvaluta USD". Met `ProfitLoss` in EUR volgt "rekenvaluta onbekend".
- Fictieve unit-test vervangt de EUR-tests. Slotkoers 2.500 pence met 1,25 USD/GBP op de handelsdag en 1,30 op de
  latere peildatum geeft P0 31,25 USD en rendement 1,0812% bij 27,03 GBX dividend. Met FX alleen vóór en na de
  handelsdag zijn beide "niet beschikbaar".
- Bestaande integratieproeven. In `test_market_integration.py` delen dossiers met dezelfde rekenvaluta en
  verschillende noteringsvaluta waarde en bron. De deelroute weigert dossiers met een andere rekenvaluta.
  Met FX slaagt Nieuwe analyse bij valutaverschil en bewaart P0 in de rekenvaluta van de ouder.
  Toets bij Eerste analyse opgeslagen P0 en koersinvoer voor historische multiples exact aan de fictieve fixturewaarden.
- `sh scripts/check.sh` en de integratietests uit `sh scripts/verify-select.sh main` slagen. Ahold behoudt dezelfde
  verwachte waarden, zonder wisselkoers.
- Live telt Shell netto-omzet 2024 als 284 312 mln USD uit ESEF (`ifrs-full:Revenue`, tolerantie 0,5%). P0 gebruikt
  exact de EODHD-`close` van `EURUSD.FOREX` op de handelsdag van de slotkoers.

## Beoordeelbare acceptatie

Een valutaverschil leest als melding bij de waarde. Geen analyse zet een koers naast een waarde in een andere valuta.

## Beschermde invarianten

- Opgeslagen snapshots en runs veranderen niet en tonen dezelfde multiples als nu.
- Marktbegrippen per valuta worden gedeeld tussen ondernemingen met dezelfde rekenvaluta.
- Ahold behoudt snapshotwaarden. P0 blijft gelijk bij gelijke reken- en noteringsvaluta en koerseenheid 1.
- Geen webrequest bij lezen of analyse; wisselkoersen komen alleen uit het snapshot.

## Acceptatietest eigenaar

`sh scripts/verify-valuta-live.sh --acceptatie` maakt Shell (XAMS, EUR) aan, importeert alle bedrijfsdata en maakt een snapshot op vandaag.
Erwin opent Shell in de acceptatieomgeving en ziet in Bevestiging geen valuta-afkeuringen en netto-omzet 2024 als
telt, en in het snapshot rekenvaluta USD en de wisselkoers EUR → USD met haar datum.
