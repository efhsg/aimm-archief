# Opdracht — Ahold-analyse met de besluiten van 22 november

**Doel:** Erwin ziet bij €34,58 welk rendement over drie jaar zijn
[besluiten](../evaluaties/beoordeling-methode-ahold.md#bevindingen) opleveren, tegen welke
koers 10% per jaar wordt gehaald en welke verkoopmultiple daarvoor nodig is.
**Vereiste kwaliteit:** elke gewijzigde invoer draagt een reden die besluit en bron noemt;
elke uitkomst komt uit een run in AIMM, met run-ID als vindplaats.
**Vereist:** de release van [opdracht 9](../../.ai/features/.archive/09-verkoop-omslag/spec.md) en de
back-uptaak uit de [todo](../aimm_todo.md) (trigger: eerste analyse met blijvende waarde).
**Cyclus:** gebruik van de app, geen bouw en geen test. Op `aimm-dev`, op het Ahold-snapshot
met peildatum 20 november 2026 (ID vóór uitvoering vastleggen). Een agent met toegang tot
`aimm-dev` voert de runs uit na Erwins expliciete akkoord (besluit 22 november). Het
aannamebestand leeft in de run (opdracht 7); in Git staat alleen Markdown op `main`.

## Runs

1. **Ouderrun:** `aimm analyse run` met het ongewijzigde
   [aannamebestand van opdracht 8](../../.ai/features/.archive/08-ahold-keten/ahold-aannames.json).
2. **Besluiten:** `aimm analyse variant` op de ouderrun met deze wijzigingen, elk met reden:
   - `markt.beta` 1,0367: ongeleverde sectorbèta 0,70 (Damodaran Europa, *Retail (Grocery
     and Food)*, januari 2026), herleverd met bruto D/E 64,82% inclusief leases en het
     Nederlandse wettelijke vennootschapsbelastingtarief van 25,8%, met vindplaats; kₑ 8,30%,
     ook als eigenvermogenskosten in de eindfase van alle scenario's (BMA-01, A.8);
   - verkoopaanname EV/EBITDA 6,36× in basis, bescheiden tegenvaller en positief (BMA-03) en
     5,54× in negatief (BMA-04), met kortlopende beleggingen en minderheidsbelangen als
     snapshotverwijzing naar boekjaar 2025;
   - EBIT-marge 3,7% in jaar 1 tot en met 4 van de basis (BMA-06; jaar 1–2 besluit
     22 november, zodat de marge niet piekt);
   - kₑ-zoekinterval 4–12% voor de omslag-kₑ.
3. **Varianten** op de besluitenrun, elk met reden: economische verkoop in alle scenario's
   (BMA-03) en 6,82× buiten negatief. Op die economische variant: kₑ 8,02% en 8,64% (BMA-02:
   0,70 bij netto D/E 53,25% en 0,75 bij bruto D/E, beide met 25,8%) en R_E = kₑ bij 8,30%
   (BMA-07), zodat `toon` alleen het effect van kₑ of R_E laat zien.

## Vastlegging

In de [evaluatie](../evaluaties/beoordeling-methode-ahold.md), onder een nieuwe kop:

- de kernaannames verkoopmultiple, EBIT-marge en kₑ (BMA-05), elk met de zes onderdelen van
  A.3: anker, economische verbinding, bereik, keuze, tegenbewijs en omslagvoorwaarde. Voor de
  marge geldt de rij uit de [aannames van opdracht 8](../../.ai/features/.archive/08-ahold-keten/aannames.md)
  met keuze 3,7%; voor de multiple 6,36× (koers 20 november 2026, boekjaar 2025) als anker,
  5,54–6,82× (2021–2025) als bereik en de gewogen omslagmultiple als omslag; voor kₑ de band en
  de omslag-kₑ;
- per run het run-ID, gewogen K(q), IRR, stressverlies en de omslagpunten;
- bij BMA-01 tot en met BMA-07 de afhandeling "verwerkt" met run-ID; de zin "verwerking in
  een nieuwe Ahold-variant staat nog open" en de cellen "Verwerking open" worden daarbij
  bijgewerkt.

Geeft een stap geen run of een status in plaats van een uitkomst (bijvoorbeeld een
geblokkeerde K(q)), dan blijft de afhandeling open met de foutmelding of status en reden.
Niemand vult een vervangende waarde in.

## Controle

De rekenidentiteiten van opdracht 9 (EV/EBITDA van de verkoop op H, teruggevulde
omslagpunten) zijn bewezen in de live-proef van opdracht 9; deze opdracht maakt daarvoor geen
extra runs. Wel toont `toon` dat de verkoop op H de gekozen multiple heeft. De ouderrun geeft de
`toon`-waarden van opdracht 8 bij gelijke opgeloste invoer. Er is geen onafhankelijke
verwachting voor de besluitenrun: de eerdere narekening ging uit van kₑ 8,36% en 3,7% alleen
in jaar 3–4. De vastlegging vergelijkt de uitkomst wel met de drie gevallen van de
[herbeoordeling](../evaluaties/beoordeling-methode-ahold.md#herbeoordeling-op-20-november-2026)
en verklaart het verschil uit de gewijzigde invoer.

## Acceptatie eigenaar

Erwin leest de nieuwe kop in de evaluatie en kan per verkoopmethode zeggen of 10% per jaar
bij €34,58 haalbaar is.
