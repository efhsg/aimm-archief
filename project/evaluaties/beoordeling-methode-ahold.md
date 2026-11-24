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

## Herbeoordeling op 20 november 2026

Bij de koers van **€34,58** en Erwins persoonlijke rendementsnorm van **10%** doen de
kapitaalkosten het oordeel kantelen zodra ze boven **7,64%** komen. De sectorinschatting
uit [§2](#2-kapitaalkosten) ligt daar in haar geheel boven. Ook de verkoopprijs kan het
oordeel doen kantelen. Met de overige invoer van run 180 ligt de koopgrens bij verkoop
tegen 6,36× onder de koers en bij 6,82× erboven.

| Geval | Aanname | Koopgrens K(q) bij 10% | Vergelijking met €34,58 | Herkomst |
|---|---|---:|---|---|
| Oorspronkelijke run 180 | Kapitaalkosten eigen vermogen 5,97% en economische verkoopprijs | €45,27 | Boven de koers | [Uitvoeringsverslag run 180](../../.ai/features/.archive/08-ahold-keten/implementation/report.md) |
| Alleen andere kapitaalkosten | 8,06–8,70%, met dezelfde economische berekening van de verkoopprijs | €30,40–€32,80 | Gehele band onder de koers. Bij 7,64% is de koopgrens gelijk aan de koers. | [§2](#2-kapitaalkosten) |
| Alleen andere verkoopprijs | 6,36× EV/EBITDA op de peildatum of 6,82× aan de bovenkant van Aholds historische band. Kapitaalkosten blijven 5,97%. | €33,05 bij 6,36× en €36,03 bij 6,82× | 6,36× onder de koers, 6,82× erboven | [§4](#4-verkoop-op-h) en [historische multiples run 180](../../.ai/features/.archive/08-ahold-keten/implementation/report.md#historische-multiples) |

De onderbouwing voor 8,06–8,70% is Damodarans Europese sector *Retail (Grocery and Food)*
van januari 2026, met 34 bedrijven. De ongeleverde bèta van 0,70 (0,75 na kascorrectie)
is herleverd met Aholds verhouding schuld/eigen vermogen van 53–65%, inclusief leases,
en 23% belasting. Dat is de basis voor de bandbreedte in [§2](#2-kapitaalkosten).

De economische verkoopprijs van €55,92 in het basisscenario van run 180 gebruikt diezelfde
5,97% om de genormaliseerde FCFE in de eindfase te kapitaliseren. Een lage kapitaalkostenvoet
verhoogt zo zelf de berekende verkoopprijs. Die prijs kan de 5,97% daarom niet onafhankelijk
bevestigen. [Historische multiples run 180](../../.ai/features/.archive/08-ahold-keten/implementation/report.md#historische-multiples)

Bij 6,36× blijft Ahold op H gewaardeerd tegen de multiple op de peildatum. De 6,82× is de
hoogste waarneming over 2021–2025, in boekjaar 2024. Dat maakt het een historisch haalbare
multiple. Voor toepassing als centrale verkoopaanname ontbreekt een onderbouwing waarom
Aholds winstgevendheid en risicoprofiel op H een waardering aan de bovenkant van die band
dragen. In het negatieve scenario bedraagt het verlies bij €34,58 **19,62%** met de
economische verkoopprijs uit run 180 en **39,7%** bij verkoop tegen **5,54× EV/EBITDA**, de onderkant van de historische band. [§4](#4-verkoop-op-h) en [§6](#6-scenarios)

Op 22 november koos Erwin kₑ 8,36% als centrum met de sectorband en het omslagpunt
ernaast, verkoop op H tegen 6,36× en in het negatieve scenario tegen 5,54× EV/EBITDA. De
tabel hieronder legt de besluiten per voorstel vast; de verwerking staat onder
[Analyse met de besluiten](#analyse-met-de-besluiten-op-24-november-2026). Zonder
[menselijke beoordeling](../opdrachten/beoordeling-methode-ahold.md) blijft het inhoudelijke
deel van F3.1 **niet geverifieerd**.

## Analyse met de besluiten op 24 november 2026

**Antwoord.** Bij €34,58 leveren de besluiten een gewogen rendement van **6,53% per jaar**
over drie jaar. 10% per jaar wordt gehaald tot een koers van **€31,63** (K(q)). Bij de
gekozen stressverkoop van 5,54× vergt 10% bij €34,58 een gewogen verkoopmultiple van
**6,86× EV/EBITDA** buiten het negatieve scenario. Dat ligt boven de hoogste waarneming
van 2021–2025 (6,82×).

| Verkoopmethode | K(q) | Gewogen IRR bij €34,58 | 10% bij €34,58? |
|---|---:|---:|---|
| 6,36× EV/EBITDA, negatief 5,54× (besluit) | €31,63 | 6,53% | Nee |
| 6,82× EV/EBITDA, negatief 5,54× | €34,33 | 9,72% | Nee, €0,25 onder de koers |
| Economische verkoop, kₑ 8,30% | €30,34 | 4,93% | Nee; omslag-kₑ 7,30% ligt onder de sectorband 8,02–8,64% |

**Uitvoering.** Opdracht [Ahold-analyse met de besluiten](../opdrachten/ahold-analyse-besluiten.md),
op `aimm-dev`, rekenversie 3, contractversie 3.0. Snapshot `fd7afd8b-583d-46a6-a427-82bd01351ce7`
(peildatum 20 november 2026, catalogusversie 13, volledig) levert P0 €34,58 (EODHD-slot
20 november) en 881 mln aandelen. Het oudere snapshot `bcf5c4a0` op `aimm-dev` kwam van een
koersimport vóór het slot van 20 november en gaf P0 €34,30 (slot 19 november), 0,8% lager.
Daarom is eerst de EODHD-koersreeks opnieuw geïmporteerd (import `386530f3`, één aanvraag) en
een nieuw snapshot gemaakt. De eerste ouderrun `6b9adc2e` op het oude snapshot is daardoor
vervangen en telt niet mee. Aannamebestanden: het ongewijzigde
[bestand van opdracht 8](../../.ai/features/.archive/08-ahold-keten/ahold-aannames.json) en per
variant alleen de wijzigingen uit de opdracht, elk met besluit en bron als reden; ze leven in
de runs.

### Runs

| Run | Run-ID | Wijziging t.o.v. ouder | kₑ | K(q) | Gewogen IRR | Stressverlies bij P0 | Gewogen omslagmultiple | Omslag-kₑ |
|---|---|---|---:|---:|---:|---:|---:|---:|
| Ouderrun | `1c49a507-80eb-44f7-b4de-aed76f9140a2` | Aannamebestand opdracht 8 | 5,97% | €45,27 | 21,00% | 19,62% | niet van toepassing | niet van toepassing (geen interval) |
| Besluiten | `e3260913-16b9-47ad-a1c5-9439976dd388` | Bèta 1,0367 (kₑ 8,30%, ook eindfase); 6,36× en negatief 5,54×; basismarge 3,7% jaar 1–4; kₑ-interval 4–12% | 8,30% | €31,63 | 6,53% | 39,66% | 6,86× | 7,30% |
| Economisch | `e287bd5e-4355-4c9f-8d7d-9608ba224cce` | Economische verkoop in alle scenario's | 8,30% | €30,34 | 4,93% | 40,86% | niet van toepassing | 7,30% |
| 6,82× | `dd28a5d1-7f51-4752-ae86-95738b2ee368` | 6,82× buiten negatief | 8,30% | €34,33 | 9,72% | 39,66% | 6,86× | 7,30% |
| kₑ laag | `0961d7b0-4002-4fc8-9718-8ab93c66375e` | Op Economisch: bèta 0,70 bij netto D/E 53,25% | 8,02% | €31,38 | 6,22% | 39,01% | niet van toepassing | 7,30% |
| kₑ hoog | `800a8f71-8bc7-4704-a549-2d6cfe7a48e2` | Op Economisch: bèta 0,75 bij bruto D/E 64,82% | 8,64% | €29,17 | 3,43% | 42,95% | niet van toepassing | 7,30% |
| R_E = kₑ | `0fce69bb-ee0a-4b6b-b91f-8113c171fa64` | Op Economisch: R_E 8,30% in plaats van 11% | 8,30% | €29,15 | 3,42% | 41,57% | niet van toepassing | 7,01% |

Waarden uit `aimm analyse toon`, afgerond voor weergave. Alle statussen zijn bruikbaar;
geen K(q) is geblokkeerd. Per scenario in de besluitenrun (K_s en IRR): negatief €16,03 en
−16,44%, bescheiden tegenvaller €30,67 en 5,36%, basis €33,06 en 8,23%, positief €38,90 en
14,79%. De omslagmultiple per scenario is 9,29×, 6,99×, 6,59× en 5,76×.

**Controle.** De ouderrun geeft de waarden van opdracht 8: K(q) €45,27, IRR 21,00%,
stressverlies 19,62% en omslag-omzetgroei −6,33%. In de besluiten- en de 6,82×-run geeft de
jaar-H-brug van `toon` per scenario precies de gekozen multiple terug: (verkoop op H ×
aandelen + bruto schuld − cash − kortlopende beleggingen + minderheidsbelangen) ÷ (EBIT +
afschrijvingen) = 5,54×, 6,36× en 6,82×. `aimm analyse herhaal` op de besluitenrun gaf 0
verschillen.

**Vergelijking met de [herbeoordeling](#herbeoordeling-op-20-november-2026).**

- *Run 180 (€45,27):* de ouderrun reproduceert die waarde exact.
- *Alleen andere kapitaalkosten (€30,40–€32,80 bij 8,06–8,70%):* nu €29,17–€31,38 bij
  8,02–8,64%. De basismarge van 3,7% in jaar 1–4 in plaats van 3,8–4,0% verlaagt de
  koopgrens; de iets lagere kₑ-band door het tarief van 25,8% verhoogt hem.
- *Alleen andere verkoopprijs (€33,05 bij 6,36×, €36,03 bij 6,82×):* nu €31,63 en €34,33.
  Het negatieve scenario verkoopt nu tegen 5,54× (in opdracht 9 van €33,05 naar €32,64) en
  de basismarge is 3,7% (de rest, −€1,01). kₑ raakt K(q) bij multipleverkoop niet (A.3).

### Kernaannames (A.3)

| Kernaanname | Anker | Economische verbinding | Bereik | Keuze | Tegenbewijs | Omslagvoorwaarde |
|---|---|---|---|---|---|---|
| Verkoopmultiple EV/EBITDA op H | 6,36× bij P0 €34,58 op boekjaar 2025 (`toon`, besluitenrun) | Verkoop op H = multiple × EBITDA van jaar H min nettoschuld; samen met de marge bepaalt hij de opbrengst en daarmee K(q) | 5,54–6,82× (eigen band 2021–2025, `toon`) | 6,36×; negatief 5,54× (BMA-03, BMA-04) | De economische P[H] in de basis (€33,36, 6,09×) ligt bij kₑ 8,30% onder de verkoop op H (€35,67); Ahold betaalde voor Tesco 7,2× | Gewogen omslagmultiple 6,86×: boven de top van de eigen band |
| IFRS EBIT-marge | 3,84% in 2025; Q3 2026 4,23% inclusief pensioenbate; IFRS 2023–2025 3,1–3,8% | Prijsdruk en kosten sturen de doorwerking van omzet naar winst, FCFE en EBITDA op H | Jaar 1 2,4% bij aanhoudend volumeverlies tot 4,1% bij vlot herstel | 3,7% in jaar 1–4 van de basis (BMA-06) | Amerikaanse underlying marge daalde in Q3 met 30 bp; prijsondersteuning kan langer nodig zijn | Twee opvolgende rapportages onder 3,4% IFRS-marge op twaalfmaandsbasis na eenmalige baten zetten de marge op het variantpad |
| kₑ | Rf 3,50% (ECB, 19 november), ERP 4,63% (Damodaran, 1 november), sectorbèta 0,70 herleverd tot 1,0367 | Disconteert V0 en kapitaliseert de economische eindwaarde; bij multipleverkoop niet in K(q) | 8,02–8,64% (sectorbèta 0,70–0,75, netto en bruto D/E) | 8,30% (BMA-01) | Eigen regressie: bèta 0,30 (kruistoets, kₑ 5,97%); lage bèta's zijn gangbaar bij defensieve supermarkten | Omslag-kₑ 7,30% (7,01% bij R_E = kₑ): onder de hele band |

Zonder [menselijke beoordeling](../opdrachten/beoordeling-methode-ahold.md) blijft het
inhoudelijke deel van F3.1 **niet geverifieerd**.

## Bevindingen

| ID | Vraag | Bevinding | Materieel | Voorstel | Afhandeling | Wie besliste |
|---|---|---|---|---|---|---|
| BMA-01 | 2 | Centrale bèta uit één eenjaarsregressie (0,30, correlatie ≈0,17) met ongemotiveerde weging; sectorbèta geeft kₑ 8,06–8,70% en K(q) €30–33. | ja | Bottom-up bèta (Damodaran-sector, herleverd met leases) als centrum; eigen regressie als kruistoets. | Besloten: centrale kₑ **8,36%**, bèta 1,05 (ongeleverde sectorbèta 0,70 herleverd met bruto D/E 65% inclusief leases en 23% belasting); de eigen regressie blijft kruistoets. Bijgesteld op 22 november bij de specreview (SR-13): herleveren met het wettelijke tarief van 25,8% geeft bèta 1,0367 en kₑ 8,30%. Verwerkt in besluitenrun `e3260913` (bèta 1,0367, kₑ 8,30%). | Erwin, 22 november 2026 |
| BMA-02 | 2 | Band 4,66–6,70% mengt ongewogen grenzen met een gewogen centrum en sluit de adviesomslag bij 7,64% uit. | ja | Band uit sectorbèta's met D/E-aansluiting; omslag-kₑ tonen (§1.1). | Besloten: band uit de sectorbèta met D/E-aansluiting, met het omslag-kₑ (nu 7,64%) altijd zichtbaar; met 25,8% belasting 8,02–8,64% (was 8,06–8,70%). Verwerkt: kₑ 8,02% in `0961d7b0` en 8,64% in `800a8f71`; omslag-kₑ 7,30% in elke run met interval. | Erwin, 22 november 2026 |
| BMA-03 | 4 | Economische P[H] impliceert 23,1× P/FCFE en 8,38× EV/EBITDA; de verklaring is circulair. | ja | Verkoop op H verankeren in eigen band (≈6,4–6,8×, Tesco 7,2×); economische P[H] als kruistoets. | Besloten: centrale verkoop op H tegen **6,36× EV/EBITDA** (multiple op de peildatum); de economische P[H] blijft kruistoets. Verwerkt in besluitenrun `e3260913` (6,36×); economische P[H] als kruistoets in `e287bd5e`, 6,82× in `dd28a5d1`. | Erwin, 22 november 2026 |
| BMA-04 | 6 | Stresspad verkoopt boven de huidige multiple; verlies 19,62% wordt 40–54% bij marktconforme verkoop. | ja | Stressverkoop op bodem eigen band of P/FCFE. | Besloten: het negatieve scenario verkoopt tegen **5,54× EV/EBITDA**, de bodem van de eigen band 2021–2025. Verwerkt in besluitenrun `e3260913` (negatief 5,54×, stressverlies 39,66%). | Erwin, 22 november 2026 |
| BMA-05 | 3 | Omzetgroei is geen beslissende aanname (omslag −6,33%); kₑ wel en ontbreekt. | ja | kₑ als kernaanname in plaats van omzetgroei. | Besloten: kernaannames worden verkoopmultiple, IFRS EBIT-marge en kₑ. Eerst verving kₑ omzetgroei; bij de specbeoordeling van opdracht 9 bleek dat kₑ en stabiele groei bij verkoop tegen een vaste multiple de koopgrens niet raken, waarna de verkoopmultiple stabiele groei verving. Omzetgroei en stabiele groei blijven opgeslagen invoer. Verwerkt onder [Kernaannames](#kernaannames-a3) met de runs van 24 november. | Erwin, 22 november 2026 |
| BMA-06 | 3 | Basismarge 4,0% IFRS = underlying-niveau, boven IFRS 2023–2025 (3,1–3,8%). | ja | IFRS-underlying-brug of basis 3,6–3,7%. | Besloten: basismarge **3,7% IFRS** in jaar 3–4, tot een aansluiting van underlying naar IFRS iets anders onderbouwt. Bijgesteld op 22 november bij de review van de Ahold-opdracht (AA-06): 3,7% in jaar 1–4, zodat de marge niet in jaar 2 piekt. Verwerkt in besluitenrun `e3260913` (basis 3,7% in jaar 1–4). | Erwin, 22 november 2026 |
| BMA-07 | 3 | R_E 11% geeft eeuwig overrendement; R_E = kₑ kost €5,05 aan K(q). | ja | Gevoeligheid R_E = kₑ standaard tonen. | Besloten: de gevoeligheid R_E = kₑ wordt standaard getoond. Verwerkt in `0fce69bb` (R_E = kₑ 8,30%: K(q) €29,15). | Erwin, 22 november 2026 |
| BMA-08 | 5 | Openingskas bevat €1,176 mld notional pooling; zonder pool geen overtollige kas. Buffer niet afgeleid. | nee | Pool aan beide zijden schrappen; buffer afleiden volgens A.6. | | |
| BMA-09 | 5 | Tesco weglaten is verantwoord (EPS-neutraal, effect −€1,35). | nee | Verwerken bij afronding (opdracht 10). | | |
| BMA-10 | 7 | 881 mln aandelen (EODHD) tegen 865.173.863 bij Ahold; inkoop loopt door. | nee | Aholdstand en inkoop gebruiken. | | |
| BMA-11 | 1 | Leasebetaling €1.944 mln is inclusief rente; hoofdsom ≈ €1,48 mld, model €1,55 mld. | nee | Leasesplitsing (opdracht 10). | | |
| BMA-12 | 2 | AEX-rendement 4,60% ligt onder Rf + ERP (8,13%); fondsdividend zonder inkoop. | nee | Indexkasstroom inclusief inkoop (opdracht 10). | | |
