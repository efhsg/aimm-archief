# Rekenkern met kleine gevallen (opdracht 6)

**Doel:** een zuivere rekenkern rekent uit vaste invoer de vier scenario's door tot V0, P[H],
M(q), rendement, koopgrens en blokkades, met de omgekeerde toets. Opdracht 7 slaat runs op,
opdracht 8 voert Ahold erdoor.
**Vereiste kwaliteit:** elke uitkomst volgt een geldige regel met bouwmoment 6 uit de
statustabel van
[bijlage A](../../../project/aimm_mvp.md#bijlage-a--financieel-reken--en-besliscontract)
(contractversie 2.0, opdracht 5). Elk verwacht getal in een test komt uit een handberekening
of uit A.12, of is de vastgelegde uitkomst van het Damodaran-geval in de statustabel; nooit
uit de nieuwe code. De kern kiest geen enkele standaardwaarde.
**Aanleiding:** de methode is uitgewerkt, maar er bestaat geen waardering. De skillfuncties van
3.57.2 zijn rekenkundig gecontroleerd en staan per regel in de statustabel. Specreview 1
(RK-01 tot en met RK-08) is verwerkt; FCFF-voorwerk vervalt (besluit Erwin, 21 november).
**Vereist:** opdracht 5 is afgerond. **Sluit:** F3.2.
**Cyclus:** [lus van PromptManager](../../../.claude/rules/workflow.md#lus-van-promptmanager).

## Resultaat

1. **Module `aimm.analytics`** volgens [ARCHITECTURE → Securities](../../../ARCHITECTURE.md#securities),
   nu alleen `contracts.py` en drie rekenlagen: geen database, FastAPI, netwerk of klok.
   Een import-linter-contract bewaakt dat; geen andere module importeert haar nog.
   - `projection.py`: de jaarbrug (A.4–A.6) met de grootheden die FCFE, liquiditeit en de
     poorten gebruiken;
   - `valuation.py`: één functie per methode, met TV, P[N], V0 en de economische P[H] als
     uitvoer. Een `match` op de methodevelden kiest de functie;
   - `returns.py`: IRR, M(q), scenarioprijsgrenzen, gewogen koopgrens, poorten en de maten
     van A.8–A.9, op D[t] en de gekozen verkoop op H, los van de methode.
2. **Invoer als getypeerde objecten** (`Decimal` voor bedragen), zonder defaultwaarden:
   - P0, H, N (N ≥ H) en de openingsstand: omzet, cash, bruto schuld, aandelen en werkkapitaal;
   - vier scenario's (negatief, bescheiden tegenvaller, basis, positief), elk met een gewicht,
     volledige jaarpaden voor de velden van A.4, een expliciet bufferpad (A.6) en een benoemde
     **verkoopaanname** op H: een bedrag per aandeel, of expliciet de economische P[H];
   - terminale aannames (g, R_E, k_e terminaal, cashbeloningsratio); Rf, bèta, ERP en het
     impliciete indexrendement, elk met bron en peildatum; k_e volgt uit Rf + bèta × ERP;
   - q uit het beslisprofiel, het zoekinterval van de omgekeerde toets, de marges m waarvoor
     een prijs gevraagd wordt, en de lijst beslissende lacunes (met reden, mag leeg zijn);
   - drie verplichte methodevelden: `kasstroombasis: Literal["fcfe"]`,
     `eindfase: Literal["perpetuiteit"]` en `uitkeringsbasis: Literal["beleid", "capaciteit"]`.
     Een ontbrekend verplicht veld is een fout met veldnaam, geen nul.
3. **Uitvoer.** De methode staat in elke uitvoer; `uitkeringsbasis` "capaciteit" geeft het
   label capaciteitswaardering (A.8).
   - Per scenario: jaarbrug; liquiditeit op opening en elk jaarultimo met soort en tekortbedrag,
     en het label "tussentijdse liquiditeit niet vastgesteld"; TV, P[N], V0, economische P[H],
     gekozen verkoop op H, M(q), IRR bij P0, K_s en de aansluitcontroles van A.13 (verwacht,
     berekend, verschil, eenheid, tolerantie).
   - Over de scenario's: gewogen koopgrens K(q) en gewogen IRR uit de op tijdstip gewogen
     ontvangsten en verkoop (A.10). K_s blijft altijd zichtbaar.
   - Poorten (A.6, A.10): een financieringstekort, buffertekort of beslissende lacune blokkeert
     de bruikbare K, ook als een later jaar herstelt. Elke geblokkeerde of conditionele maat
     noemt haar reden. Bij een buffertekort tonen V0, M(q) en IRR conditioneel; bij een
     financieringstekort krijgt een getal de status niet financierbaar. Het label over
     tussentijdse liquiditeit blokkeert alleen als het als beslissende lacune is opgegeven.
   - Maten van A.8–A.9: impliciet langetermijnrendement en de vergelijking met het
     indexrendement op dezelfde peildatum, of "beperkt vergelijkbaar" als het
     langetermijnrendement geen oplossing heeft; benodigde verkoop bij q en bij 0%;
     veiligheidsmarge 1 − P0/V0, opwaarts potentieel V0/P0 − 1 en prijs V0 × (1 − m).
   - Omgekeerde toets (A.11): één uniforme omzetgroei voor jaar 1 tot en met N van het
     basisscenario waarbij V0 = P0. Marges en de capex- en WC-verhoudingen van het pad blijven
     gelijk, zodat investeringen met de omzet meebewegen. Met interval, vaste invoer en
     terugrekening, of "geen oplossing in het interval".
4. **Overgenomen rekenwerk.** Neem de functies uit de kolom uitvoering van de statustabel
   over, ontkoppeld van de modelstructuur en presentatie van de skill. Bij een regel met
   "nieuw" schrijf je de formule uit A. Beslisregels (`expected_advice` en verwante) komen
   niet mee.
5. **`CALCULATION_VERSION = 1`** en de contractversie staan in elke uitvoer.

## Buiten deze opdracht

Opslag, CLI, HTTP en schermen (opdracht 7 en later); FCFF, exitmultiple en de grootheden die
alleen zij gebruiken (NOPAT, operationele cashbelasting, EBITDA); de kruistoets zonder
herwaardering op H, stressverlies en positielimiet (opdracht 8); kostenproxy en subperioden
voor liquiditeit; convenanten; een advieslabel.

## Meetbare acceptatie

1. De geldige voorbeelden van A.12 met bouwmoment 6 slagen binnen de tolerantie van A.13: de
   veertien jaarbruguitkomsten (voorbeeld 1), TV en P[N] (2), V0 en P[2] (3), K = 114
   (vervangend voorbeeld 4), de liquiditeitsklassen (5) en V0 per aandeel van het
   Damodaran-FCFE-geval.
2. Verkoopaanname, in `returns.py`: bij H = 1, P0 = 50, geen dividend, economische P[H] = 80,
   gekozen verkoop 55 en q = 10% blijft P[H] 80 en zijn IRR 10% en M(q) = K_s = 50.
3. Gewogen IRR: bij H = 2, P0 = 100, vier gelijke gewichten, geen dividend en verkopen
   64/64/144/144 is de gewogen verkoop 104 en de gewogen IRR √1,04 − 1 ≈ 1,98%, niet 0%.
   Gewichten 1/1/1/1 en 0,25/0,25/0,25/0,25 geven dezelfde uitkomst.
4. Maten: P0 80 en V0 100 geven marge 20%, opwaarts potentieel 25% en prijs 80 bij m = 20%.
   H = 1, P0 50, geen dividend: benodigde verkoop 55 bij q = 10% en 50 bij 0%. Met P0 gelijk
   aan V0 van A.12 voorbeeld 3 is het impliciete langetermijnrendement 10%.
5. Poorten: openingscash 25 bij buffer 30 geeft op de opening een buffertekort van 5 en
   blokkeert K, ook bij cash 60 in jaar 1; V0 blijft conditioneel zichtbaar. Negatieve cash
   blokkeert K. Een beslissende lacune blokkeert K met haar reden.
6. Faalgevallen, elk met veldnaam of reden: ontbrekende openingsomzet, verkoopaanname of
   bufferpad; ontbrekend scenario of jaarpad; N < H; k_e terminaal ≤ g; een negatief gewicht;
   gewichten met som nul.
7. Invarianten: alleen H wijzigen laat V0 gelijk (A.12 voorbeeld 3); alleen P0 wijzigen laat
   jaarbrug, P[H] en V0 gelijk; alleen q wijzigen laat V0 en P[H] gelijk.
8. Omgekeerde toets: met P0 gelijk aan V0 bij een vooraf gekozen uniforme groei vindt de toets
   die groei binnen de tolerantie; een interval waarin elke V0 onder P0 ligt geeft "geen
   oplossing in het interval".
9. `sh scripts/check.sh` slaagt, met het nieuwe import-linter-contract.

## Beoordeelbare acceptatie

- Elke rekenfunctie noemt in één regel het onderdeel van A dat ze uitvoert.
- Een nieuwe methode voegt een waarde in de `Literal` en één functie in `valuation.py` toe.
  Nieuwe jaarbruggrootheden zijn additief: de bestaande uitkomsten blijven gelijk.

## Beschermde invarianten

- De rekenkern doet geen I/O en kiest geen groei, korting, normalisatie, norm, gewicht of
  verkoopprijs.
- Geen bestaande module, migratie of route verandert.

## Acceptatietest eigenaar

1. De agent draait de rekentests op de branchcode. Verwacht: exit 0; het verslag zet per
   A.12-voorbeeld en per geval uit Meetbaar 2–4 verwacht naast berekend.
