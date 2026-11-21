# Uitvoeringsverslag rekenkern — run 178

Gebouwd vanuit broncommit `8d57df018b3640f9b04827ab5b4ebd094dce379f`. De SHA-256
van de [specificatie](../spec.md) is gecontroleerd en komt overeen met de door Erwin
geaccepteerde versie `f31532c95b1e205441d2383b7a4f1af6434e7c6c1befd478cb4313c803bd89b4`
(10.894 bytes).

## Herstel op checkpoint 194ea169

| Bevinding | Uitvoering | Bewijs |
|---|---|---|
| R1-F1 · Omgekeerde toets | Alleen aan een intervalgrens telt één Decimal-stap op de schaal van P0 als afrondingsruis. De terugrekening toont V0 op volledige precisie en toetst de aansluiting volgens A.13. | `test_omgekeerde_toets_vindt_bovengrens_bij_afrondingsruis` vindt exact 0% en houdt bij P0 50,00000001 hetzelfde interval zonder oplossing. `test_omgekeerde_toets_varieert_omzet_en_herinvestering` bevestigt de binnenoplossing en het oorspronkelijke interval zonder oplossing. |
| R1-F2 · Klokimports | Import Linter laat imports onder `TYPE_CHECKING` buiten de importgraaf. De uitzondering voor `datetime` uit `contracts.py` is verwijderd. De expliciete datumvelden behouden het type `date`. | De schone pakketkopie slaagt. De pakketkopie met `from datetime import datetime` en `datetime.now()` in `contracts.py` faalt op de gemelde import. De rekentest met afwijkende indexdatum blijft slagen. |
| R1-F3 · Aansluitcontroles | Per scenario herberekent dezelfde economische route V0 en P[H] bij wijziging van alleen q of P0. De prijsvariant vergelijkt ook de volledige jaarbrug en liquiditeit, inclusief de stromen en aandelen uit inkoop en uitgifte. Elke poort toetst afzonderlijk of de koopgrens is geblokkeerd wanneer haar oorzaak aanwezig is. | `test_a12_voorbeeld_3_horizon_en_invarianten` controleert de velden in alle vier scenario's. `test_tekort_op_opening_blijft_blokkeren_na_herstel`, `test_financieringstekort_na_h_blokkeert_ook_bij_gewicht_nul` en `test_beslissende_lacune_is_aparte_poort` bewijzen de afzonderlijke blokkades. |
| R1-F4 · Marktgegevens | De CAPM-validatie controleert elk verplicht marktgegeven vóór de inspectie van zijn velden en noemt het ontbrekende gegeven in de fout. | `test_ontbrekende_marktgegevens_melden_veldnaam` controleert rf, beta, erp en indexrendement, telkens voor het ontbrekende object en de ontbrekende waarde, bron of peildatum. |

## Herstel op checkpoint f3bf8a15

| Bevinding | Uitvoering | Bewijs |
|---|---|---|
| R2-F1 · Grensvergelijking omgekeerde toets | De vaste ruis van één Decimal-stap is weg. Aan elke intervalgrens rekent de toets V0 − P0 opnieuw op dubbele precisie (68 cijfers), inclusief k_e uit CAPM. Op 34 cijfers stapelt afronding over jaarbrug, TV en disconto zich op tot meer dan één stap van P0. Op 68 cijfers blijft die opgestapelde fout vele ordes onder één stap van P0 op 34 cijfers. Een verschil binnen die stap betekent V0 = P0. Een groter verschil heeft op 68 cijfers een betrouwbaar teken. Binnen het interval zoekt de toets ongewijzigd op 34 cijfers. | `test_omgekeerde_toets_vindt_bovengrens_bij_afrondingsruis` draait nu beide Review-gevallen met interval [−10%, 0%]: het geval van twee jaar uit R1-F1 en het geval van zes jaar uit R2-F1. Beide vinden exact 0%. Bij P0 50,00000001 blijft er geen oplossing in het interval. Op checkpoint f3bf8a15 gaf het zesjarige geval "geen oplossing in het interval", met een op 34 cijfers berekende V0 van 49,99999999999999999999999999999998. |
| R2-F2 · Importgrenzen onder `TYPE_CHECKING` | `exclude_type_checking_imports` is uit `pyproject.toml` verwijderd. Imports onder `TYPE_CHECKING` tellen daardoor weer mee in elk contract. `contracts.py` importeert `datetime` niet meer. De peildata zijn getypeerd met het eigen contracttype `Datum` (jaar, maand, dag). Een runtime-import van `datetime` in `contracts.py` breekt het Analytics-contract. | De importproef op vijf pakketkopieën staat hieronder. `test_marge_en_indexvergelijking` slaagt met een afwijkende `Datum`. |

### Importproef R2-F2

| Kopie | Verwacht | Berekend |
|---|---|---|
| Ongewijzigd | Exit 0, 12 contracten gehouden | Exit 0, 12 contracten gehouden |
| `analytics.contracts` → `securities.contracts` onder `TYPE_CHECKING` | Exit 1, Analytics-contract gebroken | Exit 1, "Analytics rekent uitsluitend met het eigen contract en pure standaardmodules" BROKEN |
| `application.use_cases` → `analytics.api` onder `TYPE_CHECKING` | Exit 1, afnemerscontract gebroken | Exit 1, "Analytics heeft nog geen afnemers in AIMM" BROKEN |
| `application.use_cases` → `securities.adapters.postgres` onder `TYPE_CHECKING` | Exit 1, adaptergrens gebroken | Exit 1, "Alleen application/bootstrap.py importeert de concrete adapters" en "Use-cases importeren geen bootstrap of adapters" BROKEN |
| Runtime `from datetime import datetime` en `datetime.now()` in `analytics.contracts` | Exit 1, Analytics-contract gebroken | Exit 1, overtreding `aimm.analytics.contracts -> datetime` |

## Herstel op checkpoint c0b6f561

| Bevinding | Uitvoering | Bewijs |
|---|---|---|
| R3-F1 · Precisie van de omgekeerde toets | De hele omgekeerde toets rekent nu op één precisie, dubbel de rekenprecisie (68 cijfers): k_e uit CAPM, de geldige zoekgrenzen, de grenswaarden, het zoeken binnen het interval en de terugrekening. Een zoekgrens die op 68 cijfers geldig is, wordt dus ook op 68 cijfers gewaardeerd. Alleen de ruisgrens aan de intervalgrenzen blijft één stap van P0 op 34 cijfers. De regel dat de terminale winst positief moet zijn (A.7) blijft de zoekgrens bepalen. Daarmee vervalt de zin uit R2-F1 dat de toets binnen het interval op 34 cijfers zoekt. | `test_omgekeerde_toets_vindt_oplossing_naast_grens_van_geldige_eindfase` draait het geval uit Review #2619 via `bereken` en vindt 31,6153846% met terugrekening naar P0 = 1. Op checkpoint c0b6f561 faalt dezelfde test met `ArithmeticError` op `api.py:486`. De gevallen uit R1-F1 en R2-F1 vinden nog exact 0%, en bij P0 50,00000001 blijft er geen oplossing in het interval. |

## Herstel op checkpoint d5d3f90d

| Bevinding | Uitvoering | Bewijs |
|---|---|---|
| R4-F1 · Open grens van de geldige eindfase | De grens waar NI_norm = 0 is open (A.7): daar bestaat geen V0. De toets houdt die afgeleide grens apart van de opgegeven intervalgrenzen. Alleen een opgegeven grens is gesloten en mag een verschil binnen één stap van P0 op 34 cijfers als V0 = P0 tellen. Op het laatste geldige punt naast NI_norm = 0 telt alleen het teken van V0 − P0. Dat punt is zelf nooit een oplossing op grond van een nulverschil. Een gevonden oplossing moet daarna nog de terugrekening binnen de A.13-tolerantie halen. | `test_omgekeerde_toets_neemt_open_grens_van_eindfase_niet_als_oplossing` draait het geval uit Review #2626 via `bereken`: geen oplossing in het interval. Op checkpoint d5d3f90d faalt dezelfde test, met groei 0,25000…00006 (68 cijfers). In hetzelfde geval vindt P0 = 2 nog groei 3,11/12 met een geslaagde terugrekening. R3-F1, de twee oplossingen op 0% en Meetbaar 8 slagen ongewijzigd. |

## Herstel op checkpoint 92235f09

| Bevinding | Uitvoering | Bewijs |
|---|---|---|
| R5-F1 · Koersvergelijking naast de open grens | De toets vergelijkt V0 en P0 niet meer als verschil van twee afgeronde bedragen op tijdstip 0. `valuation.koersverschil` rent dividenden en aankoopprijs op naar tijdstip N met één factor (1 + k_e) en telt daar de eindwaarde en de overtollige cash bij op. Die som bevat geen deling en is exact. Een positieve eindwaarde (A.7) verdwijnt dus niet in de afronding van een disconto. De som heeft het teken van V0 − P0, omdat de schaal aandelen × (1 + k_e)^N positief is. De afbakening van het interval, het zoeken in deelintervallen en de zoekhalvering gebruiken alle drie deze ene vergelijking. De eis NI_norm > 0 blijft strikt en bepaalt nog steeds het geldige zoekgebied. De aparte regel uit R4-F1 voor een nulverschil op het laatste geldige punt is vervallen: dat punt heeft nu een exact teken. De ruisgrens van één stap van P0 blijft alleen gelden aan een opgegeven intervalgrens. | `test_omgekeerde_toets_vergelijkt_exact_naast_open_grens_van_eindfase` draait de driejaarsreeks uit Review #2633 via `bereken`: bij P0 = 100 geen oplossing in het interval. Op checkpoint 92235f09 faalt dezelfde test met groei 0,25000…00125 (68 cijfers) en status bruikbaar. In hetzelfde interval vindt P0 = 133,41216 / 1,331 groei 30% met een geslaagde terugrekening. R1-F1 tot en met R4-F1 en Meetbaar 8 slagen ongewijzigd. |

## Herstel op checkpoint 38fad5dc

| Bevinding | Uitvoering | Bewijs |
|---|---|---|
| R6-F1 · Bevestiging met de gewone waardering | Eén regel beslist of een gevonden groei een oplossing is (stuurbericht van Erwin, 21 november). Het zoeken op 68 cijfers levert alleen een kandidaat. De toets herwaardeert het basisscenario bij die groei met `_economisch_scenario` en de k_e van `bereken`. Dat is de route en de precisie (34 cijfers) van elk gewoon scenario. De groei is alleen een oplossing bij een geldige eindfase (A.7), dus een beschikbare V0, en bij \|V0 − P0\| binnen de tolerantie van A.13. Die V0 staat in de terugrekening. In elk ander geval meldt de toets "geen oplossing in het interval". De terugrekening op 68 cijfers uit R3-F1 is vervallen. `koersverschil` heet geen exacte vergelijking meer: het dividend per aandeel is een afgerond quotiënt, dus het teken wijst alleen een kandidaat aan. Het zoeken zelf is ongewijzigd. | `test_omgekeerde_toets_verwerpt_groei_zonder_geldige_gewone_waardering` draait het geval uit R6-F1 via `bereken`: bij P0 = 100 geen oplossing in het interval. Op checkpoint 38fad5dc faalt dezelfde test: de toets geeft groei 0,25000…0051 (68 cijfers) met status bruikbaar, terwijl de gewone waardering daar NI_norm = 0 en geen V0 geeft. In hetzelfde interval vindt P0 = 363,204 / 3,63 groei 30% met een geslaagde terugrekening. De testhulp `_omgekeerde_toets` toetst de regel bij elke gevonden groei: de gewone waardering via `bereken` geeft NI_norm > 0 en een V0 binnen de A.13-tolerantie van P0, en de terugrekening bevat precies die V0. De hulp draait voor R3-F1 tot en met R6-F1, de twee oplossingen op 0% en Meetbaar 8. Op het checkpoint falen daarop ook de twee gevallen op 0%: de terugrekening bevatte daar 50,000…0 en 49,999…9 op 68 cijfers, niet de V0 van de gewone waardering. |

## Herstel op checkpoint 950ab330

De oude zoeker (hellingbegrenzing, 68 cijfers, afgeleide geldige grens, één kandidaat) is
vervangen door de zoekmethode van Resultaat 3 in de geaccepteerde spec. `_omgekeerde_toets`
waardeert elk roosterpunt van 0,5 procentpunt vanaf de ondergrens en altijd de bovengrens
met `_economisch_scenario` en de k_e van `bereken`: dezelfde route en precisie (34 cijfers)
als elk scenario. Een punt zonder V0 (ongeldige eindfase, A.7) telt niet. Elk punt met
\|V0 − P0\| binnen de A.13-tolerantie is een bevestigde oplossing. Tussen opeenvolgende
punten met geldige eindfase en een strikte tekenwissel van V0 − P0 halveert `_halveer` met
diezelfde waardering; een midden zonder V0 levert geen kandidaat. Ook naast een bevestigd
roosterpunt halveert de toets elke strikte tekenwissel (R9-F1), zonder ruisdrempel (R10-F1).
Pas na de halvering telt een kandidaat niet apart als hij hetzelfde nulpunt weergeeft als een
bevestigd roosterpunt; zie "Herstel op checkpoint cea444a5". De toets
doorloopt altijd het hele rooster, ook na een afgewezen kandidaat. De uitvoer bevat het nieuwe
veld `aantal_oplossingen` en meldt de kleinste bevestigde groei met haar terugrekening, of
"geen oplossing in het interval" bij nul. `koersverschil`, `waardehelling`, `groeihellingen`
en `Helling` waren alleen voor de oude zoeker en zijn verwijderd.

| Bevinding | Uitvoering | Bewijs |
|---|---|---|
| R8-F1 · Doorzoeken na afwijzing | Het rooster loopt altijd tot en met de bovengrens; een afgewezen kandidaat beëindigt niets. | `test_omgekeerde_toets_zoekt_door_na_afgewezen_kandidaat` (R7-F1, via `bereken`) vindt 45% met terugrekening naar 100 en 1 oplossing. Dezelfde invoer op een kopie van checkpoint 950ab330 gaf "geen oplossing in het interval" (`/tmp/r7.py`, terminaluitvoer). Sinds R9-F2 gebruikt de test de invoer van R6-F1 met de wijzigingen uit Review #2648. |
| R8-F2 · Rooster en A.13 aan de grenzen | Geen eigen precisiedrempel meer aan de grenzen; elk punt toetst met de tolerantie van A.13. | `test_omgekeerde_toets_vindt_bovengrens_bij_afrondingsruis`: bij P0 50,00000001 en interval [−10%, 0%] vinden R1-F1 en R2-F1 nu 0% met 1 oplossing; verschil 1·10⁻⁸ ligt binnen 1·10⁻⁸ × 50,00000001. De oude test eiste hier geen oplossing; die verwachting is volgens R8-F2 omgedraaid. |
| R8-F3 · Aantal bevestigde oplossingen | `OmgekeerdeToets.aantal_oplossingen` (contracts.py). | Meetbaar 8 telt 1 (10%), het interval [0%, 5%] telt 0. De testhulp `_omgekeerde_toets` eist bij elk geval aantal > 0 precies als er een groei is. |
| R8-F4 · R7-F1 via `bereken` en verslag | Nieuwe test en regels in "Meetbaar 2–4 en 8". | Zie de tabel hieronder. |

`test_omgekeerde_toets_begint_pas_bij_geldige_eindfase` had P0 0,10: de wortel (10,11%) ligt
dan tussen het ongeldige roosterpunt 10% en het geldige punt 10,5%, met V0 > P0 op elk geldig
punt. De voorgeschreven methode halveert alleen tussen twee geldige punten en vindt die wortel
dus niet. De test gebruikt nu P0 = 1: roosterpunten tot en met 10% tellen niet, 11% geeft V0
0,909 en 11,5% 1,364, en de toets vindt 11,1%.

## Herstel op checkpoint a2de27bc

| Bevinding | Uitvoering | Bewijs |
|---|---|---|
| R9-F1 · Halveren naast een bevestigd roosterpunt | `_omgekeerde_toets` slaat een tekenwissel niet meer over omdat een roosterpunt ernaast bevestigd is. De ruisdrempel `_ruis` (10⁻⁹) die hier dubbeltelling voorkwam, is bij R10-F1 vervallen. | `test_omgekeerde_toets_vindt_raakpunt_binnen_interval`: P0 198,790001 geeft via `bereken` 3 bevestigde oplossingen en 9,9% als kleinste, terugrekening 198,790001. Meetbaar 8 en R7-F1 houden 1 oplossing. |
| R9-F2 · R7-F1 met de voorgeschreven invoer | De test neemt de R6-F1-invoer over met EBIT-marges 2,7% en 0,16%, capexratio's 0% en 2,86% en cashcorrecties 96,875 en 257,46875. | `test_omgekeerde_toets_zoekt_door_na_afgewezen_kandidaat`: 45%, terugrekening 100 en 1 oplossing; handberekening (100,54 × 1,10 + 251,542 + 0,864) / 3,63 = 100. Zie "Verwacht en berekend". |

## Herstel op checkpoint cea444a5

| Bevinding | Uitvoering | Bewijs |
|---|---|---|
| R10-F1 · Ruisdrempel sloeg halveringen over | `_ruis` en het gebruik van `ABS_TOLERANTIE` in `api.py` zijn verwijderd. `_omgekeerde_toets` halveert elke strikte tekenwissel van V0 − P0 tussen twee geldige roosterpunten. Elke kandidaat wordt bevestigd met de gewone waardering en de A.13-tolerantie. De gemelde groei is de kleinste van alle bevestigde kandidaten. Samenvoegen gebeurt pas na de halvering en raakt alleen het aantal. | `test_omgekeerde_toets_vindt_raakpunt_binnen_interval`: P0 198,7900000001 geeft via `bereken` 3 bevestigde oplossingen, 9,999% als kleinste en terugrekening 198,7900000001. Met de `api.py` van checkpoint cea444a5 faalt dezelfde test met groei 0,100 en 1 oplossing (terminaluitvoer). R9-F1 houdt 3 oplossingen, Meetbaar 8 en R7-F1 houden er 1. |

**Samenvoegregel.** Een bevestigde halveringskandidaat telt niet apart als aan alle drie de
voorwaarden is voldaan (`_zelfde_nulpunt` en de lus in `_omgekeerde_toets`):

1. een grens van het gehalveerde deelinterval is zelf een bevestigd roosterpunt;
2. dat roosterpunt heeft aan zijn andere kant geen tweede strikte tekenwissel;
3. de groei van roosterpunt en kandidaat sluit aan binnen de A.13-tolerantie
   (`controle`, eenheid fractie).

Voorwaarde 2 houdt een roosterpunt tussen twee nulpunten apart: het is geen van beide. Zo
blijven 9,999%, 10% en 10,001% drie oplossingen. Twee halveringskandidaten voegen nooit
samen, want ze komen uit verschillende tekenwissels. De regel gebruikt geen eigen drempel.

Waarom Meetbaar 8 zonder samenvoegen 2 zou tellen: de test geeft P0 = 230 / 1,10 op 28
cijfers. V0 bij 10% wijkt daar 9·10⁻²⁷ van af, dus het echte nulpunt ligt 5·10⁻²⁹ boven het
roosterpunt. De halvering vindt dat punt met verschil 0. Beide punten zijn bevestigd en
geven één nulpunt weer.

Gevolg voor de gemelde groei: ligt de halveringskandidaat onder het roosterpunt, dan is hij
de kleinste bevestigde groei. R7-F1 meldt daarom 0,4499999999999999999999999999994951 in
plaats van 0,450, en de gevallen met P0 133,41216 / 1,331 en 363,204 / 3,63 melden
0,29999999999999999999999999658 en 0,29999999999999999999999998269. Alle drie liggen binnen
de A.13-tolerantie van 45% en 30%, en de terugrekening is daar exact P0.

## Gedrag en bewijs

| Eis | Uitvoering | Bewijs in `test_analytics.py` |
|---|---|---|
| Getypeerde, expliciete invoer en één publieke ingang | `api.bereken` valideert de verplichte methodevelden, de vier scenariorollen, alle jaar- en bufferwaarden en de eindige decimalen. Marktbronnen en peildata zijn verplichte velden. CAPM leidt k_e af. Uitvoer vermeldt methode, contract 2.0 en rekenversie 1. | `test_ongeldige_of_ontbrekende_invoer_meldt_veldnaam`, `test_a12_damodaran_fcfe`, `test_marge_en_indexvergelijking` |
| Jaarbrug en waardering | A.4–A.5 verbinden openingssaldi, winst en fysieke stromen met eindcash, schuld, aandelen en dividend. A.7–A.8 berekenen de terminale FCFE en disconteren de uitkeringen en eindwaarde per blijvend aandeel. Capaciteit keert elk jaar dividend boven de buffer uit. | `test_a12_voorbeeld_1_jaarbrug`, `test_a12_voorbeeld_2_eindwaarde`, `test_a12_voorbeeld_3_horizon_en_invarianten`, `test_a12_damodaran_fcfe`, `test_sbc_budget_en_compensatie_naast_externe_emissie`, `test_capaciteit_telt_vrije_cash_eenmaal` |
| Verkoop, rendement en koopgrens | De benoemde verkoopaanname bepaalt de horizonontvangst voor IRR, M(q) en K_s. K(q) weegt K_s. De gewogen IRR gebruikt de gewogen ontvangsten per tijdstip. | `test_verkoopaanname_en_totaalverlies`, `test_a12_voorbeeld_4_vervangende_koopgrens`, `test_gewogen_irr_en_koopgrens_op_tijdstip` |
| Liquiditeit en blokkades | A.6 classificeert opening en elk jaarultimo tot en met N. Een tekort werkt door in de status van de scenariomaten en blokkeert K, ook na herstel of bij gewicht nul. Beslissende lacunes en ongeldige eindfasen blokkeren K met een reden. | `test_a12_voorbeeld_5_liquiditeit`, `test_tekort_op_opening_blijft_blokkeren_na_herstel`, `test_financieringstekort_na_h_blokkeert_ook_bij_gewicht_nul`, `test_beslissende_lacune_is_aparte_poort`, `test_ongeldige_eindfase_blokkeert_waarde_en_koopgrens` |
| Aanvullende maten en aansluitingen | Benodigde verkoop bij q en 0%, marge, margeprijs en potentieel volgen A.9. Het langetermijnrendement gebruikt de capaciteitsreeks met perpetuïteit. De indexvergelijking toetst de peildatum. De controles leggen onder meer jaarbrug, eindfase, horizonidentiteit, IRR, norm en gewogen K vast met verwacht, berekend, verschil, eenheid en tolerantie. | `test_marge_en_indexvergelijking`, `test_verkoopaanname_en_totaalverlies`, `test_a12_voorbeeld_1_jaarbrug`, `test_a12_voorbeeld_3_horizon_en_invarianten`, `test_gewogen_irr_en_koopgrens_op_tijdstip` |
| Omgekeerde toets | De zoeker varieert uitsluitend de uniforme omzetgroei van Basis. Het jaarmodel herrekent capex en werkkapitaal met hun vaste omzetverhoudingen. Het resultaat bevat het interval, de vaste invoer en de terugrekening. De toets doorloopt het rooster van 0,5 procentpunt plus de bovengrens en halveert bij tekenwissels tussen geldige punten. Een oplossing is een groei waarbij de gewone waardering een geldige eindfase en een V0 binnen de A.13-tolerantie van P0 geeft. De uitvoer telt de bevestigde oplossingen en meldt de kleinste. | `test_omgekeerde_toets_varieert_omzet_en_herinvestering`, `test_omgekeerde_toets_vindt_raakpunt_binnen_interval`, `test_omgekeerde_toets_begint_pas_bij_geldige_eindfase`, `test_omgekeerde_toets_vindt_oplossing_naast_grens_van_geldige_eindfase`, `test_omgekeerde_toets_neemt_open_grens_van_eindfase_niet_als_oplossing`, `test_omgekeerde_toets_vergelijkt_exact_naast_open_grens_van_eindfase`, `test_omgekeerde_toets_verwerpt_groei_zonder_geldige_gewone_waardering`, `test_omgekeerde_toets_zoekt_door_na_afgewezen_kandidaat` |
| Modulegrens en overname | Het import-linter-contract beperkt uitgaande imports tot Analytics zelf en de benodigde pure standaardmodules. Een tweede contract bewaakt de afwezigheid van afnemers binnen AIMM. De vastgelegde deelberekeningen uit skill 3.57.2 zijn verwerkt met Decimal, vaste jaarultimo’s en de AIMM-contracten. De functies verwijzen naar hun onderdeel in bijlage A. | `lint-imports` in laag 1, importproef met opzettelijke overtredingen, onderstaande rekencijfers |

## Verwacht en berekend

De verwachte bedragen komen uit bijlage A, de vastgelegde Damodaran-referentie
of de handberekeningen in de tests. Berekende waarden staan hieronder afgerond
voor leesbaarheid. De [rekentestlog](../../../../../artifacts/06-rekenkern-pytest.log)
bevat de ongeronde uitkomsten.

### A.12 voorbeeld 1 — jaarbrug

| Grootheid | Verwacht | Berekend |
|---|---:|---:|
| Omzet | 1.050 | 1.050 |
| EBIT | 157,5 | 157,5 |
| EBT | 154,9 | 154,9 |
| Belasting | 38,725 | 38,725 |
| Nettowinst | 116,175 | 116,175 |
| D&A | 31,5 | 31,5 |
| SBC | 21 | 21 |
| ΔWC | 5 | 5 |
| CFO | 163,675 | 163,675 |
| Cash-FCF | 111,175 | 111,175 |
| Cash-FCFE | 101,175 | 101,175 |
| Eindschuld | 90 | 90 |
| Eindaandelen | 100,5 | 100,5 |
| Dividend | 50,5875 | 50,5875 |
| Dividend per aandeel | 0,503358209 | 0,503358208955 |
| Eindcash | 160,5875 | 160,5875 |
| Ruimte op jaarultimo | 110,5875 | 110,5875 |

### A.12 voorbeelden 2–5 en Damodaran

| Geval | Grootheid | Verwacht | Berekend |
|---|---|---:|---:|
| 2 | Genormaliseerde winst | 100 | 100 |
| 2 | FCFE volgend jaar | 85 | 85 |
| 2 | TV | 1.214,285714286 | 1.214,285714286 |
| 2 | P[N] | 12,642857143 | 12,642857143 |
| 3 | TV[3] | 37,50 | 37,50 |
| 3 | V0 | 33,148009016 | 33,148009016 |
| 3 | P[2] | 35,909090909 | 35,909090909 |
| 4 | K_s | 50 / 80 / 100 / 170 | 50 / 80 / 100 / 170 |
| 4 | Gewogen verkoop | 125,40 | 125,40 |
| 4 | Gewogen koopgrens | 114 | 114 |
| 5 | Cash 25 bij buffer 30 | Buffertekort 5 | Buffertekort 5 |
| 5 | Cash −5 | Financieringstekort 5 | Financieringstekort 5 |
| 5 | Cash 20 bij buffer 20 | Toereikend, tekort 0 | Toereikend, tekort 0 |
| 5 | Dekking van tussentijdse liquiditeit | Niet vastgesteld | Niet vastgesteld |
| Damodaran | k_e, D[1], FCFE[2] | 13,05%, 2,8885, 3,06181 | 13,05%, 2,8885, 3,06181 |
| Damodaran | V0 per aandeel | 40,97163120567375 | 40,97163120567376 |

### Meetbaar 2–4 en 8

| Geval | Grootheid | Verwacht | Berekend |
|---|---|---|---|
| 2, verkoop 55 | Economische P[H], gekozen verkoop | 80, 55 | 80, 55 |
| 2, verkoop 55 | IRR, M(q), K_s | 10%, 50, 50 | 10%, 50, 50 |
| 2, verkoop 0 | Economische P[H], gekozen verkoop, M(q), K_s | 80, 0, 0, 0 | 80, 0, 0, 0 |
| 2, verkoop 0 | IRR en aansluiting | −100%, totaalverlies. n.v.t. | −100%, totaalverlies. n.v.t. |
| 3, gehele gewichten | Dividend jaar 1, dividend jaar 2, verkoop | 10, 0, 110 | 10, 0, 110 |
| 3, gehele gewichten | Gewogen IRR en K | 10% en 100 | 10% en 100 |
| 3, gewichten 0,25 | Dividend jaar 1, dividend jaar 2, verkoop | 10, 0, 110 | 10, 0, 110 |
| 3, gewichten 0,25 | Gewogen IRR en K | 10% en 100 | 10% en 100 |
| 4, P0 80 en V0 100 | Veiligheidsmarge, potentieel, prijs bij 20% | 20%, 25%, 80 | 20%, 25%, 80 |
| 4, P0 50 zonder dividend | Benodigde verkoop bij 10% en bij 0% | 55 en 50 | 55 en 50 |
| 4, capaciteit A.12 voorbeeld 3 | Impliciet langetermijnrendement, verschil met index van 8% op dezelfde datum | 10%, 2 procentpunt | 10%, 2 procentpunt |
| 4, afwijkende indexdatum | Indexvergelijking | Niet vergelijkbaar | Niet vergelijkbaar |
| 8, interval [0%, 20%] | Groei, terugberekende V0 en aantal oplossingen | 10%, 230 / 1,10 en 1 | 10% (0,100), 209,0909090909090909090909090909091 en 1 |
| 8, pad bij gevonden groei | EBIT, capex, ΔWC, D[1], P[1] | 22, 11, 1, 10, 220 | 22, 11, 1, 10, 220 |
| 8, interval [0%, 5%] | Oplossing en aantal | Geen oplossing in het interval, 0 | Geen oplossing in het interval, 0 |
| R1-F1, interval [−10%, 0%] | D[1], D[2], P[2] | 9,27, 2, 48,303 | 9,27, 2, 48,303 |
| R1-F1, P0 50 | Groei, terugberekende V0 en aantal | 0%, 50 en 1 | 0%, 49,99999999999999999999999999999999 en 1 |
| R1-F1, P0 50,00000001 (R8-F2) | Groei, terugberekende V0 en aantal | 0%, 50 en 1 | 0%, 49,99999999999999999999999999999999 en 1 |
| R2-F1, interval [−10%, 0%] | D[1] tot en met D[5], D[6], P[6] | 6,49, 0, 44,9937411 | 6,49, 0, 44,9937411 |
| R2-F1, P0 50 | Groei en terugberekende V0: (6,49 × 6,71561 + 44,9937411) / 1,771561 = 88,57805 / 1,771561 | 0%, 50 en 1 | 0%, 49,99999999999999999999999999999998 en 1 |
| R2-F1, P0 50,00000001 (R8-F2) | Groei, terugberekende V0 en aantal | 0%, 50 en 1 | 0%, 49,99999999999999999999999999999998 en 1 |
| R3-F1, interval [−20%, 50%] | Groei, met x = 1 + groei: NI_norm = 31x − 18x − 17 = 13x − 17 (positief vanaf groei 4/13 ≈ 30,77%), geen dividend of overtollige cash, V0 = (13x − 17) / 0,10 / 1,10 = 1, dus groei = 4,11 / 13 | 31,6153846% | 31,6153846% (0,3161538461538461538461538461538464), 1 oplossing |
| R3-F1, P0 1 | NI_norm, TV en terugberekende V0 | 0,11, 1,10 en 1 | 0,11, 1,10 en 1,00000000000000000000000000000 |
| R4-F1, interval [−20%, 50%] | Met x = 1 + groei: NI_norm = 32x − 20x − 15 = 12x − 15 (nul bij groei 25%, die grens is open), dividend 1,10 en eindcash 0, dus V0 = (1,10 + (12x − 15) / 0,10) / 1,10 = 1 + (12x − 15) / 0,11 | — | — |
| R4-F1, P0 1 | Oplossing: V0 > 1 bij elke geldige groei | Geen oplossing in het interval | Geen oplossing in het interval |
| R4-F1, P0 2 | Groei uit 12x − 15 = 0,11, dus groei = 3,11 / 12, en terugberekende V0 | 25,9166667% en 2 | 25,9166667% (0,2591666666666666666666666666666672) en 2,00000000000000000000000000000, 1 oplossing |
| R5-F1, interval [−20%, 50%] | Met x = 1 + groei: EBIT en capex elk 0,128x^t, schuldrente 0,25 per jaar, eindcash 131,30 − 0,75 − 130,55 = 0, NI_norm = 0,128x³ − 0,25 (nul bij groei 25%, die grens is open). Op tijdstip 3: 5 × 1,21 + 15 × 1,10 + 110,55 = 133,10 = 100 × 1,331, dus V0 = 100 + (1,28x³ − 2,5) / 1,331 | — | — |
| R5-F1, P0 100 | Oplossing: V0 > 100 bij elke geldige groei | Geen oplossing in het interval | Geen oplossing in het interval |
| R5-F1, pad met 30% groei | D[1], D[2], D[3], eindcash, NI_norm = 0,281216 − 0,25, TV | 5, 15, 110,55, 0, 0,031216, 0,31216 | 5, 15, 110,55, 0, 0,031216, 0,31216 |
| R5-F1, pad met 30% groei | V0 = (133,10 + 0,31216) / 1,331 = 133,41216 / 1,331 | 100,2345304282 | 100,2345304282 (100,2345304282494365138993238166792) |
| R5-F1, P0 133,41216 / 1,331 | Groei en terugberekende V0 | 30% en 100,2345304282 | 30% (0,2999999999999999999999999965791520) en 100,2345304282 (100,2345304282494365138993238000000), 1 oplossing |
| R6-F1, interval [−20%, 50%] | Met x = 1 + groei: EBIT en capex elk 0,16x^t, schuldrente 0,25 per jaar, vrije cash 100,25 − 0,25 = 100 en 253,25 − 0,25 = 253 over drie aandelen, eindcash 0, NI_norm = 0,16x² − 0,25 (nul bij groei 25%, die grens is open). Op tijdstip 2: 100 × 1,10 + 253 = 363 = 3 × 100 × 1,21, dus V0 = 100 + (1,6x² − 2,5) / 3,63 | — | — |
| R6-F1, P0 100 | Oplossing: V0 > 100 bij elke geldige groei | Geen oplossing in het interval | Geen oplossing in het interval |
| R6-F1, pad met 30% groei | D[1], D[2], eindcash, NI_norm = 0,2704 − 0,25, TV | 100 / 3, 253 / 3, 0, 0,0204, 0,204 | 33,33333333333333333333333333333333, 84,33333333333333333333333333333333, 0, 0,0204, 0,204 |
| R6-F1, pad met 30% groei | V0 = (363 + 0,204) / 3,63 = 363,204 / 3,63 | 100,0561983471 | 100,0561983471 (100,0561983471074380165289256198347) |
| R6-F1, P0 363,204 / 3,63 | Groei en terugberekende V0 | 30% en 100,0561983471 | 30% (0,2999999999999999999999999826923287) en 100,0561983471 (100,0561983471074380165289256000000), 1 oplossing |
| R7-F1, interval [−20%, 50%] | Invoer van R6-F1 met EBIT-marges 2,7% en 0,16%, capexratio's 0% en 2,86% en cashcorrecties 96,875 en 257,46875. Met x = 1 + groei: vrije cash 96,625 + 2,7x en 257,21875 − 2,7x², NI_norm = 0,16x² − 0,25 (open grens bij 25%), TV = 1,6x² − 2,5. Op tijdstip 2 met 3,63: V0 = 100 − 1,1(x − 1,25)(x − 1,45) / 3,63, dus V0 > 100 op (25%, 45%) en V0 = 100 bij 45% | — | — |
| R7-F1, pad met 45% groei | D[1] = 100,54 / 3, D[2] = 251,542 / 3, eindcash, NI_norm = 0,3364 − 0,25, TV | 33,5133333, 83,8473333, 0, 0,0864, 0,864 | 33,51333333333333333333333333333333, 83,84733333333333333333333333333333, 0, 0,08640000, 0,8640000 |
| R7-F1, pad met 45% groei | V0 = (100,54 × 1,10 + 251,542 + 0,864) / 3,63 = 363 / 3,63 | 100 | 99,99999999999999999999999999999999 |
| R7-F1, pad met 30% groei | V0 = 100 + 1,1 × 0,05 × 0,15 / 3,63 = 100 + 0,00825 / 3,63 | 100,0022727273 | 100,0022727272727272727272727272727 |
| R7-F1, P0 100 (R9-F2) | Groei, terugberekende V0 en aantal | 45%, 100 en 1 | 45% (0,4499999999999999999999999999994951), 100,0000000000000000000000000000000 en 1 |
| Raakpunt, P0 198,79 | Met x = 1 + groei: V0 = (x − 1,1)² + 198,79; groei en terugberekende V0 | 10% en 198,79 | 10% (0,100) en 198,79 |
| Raakpunt, P0 198,790001 (R9-F1) | (x − 1,1)² = 0,000001 bij 9,9% en 10,1%; bij 10% is \|V0 − P0\| = 10⁻⁶ ≤ 10⁻⁸ × 198,790001. Kleinste groei, terugberekende V0 en aantal | 9,9%, 198,790001 en 3 | 9,9% (0,09899999999999999999999999998707529), 198,7900010000000000000000000 en 3 |
| Raakpunt, P0 198,7900000001 (R10-F1) | (x − 1,1)² = 10⁻¹⁰ bij 9,999% en 10,001%; bij 10% is \|V0 − P0\| = 10⁻¹⁰ ≤ 10⁻⁸ × 198,7900000001. Kleinste groei, terugberekende V0 en aantal | 9,999%, 198,7900000001 en 3 | 9,999% (0,09999000000000000000000000145583790), 198,7900000001000000000000000 en 3 |
| Begint bij geldige eindfase, P0 1 | Groei uit 100(1 + groei) − 110 = 1,1, terugberekende V0, aantal | 11,1%, 1 en 1 | 11,1% (0,1110000000000000000000000000000002), 1,00000000000000000000000000000 en 1 |

Groei en terugberekende V0 komen uit de gewone waardering op 34 cijfers. Bij Meetbaar 8 is
de gemelde groei het roosterpunt 10%. Bij R5-F1, R6-F1 en R7-F1 ligt het nulpunt op minder
dan 10⁻²⁵ onder het roosterpunt en meldt de toets de halveringskandidaat. Bij R3-F1, R4-F1,
de raakpunten met P0 198,790001 en 198,7900000001 en het geval vanaf de geldige eindfase
komt de groei ook uit de halvering.

De IRR-aansluiting bij totaalverlies gaf de verwachte reden “Geen discontovoet
brengt nul ontvangsten terug op een positieve aankoopprijs.”

### A.13 · Normscheiding, prijsinvariantie en blokkades

Voor alle vier scenario's in A.12 voorbeeld 3 komen de onafhankelijke referentiewaarden
voor V0 en P[H] uit A.12. De controle halveert q, met 100% als testwaarde bij q = 0,
en halveert afzonderlijk P0. De prijsvariant houdt volgens A.13 de hele bedrijfsprognose
en financiering gelijk. Bij de poorten betekent 1 dat de betreffende oorzaak aanwezig
is en de koopgrens blokkeert. De drie gevallen met een actieve poort volgen A.6,
A.10 en Meetbaar 5.

| Geval | Controle | Verwacht | Berekend | Verschil in uitvoer | Eenheid | Tolerantie |
|---|---|---:|---:|---:|---|---:|
| Voorbeeld 3 | Normscheiding V0 | 33,148009016 | 33,148009016 | 0 | bedrag per aandeel | 3,314800902 × 10⁻⁷ |
| Voorbeeld 3 | Normscheiding P[H] | 35,909090909 | 35,909090909 | 0 | bedrag per aandeel | 3,590909091 × 10⁻⁷ |
| Voorbeeld 3 | Prijsinvariantie V0 | 33,148009016 | 33,148009016 | 0 | bedrag per aandeel | 3,314800902 × 10⁻⁷ |
| Voorbeeld 3 | Prijsinvariantie P[H] | 35,909090909 | 35,909090909 | 0 | bedrag per aandeel | 3,590909091 × 10⁻⁷ |
| Voorbeeld 3 | Afwijkende jaren in de jaarbrug | 0 | 0 | 0 | jaren | 10⁻⁹ |
| Voorbeeld 3 | Afwijkende liquiditeitsmomenten | 0 | 0 | 0 | toetsmomenten | 10⁻⁹ |
| Voorbeeld 3 | Blokkade financieringstekort | 0 | 0 | 0 | fractie | 10⁻⁹ |
| Voorbeeld 3 | Blokkade buffertekort | 0 | 0 | 0 | fractie | 10⁻⁹ |
| Voorbeeld 3 | Blokkade beslissende lacune | 0 | 0 | 0 | fractie | 10⁻⁹ |
| Negatieve cash, daarna herstel | Blokkade financieringstekort | 1 | 1 | 0 | fractie | 10⁻⁸ |
| Openingscash 25 bij buffer 30, daarna herstel | Blokkade buffertekort | 1 | 1 | 0 | fractie | 10⁻⁸ |
| Onbekend schuldverval | Blokkade beslissende lacune | 1 | 1 | 0 | fractie | 10⁻⁸ |

Voor de waarderingscontroles is het verschil in uitvoer berekend tussen de ongeronde
basiswaardering en de ongeronde waardering van de variant.

## Betrokken bestanden

- [`backend/src/aimm/analytics/`](../../../../../backend/src/aimm/analytics) bevat het publieke contract en de drie rekenlagen met hun ingang.
- [`backend/tests/test_analytics.py`](../../../../../backend/tests/test_analytics.py) bevat de handberekende gevallen, grensgevallen en vergelijkingen.
- [`backend/pyproject.toml`](../../../../../backend/pyproject.toml) bevat de twee importgrenzen.
- [`ARCHITECTURE.md`](../../../../../ARCHITECTURE.md#analytics) beschrijft Analytics. De [todo](../../../../../project/aimm_todo.md#fase-3--eerste-financiële-analyse) verwijst naar dit verslag.

Voor het herstel van R2 zijn `api.py`, `contracts.py`, `test_analytics.py`,
`pyproject.toml` en dit verslag aangepast. Voor R3-F1 alleen `api.py`,
`test_analytics.py` en dit verslag. Voor R4-F1 ook alleen `api.py`, `test_analytics.py` en dit
verslag. Voor R5-F1 `api.py`, `valuation.py`, `test_analytics.py` en dit verslag. Voor R6-F1
dezelfde vier; in `valuation.py` wijzigde alleen de toelichting bij `koersverschil`. Voor R8
`api.py`, `contracts.py`, `projection.py` en `valuation.py` (oude zoekcode verwijderd),
`test_analytics.py` en dit verslag. Voor R9 en R10 `api.py`, `test_analytics.py` en dit verslag.

## Uitgevoerde controles

| Commando | Resultaat | Log |
|---|---|---|
| `cd backend && uv run --locked pytest -q -s tests/test_analytics.py` | Exit 0, 59 geslaagd op de R10-wijziging | [Rekentests](../../../../../artifacts/06-rekenkern-pytest.log) |
| `sh scripts/check.sh` | Exit 0 op de R9-wijziging: 508 unit-tests geslaagd, 12 importcontracten gehouden, frontendcontroles en API-typen geslaagd. Niet opnieuw gedraaid op de R10-wijziging; de server draait deze controle | [Laag 1](../../../../../artifacts/06-rekenkern-check.log) |
| `ruff check`, `ruff format --check` en `mypy` op `src/aimm/analytics` en `tests/test_analytics.py` | Exit 0 op de R10-wijziging, los gedraaid | Terminaluitvoer, geen log |
| `PYTHONPATH=<kopie met api.py van checkpoint cea444a5> uv run --locked pytest -q -s tests/test_analytics.py -k raakpunt` | Exit 1: R10-F1 geeft groei 0,100 en 1 oplossing in plaats van 9,999% en 3 | Terminaluitvoer, geen log |
| `PYTHONPATH=<kopie van checkpoint 950ab330>/backend/src uv run --locked pytest -q tests/test_analytics.py -k omgekeerde` | Exit 1: 9 gefaald, 1 geslaagd; elk falen begint bij het ontbrekende veld `aantal_oplossingen`. Inhoudelijk gaf de R7-F1-invoer op die kopie "geen oplossing in het interval" | Terminaluitvoer, geen log |
| `lint-imports --no-cache --config backend/pyproject.toml` op een tijdelijke pakketkopie | Schone kopie exit 0. De drie type-imports uit R2-F2 en de runtime-klokimport in `contracts.py` geven elk exit 1; zie Importproef R2-F2. | [Importproef](../../../../../artifacts/06-rekenkern-importgrenzen.log) |
| `docker compose run --build --rm test` | Exit 0, 170 PostgreSQL-integratietests geslaagd op checkpoint 194ea169; daarna niet opnieuw gedraaid, de server draait de integratiesuite | [Integratietests](../../../../../artifacts/06-rekenkern-integration.log) |

## Herstel R11-F1

Resultaat 3 telt elke afzonderlijke groei waarvoor de gewone waardering een geldige
eindfase en een V0 binnen de prijstolerantie van A.13 geeft. De omgekeerde toets telt
nu rechtstreeks de bevestigde groeicijfers. De prijstolerantie bepaalt de bevestiging
per kandidaat. De kleinste bevestigde groei levert de gemelde terugrekening.

De regressietest hergebruikt het eenjarige pad van Meetbaar 8. Met groeifractie `r`
geldt `V0 = (210 + 200r) / 1,10`. Op het roosterpunt 10% is V0 gelijk aan `230 / 1,10`.
Dat ligt voor beide prijzen binnen de A.13-tolerantie. De hoogte van de gekozen koers
bepaalt aan welke kant van 10% de halveringskandidaat ligt.

| P0 | Handberekende halveringsgroei | Kleinste groei verwacht → berekend | Terugrekening verwacht → berekend | Aantal verwacht → berekend |
|---|---|---|---|---|
| 209,0909092 | 10,00000006% | 10% → 10% | 230 / 1,10 → 209,0909090909090909090909090909091 | 2 → 2 |
| 209,0909090 | 9,99999995% | 9,99999995% → 9,99999995% | 209,0909090 → 209,0909090 | 2 → 2 |

Voor de bestaande gevallen Meetbaar 8 en R7-F1 verandert de verwachte telling van 1
naar 2. Bij Meetbaar 8 ligt `230 / 1,10` op 28 cijfers net boven de gewone waardering
op het roosterpunt. Bij R7-F1 ligt de gewone V0 op het roosterpunt 45% door de
afzonderlijke afronding van dividenden net onder 100. Beide tekenwissels leveren een
tweede bevestigde groei dicht bij het roosterpunt. De bestaande controles op de groei,
terugrekening, intervalgrenzen en ongeldige eindfasen zijn uitgevoerd.

Gewijzigd zijn [`api.py`](../../../../../backend/src/aimm/analytics/api.py),
[`test_analytics.py`](../../../../../backend/tests/test_analytics.py) en dit verslag.

| Commando vanuit `backend/` | Resultaat | Log |
|---|---|---|
| `uv run --locked pytest -q -s tests/test_analytics.py -k nabije_halveringskandidaat` vóór het herstel | Exit 1, beide gevallen telden 1 in plaats van 2. | [Regressie vóór herstel](../../../../../artifacts/06-rekenkern-r11-regressie-voor.log) |
| `uv run --locked pytest -q -s tests/test_analytics.py` | Exit 0, 61 geslaagd. | [Rekentests](../../../../../artifacts/06-rekenkern-r11-pytest.log) |
| `uv run --locked ruff check src/aimm/analytics tests/test_analytics.py`, `ruff format --check` en `mypy` op dezelfde paden, `uv run --locked lint-imports` | Exit 0, 12 importcontracten gehouden. | [Statische controles](../../../../../artifacts/06-rekenkern-r11-statisch.log) |

<!-- promptmanager-loop-run-trace run=178 -->
## Runspoor looprun #178

Dit runspoor vat het opgeslagen bewijs van looprun #178 in PromptManager samen. Het detailbewijs staat bij die run in PromptManager, met het runnummer als sleutel, voor zover bewaard en toegankelijk. Het spoor bevat geen controlelogs, prompts of streamuitvoer, bevat geen nieuw AI-oordeel en beoordeelt of wijzigt eerdere tekst in dit verslag niet.

### Run

- Runnummer: 178
- Keten: `Implementation loop`
- Branch: `delivery/run-178-06-rekenkern` (bronbranch `main`)
- Gecontroleerde versie van de geaccepteerde release: inhoud `f8239d007920`, spec `f31532c95b1e`

### Release

- Releasecommit: `7337a91cfde9`
- Mergecommit: `7e57bf5f3c73`
- Gedeployde commit: `7e57bf5f3c73`
- Back-upverwijzing: `[pad weggelaten] (hostpad van de Docker Engine)`
- Eerdere releases, afwijzingen en terugdraaiingen in deze run: geen

### Controles

- Opdracht `sh scripts/check.sh`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `f8239d007920`, spec `f31532c95b1e`
- Opdracht `docker compose run --build --rm test`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `f8239d007920`, spec `f31532c95b1e`
- Eerdere controlerondes: 11

### Reviews

- Reviewronde 1: rol `Loop: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel FAIL, score 6, gecontroleerde versie inhoud `a751e45bdade`, spec `1decf0ba36dd`, bevindingen: 4
  - hoog: De omgekeerde toets van A.11 meldt bij interval \[−10%, 0%\], P0 50, k\_e 10%, dividenden 9,27 en 2 en P\[N\] 48,303 bij 0% groei ten onrechte ‘geen oplossing in het interval’, doordat de exacte V0 van 50 intern wordt afgerond naar 49,99999999999999999999999999999999 en de zoeker aan de grens exacte gel…
  - hoog: Het importcontract laat een runtime-import van 'datetime' in 'aimm.analytics.contracts' met een aanroep van 'datetime.now()' door, zoals een proef met de importgraaf bevestigt, terwijl Resultaat 1 vereist dat het contract klokgebruik in heel Analytics verbiedt.
  - hoog: Bij A.12 voorbeeld 3 bevat de scenario-uitvoer geen aansluitcontroles voor normscheiding, prijsinvariantie en de afzonderlijke blokkades met verwacht, berekend, verschil, eenheid en tolerantie, hoewel Resultaat 3 en A.13 die controles in de uitvoer vereisen.
  - hoog: Met 'markt.beta=None' geeft 'bereken' de generieke fout ‘must be called with a dataclass type or instance’ zonder de veldnaam 'markt.beta', terwijl Resultaat 2 bij ieder ontbrekend verplicht veld een fout met veldnaam vereist.
  - Tegelijk met de controles (item #2603): controles green in 101 s, review in 200 s
- Reviewronde 2: rol `Loop: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel FAIL, score 7, gecontroleerde versie inhoud `416c7e794a3e`, spec `1decf0ba36dd`, bevindingen: 3
  - hoog: De omgekeerde toets van Resultaat 3 en A.11 meldt bij interval \[−10%, 0%\], P0 50, k\_e 10%, vijf jaarlijkse dividenden van 6,49, dividend nul in jaar 6 en P\[6\] 44,9937411 bij 0% groei ten onrechte geen oplossing, omdat de exacte V0 van 50 twee Decimal-stappen naar beneden afrondt en de grensvergelij…
  - hoog: De globale uitsluiting van 'TYPE\_CHECKING'-imports verzwakt de importgrenzen van Resultaat 1 en de beschermde invarianten, zoals een proef met de importgraaf bevestigt waarin zowel 'analytics.contracts' → 'securities.contracts' als 'application.use\_cases' → 'analytics.api' en 'securities.adapters.p…
  - hoog: Hoewel de marktvalidatie nu 'markt.beta' noemt, geeft 'bereken' met 'opening=None' of 'zoekinterval=None' nog steeds de generieke dataclassfout zonder veldnaam, terwijl Resultaat 2 bij ieder ontbrekend verplicht veld de veldnaam vereist.
  - Tegelijk met de controles (item #2610): controles green in 82 s, review in 164 s
- Reviewronde 3: rol `Loop: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel FAIL, score 8, gecontroleerde versie inhoud `552f7554d530`, spec `1decf0ba36dd`, bevindingen: 1
  - hoog: De omgekeerde toets breekt af met 'ArithmeticError' doordat de op 34 cijfers bepaalde zoekgrens op 68 cijfers een negatieve terminale winst heeft, terwijl Resultaat 3 en A.11 de oplossing 31,6153846% vereisen bij H=N=1, P0=1, interval \[−20%, 50%\], openingsomzet 100, één aandeel, schuld 170, schuldr…
  - Tegelijk met de controles (item #2617): controles green in 95 s, review in 104 s
- Reviewronde 4: rol `Loop: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel FAIL, score 8, gecontroleerde versie inhoud `316d2592a229`, spec `1decf0ba36dd`, bevindingen: 1
  - hoog: De precisiewijziging introduceert een ongeldige oplossing voor Resultaat 3 en A.11: neem R3-F1 met openingscash en dividendvloer 1,10, schuld 150, EBIT-marge en capexratio 32%, cashcorrectie 15 en terminale cashbeloningsratio 20%, dan meldt de toets bij P0 = 1 een groei net boven 25% met een geslaa…
  - Tegelijk met de controles (item #2624): controles green in 81 s, review in 101 s
- Reviewronde 5: rol `Loop: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel FAIL, score 8, gecontroleerde versie inhoud `69a8316a04d7`, spec `1decf0ba36dd`, bevindingen: 1
  - hoog: De omgekeerde toets van Resultaat 3 en A.11 retourneert een bruikbare groei vlak boven 25% door een afgerond verschil van −1e−66 aan de open grens bij H=N=3, interval \[−20%, 50%\], P0=100, openingsomzet 100, één aandeel, openingscash 131,30, schuld 2,50, schuldrente en beide k\_e’s 10%, EBIT-marge en…
  - Tegelijk met de controles (item #2631): controles green in 87 s, review in 154 s
- Reviewronde 6: rol `Loop: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel FAIL, score 8, gecontroleerde versie inhoud `b1db151d9651`, spec `1decf0ba36dd`, bevindingen: 1
  - hoog: De omgekeerde toets van Resultaat 3 en A.11 geeft door afronding van het dividend per aandeel ten onrechte een bruikbare groei vlak boven 25% bij H=N=2, P0=100, interval \[−20%, 50%\], capaciteit, openingsomzet 100, drie aandelen, schuld 2,50, schuldrente en beide k\_e’s 10%, EBIT-marge en capexratio …
  - Tegelijk met de controles (item #2638): controles green in 82 s, review in 82 s
- Reviewronde 7: rol `Loop: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel FAIL, score 8, gecontroleerde versie inhoud `0cbc4a17db78`, spec `1decf0ba36dd`, bevindingen: 1
  - hoog: De omgekeerde toets stopt na afwijzing van de eerste kandidaat vlak boven 25% en meldt ten onrechte ‘geen oplossing in het interval’ als in R6-F1 de EBIT-marges per jaar 2,7% en 0,16% zijn, de capexratio’s 0% en 2,86% en de cashcorrecties 96,875 en 257,46875, terwijl bij 45% groei de gewone waarder…
  - Tegelijk met de controles (item #2646): controles green in 79 s, review in 93 s
- Reviewronde 8: rol `Loop: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel FAIL, score 7, gecontroleerde versie inhoud `37c9ea044694`, spec `f31532c95b1e`, bevindingen: 4
  - hoog: De omgekeerde toets stopt na afwijzing van de eerste kandidaat en geeft bij R7-F1 ‘geen oplossing in het interval’, terwijl de gewone waardering bij 45% groei NI\_norm = 0,0864 en V0 ≈ 100 geeft, zoals Resultaat 3 en Meetbare acceptatie 8 vereisen.
  - hoog: De zoeker slaat het voorgeschreven rooster van 0,5 procentpunt over en gebruikt aan de intervalgrenzen een strengere precisiedrempel dan A.13, waardoor het R1-F1-pad bij P0 = 50,00000001 en interval \[−10%, 0%\] ten onrechte geen oplossing geeft terwijl de geldige V0 van circa 50 op 0% binnen de vere…
  - hoog: De uitvoer mist het door Resultaat 3 vereiste aantal bevestigde oplossingen, ook bij het eenjarige geval uit Meetbare acceptatie 8 waarin 10% de enige bevestigde groei hoort te zijn.
  - hoog: Voor R7-F1 ontbreekt zowel de voorgeschreven rekentest via 'bereken' als de vergelijking tussen de verwachte groei van 45% met terugrekening naar 100 en de berekende uitkomst, zoals Meetbare acceptatie 8 en de acceptatietest van de eigenaar vereisen.
- Reviewronde 9: rol `Loop: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel FAIL, score 7, gecontroleerde versie inhoud `6d37b949cc40`, spec `f31532c95b1e`, bevindingen: 2
  - hoog: Bij het bestaande raakpuntgeval met alleen P0 gewijzigd naar 198,790001 meldt de toets 10% en één oplossing, doordat het bevestigde roosterpunt beide tekenwissels overslaat terwijl de door Resultaat 3 vereiste halveringen ook 9,9% en 10,1% bevestigen en 9,9% dus de kleinste oplossing is.
  - hoog: Meetbare acceptatie 8 vereist de invoer uit R7-F1 via 'bereken', maar de test en het verslag gebruiken gewijzigde EBIT-marges, capexratio’s en cashcorrecties en tonen daardoor geen uitgevoerde terugrekening voor het voorgeschreven geval.
  - Tegelijk met de controles (item #2662): controles green in 78 s, review in 69 s
- Reviewronde 10: rol `Loop: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel FAIL, score 8, gecontroleerde versie inhoud `9933342e5c88`, spec `f31532c95b1e`, bevindingen: 1
  - hoog: Bij het R9-F1-raakpunt met alleen P0 gewijzigd naar 198,7900000001 behandelt de zoeker het gemeten verschil van −10⁻¹⁰ bij 10% als nul en slaat hij beide door Resultaat 3 vereiste halveringen over, waardoor 'bereken' één oplossing op 10% meldt terwijl de geldige waarderingen op 9,999% en 10,001% ex…
  - Tegelijk met de controles (item #2671): controles green in 79 s, review in 49 s
- Reviewronde 11: rol `Loop: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel FAIL, score 8, gecontroleerde versie inhoud `1741b56da1f9`, spec `f31532c95b1e`, bevindingen: 1
  - hoog: Bij het eenjarige geval uit Meetbare acceptatie 8 met alleen P0 gewijzigd naar 209,0909092 meldt 'bereken' één oplossing, doordat het de halveringskandidaat van 10,00000006% samenvoegt met het roosterpunt van 10%, terwijl beide een geldige eindfase hebben en afzonderlijk aan de prijstolerantie van …
  - Tegelijk met de controles (item #2680): controles green in 79 s, review in 92 s
- Reviewronde 12: rol `Loop: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel PASS, score 10, gecontroleerde versie inhoud `f8239d007920`, spec `f31532c95b1e`, bevindingen: geen bevindingen
  - Tegelijk met de controles (item #2689): controles green in 77 s, review in 58 s

### Acceptatieproeven

- Versie `7337a91cfde9`: AKKOORD

### Eigenaarsbesluiten

- 2026-11-21 21:34:32: release geaccepteerd, archiveren gekozen

Onveilig detail, zoals een geheime waarde of een absoluut lokaal pad, is weggelaten.
