# Financieel contract voor de rekenkern (opdracht 5)

**Doel:** vóór de eerste financiële code staat op één scherm welke rekenregels van bijlage A
gelden en welke skillfunctie ze uitvoert. Opdracht 6 bouwt daar direct op, zodat Ahold snel
een eerste volledige doorrekening krijgt.
**Vereiste kwaliteit:** elke geldige regel noemt zijn bron; wat niet geregeld is, heet open.
Geen nieuwe methode, alleen een keuze uit wat er al ligt.
**Aanleiding:** [MVP bijlage A](../../../project/aimm_mvp.md#bijlage-a--financieel-reken--en-besliscontract)
heet sinds MVP 1.9 historisch. De methode is uitgewerkt, maar er bestaat nog geen enkele
waardering. Daarom vervallen de methodeset in losse bestanden, de gegevenslijst en het
beoordelingspakket uit de eerste versie van deze spec (besluit Erwin, 21 november). Wat
Ahold echt nodig heeft, blijkt uit de eerste doorrekening.
**Sluit:** F3.1 deels. **Cyclus:** alleen Markdown, direct op `main`; review door een andere
sessie (`/review-changes`).

## Resultaat

1. **Statustabel bovenaan bijlage A, contractversie 2.0.** De statusregel "historische
   ontwerpuitwerking" maakt plaats voor de bronset: skill `aandeel` 3.57.2
   (`/opt/dev/aim/naslag/aandeel-3.57.2-export.zip`, sha256
   `ccf7b8161904d0399d4f3e0eff58b5c8399f9fbd91d7cea4524821eb5ba23f44`), het
   [herontwerp](../../../project/price_quality_analysis/herontwerp_kwaliteit_prijs.md) en de
   [specificatie](../../../project/price_quality_analysis/aimm_kwaliteit_prijs_specificatie.md).
   Daaronder één tabel met per onderdeel A.1–A.14: **geldig**, **gewijzigd** of **vervallen**,
   de reden in één zin en, bij gewijzigd, waar het nu staat. Beslisregels en koopzones
   vervallen (herontwerp §6; specificatie, "Niet overnemen in het rapport"); het rekenwerk
   blijft. De tekst van A.1–A.14 blijft staan.
2. **Kolom uitvoering.** Per geldige of gewijzigde formulegroep: de functie uit de export die
   opdracht 6 overneemt (`bestand.py:functie`, volgens de
   [hergebruiktabel](../../../project/price_quality_analysis/aimm_kwaliteit_prijs_specificatie.md#bijlage-hergebruik-uit-de-skill)),
   of **nieuw** als er geen is.
3. **Kapitaalkosten en alternatief.** Eén regel in A: k_e volgt
   [rekenprotocol §1.1](../../../project/price_quality_analysis/skill/rekenprotocol.md#11-ke-bepalen)
   (Rf + bèta × ERP, elk met bron en peildatum), en het impliciete indexrendement op dezelfde
   peildatum is de vergelijking met het alternatief. Rf, ERP, bèta en indexrendement zijn
   invoer van de analist met bron, geen catalogusbegrip.
4. **Waarderingsmethoden** (besluit Erwin, 21 november). Eén regel in A, direct onder de
   statustabel:
   - **hoofdroute:** FCFE per blijvend aandeel (A.7 en A.8), voor V0 en P[H]. Wordt D[t] als
     economische uitkeerbaarheid gebruikt, dan heet dat een capaciteitswaardering, naast het
     feitelijke dividendbeleid (A.8);
   - **FCFF:** vervalt voor Ahold, omdat de schuldpositie stabiel is. Het wordt pas gebouwd
     bij een aandeel met een wezenlijk veranderende schuldpositie;
   - **K/W en EV/EBITDA:** kruistoets en anker voor de verkoopprijs op H (herontwerp §6), nooit
     gemiddeld met de hoofdroute (A.7). EV/EBITDA kiest één leasebasis: EV inclusief
     leaseschuld bij EBITDA, of EV zonder leases bij EBITDA na leasekosten;
   - **peers:** later, in opdracht 10; tot dan alleen de eigen historie.
5. **Rekengevallen.** De vijf voorbeelden van A.12 zijn de rekengevallen van opdracht 6. Steunt
   een voorbeeld op een vervallen regel, dan staat dat in de tabel; het voorbeeld vervalt of
   krijgt een handberekening op de geldige regel.

## Buiten deze opdracht

Code, catalogus en schema; aparte methodebestanden; de gegevenslijst (volgt uit de eerste
Ahold-doorrekening, opdracht 10); het beoordelingspakket (na opdracht 8); het herschrijven van
de tekst van A.1–A.14.

## Meetbare acceptatie

1. Bijlage A begint met contractversie 2.0, de bronset met de volledige hash en de
   statustabel; elk onderdeel A.1–A.14 staat er precies één keer in.
2. Elke geldige of gewijzigde formulegroep heeft een uitvoering: een functie die in de export
   bestaat, of **nieuw**.
3. "Historische ontwerpuitwerking" en "nog te harmoniseren" staan niet meer boven bijlage A.
4. De k_e-regel verwijst naar rekenprotocol §1.1.
5. De methoderegel noemt hoofdroute, FCFF, K/W, EV/EBITDA met leasebasis en peers, elk met
   een bron in A, het rekenprotocol of het herontwerp.
6. Alle relatieve links in de gewijzigde bestanden wijzen naar een bestaand bestand en anker.

## Beoordeelbare acceptatie

- De bouwer van opdracht 6 bepaalt uit de tabel alleen welke regel hij bouwt en welke functie
  hij overneemt, zonder andere documenten te lezen.

## Beschermde invarianten

- Geen code, catalogus of migratie wijzigt.
- Vervallen regels verdwijnen niet stilzwijgend: de tabel noemt ze.
- De gebruikersnorm komt uit het beslisprofiel (10% voor Erwin); de rekenkern kiest geen
  standaardwaarden, ook geen standaard-k_e.

## Acceptatietest eigenaar

1. Erwin leest de statustabel. Verwacht: hij herkent elk vervallen onderdeel als bewust
   vervallen.
