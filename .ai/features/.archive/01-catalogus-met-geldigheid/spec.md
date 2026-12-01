# Catalogus met geldigheid

**Doel** — De catalogus dekt alle analysebehoeften. Snapshots in dezelfde valuta delen eenmaal vastgelegde marktwaarden
([MVP](../../../../project/aimm_mvp.md#lokale-bedrijfsdata-als-analysebron), [A.8](../../../../project/aimm_mvp.md#statustabel)).

**Vereiste kwaliteit** — Hergebruik catalogus, volledigheidscontrole, documenten, F2.9-waarnemingen, snapshot en effectroutes.
Nieuwe catalogusversie. Geen tweede opslag of route. Geen zoekbeurt, webrequest of Ahold-specifieke code.

## Resultaat

1. **Geldigheid.** Elk begrip geldt per *onderneming* (alle bestaande begrippen) of per *valuta*.
2. **Marktbegrippen.** Verwachte bron D/H, verplichting O, periode de publicatiedag. Per valuta gelden risicovrije rente,
   ERP en impliciet indexrendement (`fractie`). Per onderneming gelden wettelijk belastingtarief (`fractie`) en ongeleverde
   sectorbèta zonder kascorrectie (`verhouding`). Noem in de reden de brede index bij indexrendement en de bronsector bij bèta.
3. **Vastleggen.** Bewaar aangeleverde PDF of tekst lokaal met de meegegeven bron-URL. Leg handmatig waarde,
   document met positie, datum en reden met eventuele berekening vast. De bestaande slotkoersnotering bepaalt de valuta
   voor vastleggen, tonen en selecteren. Effecten in die valuta delen de waarneming en tonen en openen haar document.
   Zonder eenduidige notering weigert AIMM valuta-invoer en blijven valutabegrippen leeg, met reden in het dossier.
   Weiger met reden bij onjuiste geldigheid, absolute fractie ≥ 1 of datum na vandaag.
4. **Snapshot.** Een nieuw snapshot op P kiest automatisch per marktbegrip de nieuwste geldige, niet-ingetrokken waarneming
   met datum ≤ P voor onderneming of slotkoersvaluta op P (zie 3). Bij gelijke datum wint de laatst vastgelegde.
   De keuzeroute weigert marktbegrippen met reden. De volledigheidscontrole toont waarde en datum zonder maximale ouderdom.
5. **Gebruik.** Weiger verwijderen of intrekken zonder wijziging zolang een snapshot de valutabron gebruikt.
   Valutawaarnemingen en -documenten blijven bij Aandeel verwijderen staan en verdwijnen alleen via het gewone verwijderpad.

## Buiten deze opdracht

Geldigheid per land, marktgegevens zoeken, verplichtingen per analyseprofiel, maximale ouderdom, kₑ-band en handmatige
bronkeuzes voor marktbegrippen.

## Meetbare acceptatie

- **Eenheidstests.** Toets selectie volgens 4 en behoud van bestaande snapshots met hun volledigheid. Een waarde van vóór P
  staat in de volledigheidscontrole met haar eigen datum. Weigeringen uit 3, valuta-invoer zonder eenduidige
  slotkoersnotering en een keuze voor een marktbegrip leggen niets vast.
- **API-integratietest** (`integration`). Voeg bij geblokkeerd uitgaand verkeer tekst met URL toe vanuit een dossier met
  afwijkende eerste noteringsvaluta. Twee dossiers met dezelfde slotkoersvaluta delen de snapshotwaarneming en tonen en openen
  het document met URL. Bij valutaverschil ontbreekt de waarde. Weiger tonen en openen bij valutaverschil of een gewoon
  document uit een ander dossier. Openen vereist een geldige sessie of sleutel. Rechtstreeks verwijderen en intrekken weigeren zonder
  wijziging bij gebruik in het snapshot van het tweede dossier. Verwijder het brondossier. Ook ongebruikte valutabronnen
  blijven staan. Het tweede dossier neemt de waarneming opnieuw op en opent haar document.
- `sh scripts/check.sh` slaagt.
- **Ahold-ketenstap `marktbegrippen`** (map `01-catalogus-met-geldigheid`). Leg vast volgens 3
  en toets ±0,5% ([Kapitaalkosten](../../../../project/evaluaties/beoordeling-methode-ahold.md#2-kapitaalkosten)):
  Rf 0,035014 (ECB-rentecurve 19 november 2026, 3,4415% continu, berekening in de reden); ERP 0,0463 (Damodaran,
  1 november 2026, 4,41% + 0,22%); sectorbèta 0,70 ([Damodaran Europa](https://pages.stern.nyu.edu/~adamodar/pc/datasets/betaEurope.xls), *Retail (Grocery and Food)*, [volledige gegevensupdate 9 januari 2026](https://pages.stern.nyu.edu/adamodar/New_Home_Page/datacurrent.html));
  tarief 0,258 voor 2026 (Ministerie van Financiën, [tabel 26, tweede schijf](https://open.overheid.nl/documenten/c3d48c04-1009-4ffe-a54b-cebf13427ab5/file#page=22), [gepubliceerd op 17 december 2025](https://www.rijksoverheid.nl/documenten/2025/12/17/belangrijkste-wijzigingen-belastingen-2026));
  impliciet STOXX Europe 600-rendement 0,078 (publicatie 10 maart 2026, [ValueTrust, p. 13](https://value-trust.com/images/valuetrust/20251231_European_Capital_Market_Study_Website.pdf#page=13)).
  Toets alle vijf waarden met datum in het snapshot op 28 november 2026.

## Beoordeelbare acceptatie

Elke marktwaarde in het snapshot is vanaf haar document en positie terug te vinden, zonder kennis van de code.

## Beschermde invarianten

- Bestaande snapshots, waarnemingen, keuzes, runs en `aimm analyse run` blijven gelijk.
- Verplichte begrippen en de volledigheidsuitkomst van een snapshot veranderen niet.
- Evidence kent geen analyse en geen LLM.

## Acceptatietest eigenaar

`sh scripts/verify-ahold-keten-live.sh --acceptatie` draait `marktbegrippen`. Erwin opent het snapshot en volgt één marktwaarde naar haar document.
