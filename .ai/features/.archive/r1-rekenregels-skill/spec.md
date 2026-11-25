# R1 — Rekenregels uit de skill

**Doel** — Rekenversie 4 levert alle financiële waarden en toetsuitkomsten voor de vijf tekenpaden van
`report7_pdf.render` (schema 8), zodat R2 zonder financiële berekeningen rendert.
**Vereiste kwaliteit** — Hergebruik AIMM-berekeningen. Evenaar de skill bij gelijke invoer binnen [A.13-tolerantie](../../../../project/aimm_mvp.md#a13-op-te-slaan-uitvoer-en-aansluitcontroles).
**Bron** — `aandeel` 3.57.2, `/projects/aim/aandeel-report-handoff` (buiten Git, `SHA256SUMS`).

## Resultaat

1. **Run-uitvoer.** Bewaar [financiële R2-uitkomsten](../../r2-rapport/spec.md#resultaat), ook grensafstanden en afleidingen uit
   snapshothistorie, als waarde of status met reden. Horizon-IRR volgt uitsluitend uit gewogen kasstromen en verkoop.
   Bruto uitkeringsrendement = dividend per aandeel / koers + bruto jaarinkoop / beurswaarde. Bewaar per component
   periode, bron en grondslag (gerealiseerd of aangekondigd). Vereis positieve delers, niet-negatieve uitkeringen en passende
   valuta. Het totaal erft status en reden van een ontbrekende of onbruikbare component. Bewaar bruikbare componenten.
2. **Houdgrens en zone.** K(houdgrens) volgt de gewogen A.10-prijsregel. Statusvoorrang met reden, zonder zonelabel.
   A.10-blokkade geeft grens en zone ‘geblokkeerd’, uitgeschakelde houdgrens beide ‘niet van toepassing’. Conditionele of ontbrekende
   IRR geeft zone ‘conditioneel’ respectievelijk ‘onbekend’. Anders geldt op ongeronde gewogen IRR via `model_result.meets_return`
   (A.13, `atol = 1e−9`) vanaf q KOPEN, vanaf houdgrens HOUDEN, anders VERKOPEN. Zone, Analyse en koopadviestoelating delen de
   opgeslagen v4-q-toets met A.10-blokkades, ook bij uitgeschakelde houdgrens. Oudere runs behouden blokkades en toetsen
   K(q) ≥ P0 exact bij bruikbare K(q). Bewaar gewogen IRR en zone per getoonde A.11-gevoeligheid.
3. **Beslisprofiel.** Analytics migreert één profiel volgens [Erwin besluit 2](../../../../project/opdrachten/ui-ux-na-mvp.md#besluiten-van-erwin-25-november-2026).
   Beheer → **Persoonlijke normen** gebruikt GET en PUT op `/api/v1/beslisprofiel` volgens het [schrijfcontract](../../../../project/aimm_implementation_plan.md#6-single-user-toegang-fase-1b).
   PUT geeft 422 buiten (0, 1] of bij houdgrens > q. Weglating erft het actuele profiel (‘beslisprofiel’), ook na expliciete invoer.
   Expliciete variantwijziging vereist een reden. `houdgrens: null` schakelt uit. Opgeloste houdgrens buiten [0, q] geeft veldreden
   zonder opslag. [Runidentiteit](../07-runopslag/spec.md#resultaat) omvat opgeloste normen. Bij gewijzigde q of houdgrens
   toont Analyse zones met opgeslagen ouder- en variantnormen, beide op variantkasstromen en -blokkades (Resultaat 2).
   Ontbrekend ouderveld geeft aan ouderzijde de versiemelding (Resultaat 5).
4. **Alternatieven (p. 5).** Bewaar brongebonden analistinvoer (aannamebestand, inclusief CAPM-eis) vóór kosten en belasting,
   met valuta en peildatum ≤ analysepeildatum. Risicovrije rente vereist beleggersvaluta en looptijd H.
   Bewaar geannualiseerde H-jaarsstatistieken van aaneengesloten jaarlijkse totaalrendementen van een brede index
   (`decision_evidence.historical_distribution`), periode, aantal, overlap (H > 1, meerdere vensters) en verliesfrequentie
   (aandeel vensters < 0). Modelverlieskans = som genormaliseerde scenariogewichten bij IRR < 0 (`audit_common.stock_distribution`).
   Vergelijk model-IRR en historie beschrijvend, bij valutaverschil uitsluitend als context met reden. Ontbrekende of
   onbruikbare invoer geeft ‘niet van toepassing’ met reden.
5. **Weergave.** V4 toont houdgrens, K(houdgrens) en zone in `toon` en Analyse. V3 toont in Analyse per nieuw veld
   [‘niet in deze versie’](../18-analysescherm/spec.md#resultaat). Volg de [UI-regels](../../../../.claude/rules/ui.md) voor Beheer en Analyse.
6. **Bijlage A.** Herstel houdgrens en modelzone in A.10, A.13, A.14 en geraakte verwijzingen. Gebruik in A.10 en de
   [statustabel](../../../../project/aimm_mvp.md#statustabel) dezelfde gewogen prijsregel voor q en houdgrens. Schrap in A.10
   de vervallen minimumformule. Leg per nieuwe regel ‘Geldig · alleen skill’, skillfunctie, toepassingsgrens en tolerantie vast.

## Meetbare acceptatie

1. Bouwverslag koppelt voor Resultaat 1–2 runvelden, AIMM-paden of skillfuncties aan kerntest of verslagcontrole.
   Per nieuwe regel één normaal en één faalgeval met skillpaden voor invoer/uitvoer. Toets ook Resultaat 6.
   Getallen ongerond volgens A.13, aantallen en statussen exact.
   - **Ahold** (`examples/Ahold`, 8% / 5%, invoer `model-vastgesteld.json`). Vergelijk koers en grenzen met `rapport7.json`
     (`cover.price`, `cover.price_decision.buy_limit`, `cover.hold_price`), grensafstanden met `cover_layout._zones`.
     Toets per component periode, bron en grondslag via `cover.evidence_data.returns` en `sources7` (gerealiseerd FY2025-dividend,
     bron 2, en aangekondigde inkoop 2026, bron 12). Som 0,0732413337480648 (weergave 7,3%).
     Toets CAPM (`capm_required`, 0,0776, EUR, 2026-11-02, bronnen 13 en 14) via `rapport7.json` (`audit_page.prepared.rows`)
     en `model-resultaat.json` (`decision_checks.alternatives[]`). Toets de IRR van ‘Zwakkere dollar’ en ‘Hogere Ke’ via
     `variant_groups[].weighted_return`. Voor ‘Hogere Ke’ (`cover.decision_sensitivity.display`) verwacht opgeslagen IRR
     0,0425245129032873 en exact VERKOPEN als zone, bij centrale zone KOPEN.
   - **Uitkering.** Gedocumenteerde nulinkoop geeft totaal gelijk aan dividendrendement. Toets volgens Resultaat 1 en
     `cover_evidence` ontbrekende grondslag per component, nulbeurswaarde, negatieve uitkering en valutamismatch.
   - **P. 5.** Vergelijk opgeslagen uitkomsten voor `source/aandeel/tests/audit_alternatives_examples.py` met de skillfuncties
     uit Resultaat 4 en `decision_checks.alternatives[]`. Toets min/max, gemiddelde, p10/p90 inclusief toepasselijkheid,
     verliesfrequentie, modelverlieskans, rente 3%, aantallen, statussen, bronnen, peildata en valuta. USD-reeks 1985–2024 bij
     H = 3 geeft 38 overlappende vensters, uitsluitend context bij een EUR-aandeel. Toets nul in reeks en rente, geldige negatieve
     rente, −100%-vensters, ontbrekende bron, korte reeks, latere peildatum en verkeerde rentevaluta of looptijd.
2. Toets alle zones, beide grenzen (gelijk, net binnen/buiten tolerantie), nulnorm met nul-IRR en negatieve IRR.
   Toets K(houdgrens) bij 0 en `null`, statusvoorrang en redenen zonder zonelabel bij conditionele IRR boven q en afwezige
   IRR, houdgrens of beide. Boven q geeft `houdgrens: null` ‘q gehaald’ en laat geldig koopadvies toe. Ook boven q blokkeert
   een kredietlacune grens, zone en q-toets met dezelfde reden en verhindert koopadvies. H = 1, koers €100, q 10%, houdgrens 5%,
   nul dividend: verkoop €109,99999995 geeft KOPEN, ‘q gehaald’, advies aanvaard. €109,99999980 geeft HOUDEN, ‘q niet gehaald’, advies geweigerd.
   Herhaal het eerste geval met houdgrens 10%. De ongeronde K(q) ligt onder €100 en de modelzone blijft KOPEN.
3. Integratieproef toetst exacte migratiewaarden en GET na geldige PUT. Toets 401 op GET en PUT, 403 bij verkeerde cookie-Origin,
   415 bij verkeerd mediatype met geldige sessie en Origin en beide 422-paden. Elke weigering behoudt het profiel.
   Toets expliciete q, `houdgrens: null` en ongeldige opgeloste houdgrens volgens Resultaat 3.
   Margevariant na profielwijziging kruist q zoals ‘Zwakkere dollar’ (bijvoorbeeld 11% → 9% IRR). Analyse toont op
   variantkasstromen HOUDEN bij oudernormen 10% / 5% en KOPEN bij variantnormen 8% / 5%. Toets oud/nieuw, profielherkomst
   (ook bij weglaten van eerder expliciete q), wijzigingsreden en bytegelijke ouder. Expliciete wijziging zonder reden geeft geen run.
   V3-ouder zonder houdgrens krijgt ‘niet in deze versie’ aan ouderzijde. Run-ID gelijk precies bij gelijke identiteitsvelden en opgeloste normen.
   Verslagbewijs van geldige Beheerwijziging met teruglezing na herladen.
4. Bewaar vóór bouw v3-uitvoer met positielimiet, expliciet verliesbudget en concentratiegrens. Vergelijk alle gedeelde
   v3/v4-paden (ook `scenarios`, `gewogen`, `stress.positielimiet`) bij gelijke gedeelde opgeloste invoer binnen A.13,
   statussen exact. Behoud de exacte q-grensproef op v3 in `test_analyses_per_effect` en opdracht 19. V3 lezen doet geen
   webrequest en behoudt run, gekoppelde aanbeveling en Evidence. Toets drie versiemeldingen in Analyse, bytegelijk v3-`toon`
   en versieweigering van v3-`herhaal`. V4-`toon` toont Resultaat 5 als waarde of status met reden. V4-`herhaal` geeft nul
   verschillen met opgeslagen normen, historie en alternatieven op de doelrun na profielwijziging en latere afwijkende historie.
5. `sh scripts/check.sh` slaagt.

## Beoordeelbare acceptatie

Erwin herkent de betekenis van de normen, waarden en statussen in Analyse.

## Beschermde invarianten

Bestaande rekenregels, runs en aanbevelingen blijven ongewijzigd. De rekenkern blijft vrij van
webrequests, database en imports uit andere modules (import-linter). Snapshot, aannamebestand
en run-uitvoer houden gegevens, keuzes en projecties gescheiden.

## Acceptatietest eigenaar

`sh scripts/verify-ahold-keten-live.sh --acceptatie` maakt in acceptatie een Ahold-run zonder expliciete normen.
Het script toetst via HTTP standaardprofiel, rekenversie 4 en drie opgeslagen Analyse-velden. Erwin vergelijkt
Beheer → Persoonlijke normen en de gemelde run met de scriptuitvoer.

## Buiten deze opdracht

PDF, rapportmodule, adapter naar schema 8 en inhoudelijke adviesonderbouwing vallen onder [R2](../../r2-rapport/spec.md).
Bij gelijke normen en een bruikbare positieve K(q) toont de R2-koersgrafiek die exacte theoretische prijsgrens.
De voorpagina onderscheidt die grens zichtbaar van de opgeslagen actuele modelzone.
