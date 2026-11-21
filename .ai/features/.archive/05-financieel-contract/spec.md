# Financieel contract voor de rekenkern (opdracht 5)

**Doel:** vóór de eerste financiële code staat op één scherm welke rekenregels van bijlage A
gelden, wanneer ze gebouwd worden en welke skillfunctie ze uitvoert. Opdracht 6 bouwt daar
direct op, zodat Ahold snel een eerste volledige doorrekening krijgt.
**Vereiste kwaliteit:** elke geldige regel noemt zijn bron en een vindplaats bij Damodaran, of
heet "alleen skill"; wat niet geregeld is, heet open.
Geen nieuwe methode, alleen een keuze uit wat er al ligt. Geen rekengeval steunt op een
vervallen regel.
**Aanleiding:** [MVP bijlage A](../../../../project/aimm_mvp.md#bijlage-a--financieel-reken--en-besliscontract)
heet sinds MVP 1.9 historisch. De methode is uitgewerkt, maar er bestaat nog geen enkele
waardering. Daarom vervallen de methodeset in losse bestanden, de gegevenslijst en het
beoordelingspakket uit de eerste versie van deze spec (besluit Erwin, 21 november). Wat
Ahold echt nodig heeft, blijkt uit de eerste doorrekening. Damodaran is de leidende vakbron
([besluit Erwin, 21 november](../../../../project/aimm_mvp.md#eén-financieel-contract)). Specreview 1 (FC-01 tot en met
FC-08) is verwerkt.
**Sluit:** F3.1 deels. **Cyclus:** alleen Markdown, direct op `main`; review door een andere
sessie (`/review-changes`).

## Resultaat

1. **Statustabel bovenaan bijlage A, contractversie 2.0.** De statusregel "historische
   ontwerpuitwerking" maakt plaats voor de bronset: skill `aandeel` 3.57.2
   (`/opt/dev/aim/naslag/aandeel-3.57.2-export.zip`, sha256
   `ccf7b8161904d0399d4f3e0eff58b5c8399f9fbd91d7cea4524821eb5ba23f44`), het
   [herontwerp](../../../../project/price_quality_analysis/herontwerp_kwaliteit_prijs.md), de
   [specificatie](../../../../project/price_quality_analysis/aimm_kwaliteit_prijs_specificatie.md)
   en het [rekenprotocol](../../../../project/price_quality_analysis/skill/rekenprotocol.md), met
   Damodaran als vakbron.
   Daaronder één tabel met per onderdeel A.1–A.14: **geldig**, **gewijzigd**, **vervallen**
   of **open**, de reden in één zin en de bron. Bevat een rij formulegroepen met een andere
   status of een ander bouwmoment (bijvoorbeeld A.7: FCFE nu, FCFF later, multiples in
   opdracht 8), dan krijgt elke groep binnen die rij eigen status, bron en bouwmoment
   (opdracht 6, 8 of later). Een gedateerd besluit van Erwin telt als bron. Een open regel
   krijgt geen bouwmoment. Beslisregels en koopzones vervallen (herontwerp §6; specificatie,
   "Niet overnemen in het rapport"); het rekenwerk blijft. De tekst van A.1–A.14 blijft staan.
2. **Kolom uitvoering.** Per geldige of gewijzigde formulegroep met bouwmoment opdracht 6: de
   functie uit de export die opdracht 6 overneemt (`bestand.py:functie`, volgens de
   [hergebruiktabel](../../../../project/price_quality_analysis/aimm_kwaliteit_prijs_specificatie.md#bijlage-hergebruik-uit-de-skill)),
   alleen als invoer, grootheid en uitkomst gelijk zijn aan de regel in A. Anders **nieuw**,
   eventueel met een bruikbare hulpfunctie. Zo is de omgekeerde toets op omzetgroei (A.11)
   **nieuw**: `reverse_dcf.py:reverse_growth` zoekt groei van een ankerkasstroom.
3. **Koopgrens** (methodebesluit in [MVP §4](../../../../project/aimm_mvp.md#eén-financieel-contract);
   rekenprotocol §4.2). De minimumregel van A.10 vervalt, en daarmee q_mild. Geldig is de
   gewogen koopgrens `K(q) = Σ w_s × K_s(q)` bij de persoonlijke norm, met vier gewichten als
   invoer van de analist (niet negatief, genormaliseerd; nulsom is een fout). K_s blijft zichtbaar als scenarioprijsgrens.
   Financieringsblokkades, buffertekorten en beslissende lacunes blijven aparte poorten die
   K blokkeren. Stress en positielimiet krijgen in de tabel een eigen status en bouwmoment.
4. **Kapitaalkosten en alternatief.** Eén regel in A: k_e volgt
   [rekenprotocol §1.1](../../../../project/price_quality_analysis/skill/rekenprotocol.md#11-ke-bepalen)
   (Rf + bèta × ERP, elk met bron en peildatum). Het alternatief is het impliciete
   indexrendement op dezelfde peildatum, vergeleken met dezelfde rendementsmaat voor het
   aandeel: het impliciete langetermijnrendement uit A.9. Staat alleen de horizon-IRR van het
   aandeel ernaast, dan heet de vergelijking **beperkt vergelijkbaar**. Rf, ERP, bèta en
   indexrendement zijn invoer van de analist met bron, geen catalogusbegrip.
5. **Waarderingsmethoden** (besluit Erwin, 21 november). Eén regel in A, in de rij van A.7:
   - **hoofdroute:** FCFE per blijvend aandeel (A.7 en A.8), voor V0 en P[H]. Wordt D[t] als
     economische uitkeerbaarheid gebruikt, dan heet dat een capaciteitswaardering, naast het
     feitelijke dividendbeleid (A.8);
   - **verkoopprijs:** P[H] uit FCFE is een economische waarde. Als verwachte verkoopprijs in
     het rendement geldt zij alleen met een benoemde verkoopaanname (herontwerp §6). De
     kruistoets zet de impliciete multiple van P[H] naast Aholds eigen historische band; ligt
     zij erbuiten, dan vraagt de verkoopaanname een verklaring. Geen middeling;
   - **kruistoets zonder herwaardering** (A.9): de huidige P/FCFE-verhouding geldt op **H**,
     op de benoemde kasstroombasis van jaar H (besluit Erwin, 21 november). De toepassing op N
     uit A.9 heet in de A.9-rij vervangen; de economische waardering via N blijft apart;
   - **FCFF:** vervalt voor Ahold, omdat de schuldpositie stabiel is. Het wordt pas gebouwd
     bij een aandeel met een wezenlijk veranderende schuldpositie;
   - **K/W en EV/EBITDA:** kruistoets en anker voor de verkoopprijs op H, nooit gemiddeld met
     de hoofdroute (A.7). EV/EBITDA kiest één leasebasis: EV inclusief leaseschuld bij EBITDA,
     of EV zonder leases bij EBITDA na leasekosten;
   - **peers:** later, in opdracht 10; tot dan alleen de eigen historie.
6. **Kolom vakbron.** Per geldige of gewijzigde formulegroep een vindplaats bij Damodaran
   (boek met hoofdstuk, of collegestof of rekenblad met URL en raadpleegdatum), anders
   **alleen skill**. Wijkt de regel af van Damodaran, dan volgt hij Damodaran, of noemt de
   rij de andere vakbron die de afwijking draagt; zonder zo'n bron heet de groep **open**.
7. **Rekengevallen.** De tabel noemt per voorbeeld van A.12 de uitkomst die opdracht 6
   toetst, de vervanging of de reden van uitsluiting. Voorbeeld 4 (€58) steunt op de
   minimumregel en wordt vervangen door een handberekening op de gewogen koopgrens: H = 1,
   gewichten 1/1/1/2, geen dividend, verkoop 55, 88, 110 en 187, q = 10%, financiering
   akkoord. Uitkomst: gewogen verkoop 125,4 en K = 114, zonder advieslabel (een ongewogen
   gemiddelde gaf 100). Voorbeeld 5 toetst
   in opdracht 6 alleen jaarstanden: cash 25 bij buffer 30 is een buffertekort van 5, cash −5
   een financieringstekort van 5. Is alleen de eindstand 20 bekend, dan blijft tussentijdse
   liquiditeit "niet vastgesteld"; een positieve eindstand bewijst haar niet. Eén extra
   rekengeval komt uit een FCFE-rekenblad van Damodaran: invoer en uitkomst (V0 per aandeel)
   overgenomen met bestandsnaam, URL, downloaddatum en sha256, met dezelfde kasstroom-,
   aandelen- en cashbasis als AIMM. Die invoer en uitkomst zijn voor opdracht 6 een
   toegestane onafhankelijke referentie. Het rekenblad staat buiten Git
   in `/opt/dev/aim/naslag/`; de spec van opdracht 6 neemt het geval op.
8. **Eén geldigheidsverklaring.** De MVP-inleiding en §4 (methodebesluit en de alinea over
   bijlage A) verwijzen naar de statustabel in plaats van naar een toekomstige harmonisatie.

## Buiten deze opdracht

Code, catalogus en schema; aparte methodebestanden; de gegevenslijst (volgt uit de eerste
Ahold-doorrekening, opdracht 10); het beoordelingspakket (na opdracht 8); het herschrijven van
de tekst van A.1–A.14; de inhoudelijke beoordeling van F3.1.

## Meetbare acceptatie

1. Bijlage A begint met contractversie 2.0, de bronset met de volledige hash en de
   statustabel. Elk onderdeel A.1–A.14 staat er precies één keer in, met een van de vier
   statussen; elke formulegroep met afwijkende status heeft eigen bron en bouwmoment.
2. Elke uitvoering met een functienaam heeft dezelfde invoer, grootheid en uitkomst als de
   regel; de omgekeerde toets op omzetgroei heet **nieuw**.
3. De A.10-rij noemt de minimumregel vervallen en de gewogen koopgrens geldig. Het vervangende
   voorbeeld 4 geeft K = 114 bij de invoer van Resultaat 7; q_mild is geen invoer meer.
4. De k_e-regel noemt formule, bron, peildatum en dezelfde rendementsmaat aan beide kanten, of
   het label **beperkt vergelijkbaar**.
5. De methoderegel noemt hoofdroute, verkoopaanname met kruistoets op de eigen historie, het
   tijdstip van de kruistoets zonder herwaardering, FCFF, K/W, EV/EBITDA met leasebasis en
   peers, elk met een bron.
6. Elk voorbeeld van A.12 heeft in de tabel een uitkomst, vervanging of uitsluiting; het
   Damodaran-geval heeft invoer, uitkomst, bestandsnaam, URL, datum en sha256.
7. Elke geldige of gewijzigde formulegroep heeft een vakbron met vindplaats, of **alleen
   skill**; een afwijking van Damodaran noemt de vakbron die haar draagt, of heet **open**.
8. Inleiding en §4 van het MVP verwijzen naar de statustabel; nergens in het MVP staat nog
   dat bijlage A historisch of nog te harmoniseren is.
9. Alle relatieve links in de gewijzigde bestanden wijzen naar een bestaand bestand en anker.

## Beoordeelbare acceptatie

- De bouwer van opdracht 6 bepaalt uit de tabel alleen welke regel hij nu bouwt, welke later
  en welke functie hij overneemt, zonder andere documenten te lezen.

## Beschermde invarianten

- Geen code, catalogus of migratie wijzigt.
- Vervallen regels verdwijnen niet stilzwijgend: de tabel noemt ze.
- Geen rekenblad of tekst van Damodaran in Git; alleen formules en de invoer en uitkomst van
  het rekengeval, met bronvermelding.
- De gebruikersnorm komt uit het beslisprofiel (10% voor Erwin); de rekenkern kiest geen
  standaardwaarden, ook geen standaard-k_e of standaardgewichten.

## Acceptatietest eigenaar

1. Erwin loopt de vijf voorbeelden van A.12 langs de tabel. Verwacht: per voorbeeld een
   uitkomst, vervanging of uitsluiting die hij herkent.
2. Erwin rekent het vervangende voorbeeld 4 na. Verwacht: K = 114.
3. Erwin kiest drie regels met een vindplaats bij Damodaran en opent die. Verwacht: de
   formule staat daar.
