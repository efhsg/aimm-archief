# Rekenkern met kleine gevallen (opdracht 6)

**Doel:** een zuivere rekenkern rekent uit vaste invoer de vier scenario's door tot V0, P[H],
M(q), rendement, koopgrens en blokkades, met de omgekeerde toets. Opdracht 7 slaat runs op,
opdracht 8 voert Ahold erdoor.
**Vereiste kwaliteit:** elke uitkomst volgt een geldige regel uit de statustabel van
[bijlage A](../../../project/aimm_mvp.md#bijlage-a--financieel-reken--en-besliscontract)
(contractversie 2.0, opdracht 5). Elk verwacht getal in een test komt uit een handberekening
of uit A.12, of is de vastgelegde uitkomst van het Damodaran-geval in de statustabel; nooit
uit de nieuwe code. De kern kiest geen enkele standaardwaarde.
**Aanleiding:** de methode is uitgewerkt, maar er bestaat geen waardering. De skillfuncties van
3.57.2 zijn rekenkundig gecontroleerd en staan per regel in de statustabel.
**Vereist:** opdracht 5 is afgerond. **Sluit:** F3.2.
**Cyclus:** [lus van PromptManager](../../../.claude/rules/workflow.md#lus-van-promptmanager).

## Resultaat

1. **Module `aimm.analytics`** volgens [ARCHITECTURE → Securities](../../../ARCHITECTURE.md#securities),
   nu alleen `contracts.py` en drie rekenlagen: geen database, FastAPI, netwerk of klok.
   Een import-linter-contract bewaakt dat; geen andere module importeert haar nog.
   - `projection.py`: de jaarbrug (A.4–A.6). Per jaar levert ze alle grootheden die een
     waarderingsmethode kan vragen: FCFE en D[t], en ook NOPAT, operationele cashbelasting,
     D&A, capex, ΔWC, EBITDA, schuld, cash en aandelen. Een nieuwe methode verandert de
     jaarbrug dus niet;
   - `valuation.py`: één functie per methode, met dezelfde paden en voeten als invoer en
     TV, P[N], V0 en P[H] als uitvoer. Een `match` op de methodevelden kiest de functie; geen
     register, basisklasse of formule in configuratie;
   - `returns.py`: IRR, M(q), scenarioprijsgrenzen, gewogen koopgrens, blokkades en de kruistoetsen, op D[t] en P[H],
     los van de methode die ze opleverde.
2. **Invoer en uitvoer als getypeerde objecten** (`Decimal` voor bedragen):
   - invoer: P0, H, N (N ≥ H), openingsstand (cash, bruto schuld, aandelen, werkkapitaal),
     vier scenario's (negatief, mild, basis, positief), elk met een gewicht en volledige jaarpaden voor de
     velden van A.4, terminale aannames (g, R_E, k_e terminaal, cashbeloningsratio), k_e met
     Rf, bèta en ERP, en het beslisprofiel (q en het ernstige stresspad). Twee verplichte methodevelden: `kasstroombasis: Literal["fcfe"]` en
     `eindfase: Literal["perpetuiteit"]` (methoderegel van opdracht 5). Een ontbrekend
     verplicht veld is een fout met veldnaam, geen nul;
   - de methode staat in elke uitvoer;
   - uitvoer per scenario: jaarbrug, liquiditeitsstatus per jaar (A.6, alleen jaarstanden,
     met het label "tussentijdse liquiditeit niet vastgesteld"), TV, P[N], V0, P[H], M(q),
     IRR bij P0, scenarioprijsgrens K_s, de bindende of blokkerende voorwaarde en de aansluitcontroles
     van A.13 (verwacht, berekend, verschil, tolerantie);
   - over de scenario's: gewogen koopgrens K(q) en gewogen IRR uit de gewogen kasstromen
     (rekenprotocol §4.2), geblokkeerd bij een gefaalde poort;
   - plus de omgekeerde toets (A.11): de basisomzetgroei waarbij V0 = P0, met zoekinterval
     en terugrekening, of "geen oplossing in het interval";
   - plus de kruistoets zonder multiple-expansie (A.9): P[H] en IRR als de huidige
     P/FCFE-multiple op H blijft gelden, naast de fundamentele P[H].
3. **Overgenomen rekenwerk.** Neem de functies uit de kolom uitvoering van de statustabel
   over, ontkoppeld van de modelstructuur en presentatie van de skill. Bij een regel met
   "nieuw" schrijf je de formule uit A. Beslisregels (`expected_advice` en verwante) komen
   niet mee.
4. **`CALCULATION_VERSION = 1`** en de contractversie staan in elke uitvoer.

## Buiten deze opdracht

Opslag, CLI, HTTP en schermen (opdracht 7 en later); de waarderingsfuncties voor FCFF en
exitmultiple (de jaarbrug levert hun grootheden wel); tussentijdse liquiditeit per kwartaal; convenanten; een advieslabel.

## Meetbare acceptatie

1. De geldige voorbeelden van A.12 slagen binnen de tolerantie van A.13: de veertien
   jaarbruguitkomsten (voorbeeld 1), TV en P[N] (2), V0 en P[2] (3), de gewogen koopgrens
   K = 114 (vervangend voorbeeld 4 uit de statustabel), de liquiditeitsklassen (5) en V0
   per aandeel van het Damodaran-FCFE-geval uit de statustabel.
2. Per regel één faalgeval met handberekende of benoemde uitkomst: negatieve cash blokkeert
   de koopgrens; k_e terminaal ≤ g geeft een ongeldige eindfase; N < H wordt geweigerd; een
   ontbrekend scenario of jaarpad wordt geweigerd.
3. Invarianten als test, geparametriseerd over elke methodecombinatie in de `Literal`s, zodat
   een nieuwe methode ze vanzelf moet halen: alleen H wijzigen laat V0 gelijk (A.12
   voorbeeld 3); alleen P0 wijzigen laat jaarbrug, P[H] en V0 gelijk; alleen q wijzigen laat
   V0 en P[H] gelijk.
4. De jaarbrug van A.12 voorbeeld 1 levert ook NOPAT, EBITDA en de FCFF-componenten, met
   handberekende waarden.
5. De omgekeerde toets rekent terug: met de gevonden groei is V0 gelijk aan P0 binnen de
   tolerantie. De kruistoets zonder multiple-expansie past de verhouding toe op H: bij H = 2,
   N = 3, P/FCFE 10, FCFE per aandeel 2 op H en 4 op N en geen overtollige cash is P[H] 20,
   niet 40.
6. `sh scripts/check.sh` slaagt, met het nieuwe import-linter-contract.

## Beoordeelbare acceptatie

- Elke rekenfunctie noemt in één regel het onderdeel van A dat ze uitvoert.
- Geen defaultwaarde in een invoerobject, ook niet voor de methodevelden.
- Een nieuwe methode vraagt alleen een waarde in de `Literal`, één functie in
  `valuation.py` en haar rekengevallen; `projection.py` en `returns.py` blijven gelijk.
  Bij FCFF hoort daar de dubbele-routetoets van A.13 bij.

## Beschermde invarianten

- De rekenkern doet geen I/O en kiest geen groei, korting, normalisatie of norm.
- Geen bestaande module, migratie of route verandert.

## Acceptatietest eigenaar

1. De agent draait de rekentests op de branchcode. Verwacht: exit 0; het verslag zet per
   A.12-voorbeeld verwacht naast berekend.
