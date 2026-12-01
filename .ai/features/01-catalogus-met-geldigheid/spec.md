# Catalogus met geldigheid

**Doel** — Elke informatiebehoefte van een analyse is een begrip in de catalogus, ook als het niet bij één onderneming
hoort. Een marktwaarde leg je één keer per valuta vast; elk aandeel in die valuta krijgt haar in zijn snapshot
([MVP](../../../project/aimm_mvp.md#lokale-bedrijfsdata-als-analysebron), [A.8](../../../project/aimm_mvp.md#statustabel)).

**Vereiste kwaliteit** — Bestaande catalogus, volledigheidscontrole, documenten, handmatige waarneming (F2.9),
snapshotkeuze en routes per effect; geen tweede opslag, route of keuzelogica. Geen zoekbeurt, geen webrequest en geen
Ahold-specifieke code. Nieuwe catalogusversie.

## Resultaat

1. **Geldigheid.** Elk begrip heeft een geldigheid: *onderneming* (alle bestaande begrippen) of *valuta*.
2. **Marktbegrippen.** De catalogus krijgt vijf begrippen met verwachte bron D/H en verplichting O:
   risicovrije rente, ERP en verwacht indexrendement (valuta, eenheid `fractie`, met de naam van de brede index in de reden);
   wettelijk belastingtarief (onderneming, `fractie`) en sectorbèta zonder kascorrectie, ongeleverd (onderneming,
   `verhouding`, met de sector van de bron in de reden). Hun periode is één datum: de dag waarop de bron openbaar was.
3. **Vastleggen.** Via de bestaande routes van een effect: document (PDF of aangeleverde tekst met de URL als herkomst)
   en handmatige waarneming met waarde, document en positie, reden en datum. Een afgeleide waarde noemt haar berekening
   in de reden. Bij geldigheid valuta geldt de waarneming, met haar document, voor elk effect waarvan de notering die
   valuta heeft; elk zo’n effect toont en opent het document. Weiger met reden bij een geldigheid die niet bij het begrip
   past, een fractie van 1 of meer in absolute waarde of een datum na vandaag.
4. **Snapshot.** Application geeft `make_snapshot` de valuta van de notering. Een nieuw snapshot op P neemt per
   marktbegrip de nieuwste waarneming met datum ≤ P, bij gelijke datum de laatst vastgelegde, voor de onderneming of
   die valuta. De volledigheidscontrole toont haar met haar datum, zonder maximale ouderdom.
5. **Gebruik.** Verwijderen of intrekken van een document of waarneming met geldigheid valuta weigert zolang een
   snapshot of keuze van welke onderneming ook haar gebruikt.

## Buiten deze opdracht

Geldigheid per land, een zoekactie voor marktgegevens, verplichtingen per analyseprofiel, maximale ouderdom en de kₑ-band.

## Meetbare acceptatie

- **Eenheidstests.** Bij twee waarnemingen kiest P de nieuwste met datum ≤ P; een latere telt niet; bij gelijke datum
  telt de laatst vastgelegde. Een valutawaarde komt in snapshots van twee ondernemingen in die valuta en niet in een
  andere. Elke weigering uit 3 legt niets vast. Verwijderen uit 5 weigert bij een snapshot van de andere onderneming.
  Bestaande snapshots en hun volledigheid blijven gelijk.
- `sh scripts/check.sh` slaagt.
- **Ahold-ketenstap `marktbegrippen`** (map `01-catalogus-met-geldigheid`). Leg elke waarde vast met document en positie
  en toets ±0,5% ([Kapitaalkosten](../../../project/evaluaties/beoordeling-methode-ahold.md#2-kapitaalkosten)):
  Rf 0,035014 (ECB-rentecurve 19 november 2026, 3,4415% continu, berekening in de reden); ERP 0,0463 (Damodaran,
  1 november 2026, 4,41% + 0,22%); sectorbèta 0,70 (Damodaran Europa, *Retail (Grocery and Food)*, januari 2026);
  tarief 0,258 ([Belastingdienst, vennootschapsbelasting 2026](https://www.belastingdienst.nl/wps/wcm/connect/bldcontentnl/belastingdienst/zakelijk/winst/vennootschapsbelasting/veranderingen-vennootschapsbelasting-2026/));
  indexrendement uit de [ValueTrust European Capital Market Study](https://value-trust.com/images/valuetrust/20251231_European_Capital_Market_Study_Website.pdf#page=13)
  van 31 december 2025. Toets dat een snapshot op 28 november 2026 alle vijf met datum toont en dat een waarneming
  met een datum na P niet telt.

## Beoordeelbare acceptatie

Elke marktwaarde in het snapshot is vanaf haar document en positie terug te vinden, zonder kennis van de code.

## Beschermde invarianten

- Bestaande snapshots, waarnemingen, keuzes, runs en `aimm analyse run` blijven gelijk.
- Verplichte begrippen en de volledigheidsuitkomst van een snapshot veranderen niet.
- Evidence kent geen analyse en geen LLM.

## Acceptatietest eigenaar

`sh scripts/verify-ahold-keten-live.sh --acceptatie` draait `marktbegrippen`. Erwin opent het snapshot en volgt één marktwaarde naar haar document.
