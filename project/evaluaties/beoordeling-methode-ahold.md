# Beoordeling methode en Ahold-waardering

**Beoordelaar:** Claude Opus 5.5 (`claude-opus-5-5`), in de rol van beoordelaar
jaarrekeninganalyse en waardering. LLM-beoordeling; vervangt volgens kennisborging niet de
menselijke beoordeling van F3.1.
**Datum:** 22 november 2026. **Getoetste versie:** `main` op `97afd6a`, run 180, peildatum
20 november 2026, P0 €34,58. **Opdracht:** [beoordeling-methode-ahold](../opdrachten/beoordeling-methode-ahold.md).

**Oordeel.** De methode deugt: FCFE per blijvend aandeel met leases als financiering en
gescheiden V0, P[H] en K(q) is een consistente Damodaran-opzet, en de jaarbrug sluit aan op de
bronnen. De Ahold-waardering deugt nog niet als koopsignaal: 21,00% IRR en K(q) €45,27 rusten
op kₑ 5,97% uit één eenjaarsbèta, terwijl Damodarans sectorbèta kₑ 8,1–8,7% geeft en het
oordeel al bij kₑ 7,64% kantelt. Eerst moeten kₑ bottom-up en de verkoop op H marktverankerd
worden; de overige punten veranderen K(q) met hooguit €5.

**Werkwijze.** Ik heb de rekenbrug (A.4, A.7, A.8) nagebouwd uit `ahold-aannames.json`; die
reproduceert V0, P[H], K_s, IRR en K(q) van alle scenario's op de cent. Alle eigen cijfers
hieronder komen uit die nabouw. Geopend en op de vindplaats gecontroleerd: Q3 2026-rapport,
Q4 2025-rapport, jaarverslag 2025, Tesco-persbericht, drie Andra-pagina's, ECB-API,
Damodarans homepage en zijn bètabestanden Europa en Global (januari 2026). Niet geopend: het
obligatiebericht van 5 november en de AEX-bronnen. Geen code, tests of EODHD-aanvragen.

## 1. Methode

Passend. Leases zijn consequent financiering. De schuldvoet 3,7% × €19,747 mld = €731 mln sluit
aan op €465 mln leaserente plus €261 mln betaalde rente in 2025 (Q4 2025, p. 13 en 17).
D&A €3.733 mln, capex €2.564 mln, belasting 649/2.895 en SBC €70 mln kloppen op de vindplaats.
De leasebetaling van €1.944 mln is inclusief rente (jaarverslag 2025, p. 259, grondslagen kasstroomoverzicht);
de hoofdsom is dus circa €1,48 mld, niet €1,55 mld. Dat is klein en conservatief. Core-FCFE
€2,1 mld valt samen met Aholds verwachte vrije kasstroom 2026 van circa €2,1 mld
(managementverwachting, Q3 p. 1). De zwakte zit niet in de opzet, maar in twee vrije
invoerkeuzes: kₑ en de verkoopaanname (vraag 2 en 4).

## 2. Kapitaalkosten

Niet verdedigbaar als centrale waarde. Rf (ECB 19 november: 3,4415% continu = 3,5014%) en ERP
(Damodaran 1 november: 4,41% + 0,22%) kloppen; de 22 bp volgt Damodarans eigen aanwijzing voor
een defaultvrije Rf. De bèta niet. Andra meet 0,30 bij 23% eigen en 13% marktvolatiliteit:
correlatie circa 0,17 over één jaar met een eigen koersval van 28%. De weging 2/3–1/3 heeft
geen onderbouwing; protocol §1.1 vraagt bij een onstabiele regressie een sectorgemiddelde,
gecorrigeerd voor financiering. Damodaran Europa, Retail (Grocery and Food), 34 bedrijven:
ongelevered 0,70 (kasgecorrigeerd 0,75). Herleverd op Aholds D/E van 53–65% met 23% belasting
geeft dat bèta 0,98–1,12 en kₑ **8,06–8,70%**. Dan is K(q) €30,4–32,8 en de gewogen IRR
5,0–7,9%. Het verslag zelf toont dat de markt bij de basiskasstromen 8,54% verwacht.
De band 4,66–6,70% gebruikt ongewogen peerbèta's rond een gewogen centrum; consistent gewogen
is hij 5,82–7,17%. Carrefour ontleverd (D/E 169%) geeft bèta 0,11: de peerwaarnemingen zijn
ruis. Tegenbewijs: lage bèta's voor defensieve supermarkten komen vaak voor; ook bij bèta 0,8
(kₑ 7,21%) blijft K(q) €36,77 boven P0, bij 0,9 niet meer.

## 3. Kernaannames

Gedeeltelijk. Anker, bereik en omslagvoorwaarden zijn concreet en waarneembaar. Maar omzetgroei
draagt het oordeel niet: de omgekeerde toets vraagt −6,33% per jaar om V0 op P0 te brengen.
kₑ draagt het oordeel wel en ontbreekt als kernaanname (A.3). De basismarge van 4,0% IFRS in
jaar 3–4 is het underlying-niveau. IFRS-marges waren 3,2%, 3,1% en 3,8% in 2023–2025, underlying
4,0% (jaarverslag 2025, p. 46); Ahold verwacht voor 2026 een underlying marge "approaching
4.0%" (Q3 p. 1). De variant van 3,4% kost 4,29 procentpunt. R_E 11% houdt eeuwig overrendement
boven kₑ vast; met R_E = kₑ daalt K(q) naar €40,22 en de IRR naar 16,07%.

## 4. Verkoop op H

De economische verkoopprijs is als leidende verkoopprijs niet verdedigbaar. P[H] €55,92
impliceert 23,1× P/FCFE en 19,5× K/W, tegen 14,0× vandaag. De verklaring in het verslag, de
kapitalisatie tegen 5,97%, is de lage kₑ zelf. De P/FCFE-verkoop is te streng als enige anker
(gewogen IRR 3,79%, K(q) €29,45). Marktverankerd: EV/EBITDA 6,36× (P0-niveau) geeft gewogen IRR
8,22% en K(q) €33,05; 6,82× (top eigen band) 11,63% en €36,03. Ahold betaalt voor Tesco 7,2×
LTM EBITDA (persbericht, feit); dat steunt hooguit een verkoop rond 7×, niet 8,38×.

## 5. Weglatingen

Tesco buiten de scenario's laten is verantwoord: ondernemingswaarde €1,2 mld, verwacht
EPS-neutraal in jaar 1, afronding Q4 2027 (persbericht bevestigt). Een proxy van €1,0 mld kas eruit en
€0,5 mld leaseschuld erbij kost €1,35 aan K(q). De kasbuffer van €2,5 mld is niet afgeleid
(A.6). Belangrijker: van €3,523 mld kas is €1,176 mld notional cash pooling met een gelijk
bedrag in de kortlopende schuld (Q3 toelichting 8, p. 21, dezelfde vindplaats). Zonder pool is
de kas €2,347 mld en de overtollige kas nul; K(q) daalt dan €1,08.

## 6. Scenario's

De gewichten zijn redelijk en niet beslissend: 20/30/40/10 geeft K(q) €41,59. Het stresspad
stresst de bedrijfsvoering, niet de waardering. Negatief verkoopt bij 2,4–2,6% marge op 27,6×
P/FCFE en 6,59× EV/EBITDA, boven het huidige 6,36×. Het verlies bij P0 is 19,62% in de run, maar
39,7% bij 5,54× EV/EBITDA (bodem eigen band), 41,2% bij kₑ 8,36% en 54,1% bij P/FCFE 14,02×.

## 7. Prioriteit

Effect op K(q) €45,27, van groot naar klein: (1) gedateerde kₑ-invoer met sectorbèta en
leaseaansluiting, tot −€14,9; (2) underlying WPA per jaar voor een K/W-band als verkoopanker,
−€9 tot −€16 via vraag 4; (3) R_E en margedrivers na het incident, −€4 tot −€5 elk;
(4) kas-, buffer- en aandelenbrug, ±€1; (5) Tesco, −€1,35; (6) leasesplitsing, klein.

## Bevindingen

| ID | Vraag | Bevinding | Materieel | Voorstel | Afhandeling | Wie besliste |
|---|---|---|---|---|---|---|
| BMA-01 | 2 | Centrale bèta uit één eenjaarsregressie (0,30, correlatie ≈0,17) met ongemotiveerde weging; sectorbèta geeft kₑ 8,06–8,70% en K(q) €30–33. | ja | Bottom-up bèta (Damodaran-sector, herleverd met leases) als centrum; eigen regressie als kruistoets. | | |
| BMA-02 | 2 | Band 4,66–6,70% mengt ongewogen grenzen met een gewogen centrum en sluit de adviesomslag bij 7,64% uit. | ja | Band uit sectorbèta's met D/E-aansluiting; omslag-kₑ tonen (§1.1). | | |
| BMA-03 | 4 | Economische P[H] impliceert 23,1× P/FCFE en 8,38× EV/EBITDA; de verklaring is circulair. | ja | Verkoop op H verankeren in eigen band (≈6,4–6,8×, Tesco 7,2×); economische P[H] als kruistoets. | | |
| BMA-04 | 6 | Stresspad verkoopt boven de huidige multiple; verlies 19,62% wordt 40–54% bij marktconforme verkoop. | ja | Stressverkoop op bodem eigen band of P/FCFE. | | |
| BMA-05 | 3 | Omzetgroei is geen beslissende aanname (omslag −6,33%); kₑ wel en ontbreekt. | ja | kₑ als kernaanname in plaats van omzetgroei. | | |
| BMA-06 | 3 | Basismarge 4,0% IFRS = underlying-niveau, boven IFRS 2023–2025 (3,1–3,8%). | ja | IFRS-underlying-brug of basis 3,6–3,7%. | | |
| BMA-07 | 3 | R_E 11% geeft eeuwig overrendement; R_E = kₑ kost €5,05 aan K(q). | ja | Gevoeligheid R_E = kₑ standaard tonen. | | |
| BMA-08 | 5 | Openingskas bevat €1,176 mld notional pooling; zonder pool geen overtollige kas. Buffer niet afgeleid. | nee | Pool aan beide zijden schrappen; buffer afleiden volgens A.6. | | |
| BMA-09 | 5 | Tesco weglaten is verantwoord (EPS-neutraal, effect −€1,35). | nee | Verwerken bij afronding (opdracht 10). | | |
| BMA-10 | 7 | 881 mln aandelen (EODHD) tegen 865.173.863 bij Ahold; inkoop loopt door. | nee | Aholdstand en inkoop gebruiken. | | |
| BMA-11 | 1 | Leasebetaling €1.944 mln is inclusief rente; hoofdsom ≈ €1,48 mld, model €1,55 mld. | nee | Leasesplitsing (opdracht 10). | | |
| BMA-12 | 2 | AEX-rendement 4,60% ligt onder Rf + ERP (8,13%); fondsdividend zonder inkoop. | nee | Indexkasstroom inclusief inkoop (opdracht 10). | | |
