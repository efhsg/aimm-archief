# R1 — Rekenregels uit de skill

**Doel** — Rekenversie 4 levert elk financieel getal en elke toetsuitkomst voor het vijfpagina-rapport
van skill `aandeel` (schema 8), zodat R2 zonder financiële berekeningen rendert.
**Vereiste kwaliteit** — Hergebruik AIMM-berekeningen. Nieuwe regels evenaren de skill bij gelijke invoer
binnen [A.13-tolerantie](../../../project/aimm_mvp.md#a13-op-te-slaan-uitvoer-en-aansluitcontroles).
**Bron** — `/projects/aim/aandeel-report-handoff` (buiten Git, `SHA256SUMS`), export 3.57.2,
`source/aandeel` en `examples/Ahold`.

## Resultaat

1. **Run-uitvoer.** Bewaar voor de vijf tekenpaden van `report7_pdf.render` elke zichtbare financiële
   uitkomst als waarde of status met reden volgens [R2 Resultaat 1 en 3](../r2-rapport/spec.md#resultaat),
   inclusief grensafstanden en afleidingen uit snapshothistorie. Het bruto uitkeringsrendement is
   dividend per aandeel / koers plus bruto jaarinkoop / beurswaarde. Bewaar per component periode,
   bron en grondslag (gerealiseerd of aangekondigd). Bij ontbrekende grondslag krijgt het totaal een
   status met reden. De horizon-IRR volgt uitsluitend uit het gewogen kasstroompad en de verkoop.
2. **Houdgrens en zone.** `K(houdgrens)` volgt de gewogen A.10-prijsregel. Statusvolgorde met reden
   en zonder zonelabel. A.10-blokkade geeft grens en zone ‘geblokkeerd’, ontbrekende houdgrens beide
   ‘niet van toepassing’. Conditionele of ontbrekende IRR geeft de zone ‘conditioneel’ respectievelijk
   ‘onbekend’. Anders geldt op ongeronde gewogen IRR via `model_result.meets_return` (A.13, `atol = 1e−9`)
   vanaf q KOPEN, vanaf houdgrens HOUDEN, anders VERKOPEN. Bewaar in v4 de q-toets met de bestaande
   A.10-blokkades. Zone, q-status in Analyse en toelating van een koopadvies lezen dezelfde toets.
   De q-toets werkt ook bij uitgeschakelde houdgrens. Bewaar gewogen IRR en zone per getoonde A.11-gevoeligheid.
3. **Beslisprofiel.** Analytics migreert één profiel volgens [Erwin besluit 2](../../../project/opdrachten/ui-ux-na-mvp.md#besluiten-van-erwin-25-november-2026).
   Beheer → **Persoonlijke normen** gebruikt `GET` en `PUT /api/v1/beslisprofiel`
   ([schrijfcontract](../../../project/aimm_implementation_plan.md#6-single-user-toegang-fase-1b)).
   `PUT` geeft 422 buiten (0, 1] of bij houdgrens > q. Runs en varianten erven weggelaten normen
   met herkomst ‘beslisprofiel’. Expliciete variantwijzigingen vereisen een reden. `houdgrens: null` schakelt uit.
   Opgeloste houdgrens buiten [0, q] geeft veldreden zonder opslag.
   Opgeloste normen tellen mee in de [runidentiteit](../.archive/07-runopslag/spec.md#resultaat).
   Bij gewijzigde q of houdgrens toont Analyse de zone van dezelfde variant onder zowel de opgeslagen
   oudernormen als de variantnormen. Beide gebruiken de kasstromen en blokkades van de variant en
   de statusvolgorde van Resultaat 2. Ontbreekt een normveld in de ouderversie, vermeld dan de versiebeperking.
4. **Alternatieven (p. 5).** Analistinvoer in het aannamebestand, vóór kosten en belasting, met bron
   en peildatum ≤ analysepeildatum. Aaneengesloten jaarlijkse totaalrendementen van een brede index leveren
   geannualiseerde overlappende H-jaarsvensters (`decision_evidence.historical_distribution`).
   Bewaar de verliesfrequentie als historisch aandeel verliesvensters, met periode, aantal en valuta.
   Markeer overlap bij H > 1 en meerdere vensters. De vergelijking met de model-IRR is beschrijvend.
   Bij verschillende valuta vermeldt de run dat een rechtstreekse rendementsvergelijking ontbreekt.
   Risicovrije rente vereist beleggersvaluta en looptijd H. Ontbrekende of onbruikbare invoer geeft
   ‘niet van toepassing’ met reden.
5. **Weergave.** V4 toont houdgrens, K(houdgrens) en zone in `toon` en Analyse. Bij v3 toont Analyse per
   nieuw veld [‘niet in deze versie’](../.archive/18-analysescherm/spec.md#resultaat).
   De [UI-regels](../../../.claude/rules/ui.md) gelden voor Beheer en Analyse.
6. **Bijlage A.** Herstel houdgrens en modelzone in A.10, A.13 en geraakte verwijzingen, waaronder A.14
   en de [statustabel](../../../project/aimm_mvp.md#statustabel). Nieuwe regels krijgen ‘Geldig · alleen skill’,
   skillfunctie, toepassingsgrens en tolerantie. De oude minimumprijsregel blijft vervallen.

## Meetbare acceptatie

1. Bouwverslag per uitkomst van Resultaat 1–2 met runveld, AIMM-pad of skillfunctie en
   bewijs van waarde of status met reden (kerntest of verslagcontrole). Per nieuwe regel één normaal
   en één faalgeval met A.13-tolerantie en skillpaden voor invoer en uitkomst. Gebruik voor Ahold
   `model-vastgesteld.json` en `model-resultaat.json` met de exportnormen (8% en 5%). In `rapport7.json`
   staan koers en grenzen in `cover.price`, `cover.price_decision.buy_limit` en `cover.hold_price`.
   De tekenfunctie `cover_layout._zones` gebruikt grens / koers − 1. Voor `cover_layout._price` telt
   `cover.evidence_data.returns.dividend_yield + cover.evidence_data.returns.buyback_yield` op tot
   7,32% op weergaveprecisie (dividend FY2025 en inkoopprogramma 2026). Vergelijk ongerond volgens A.13.
   Een gedocumenteerde nulinkoop laat alleen het dividendrendement over. Ontbreekt de inkoopgrondslag,
   dan blijft het dividendrendement zichtbaar en krijgt het totaal de reden voor de ontbrekende waarde.
   Toets Resultaat 4 via `source/aandeel/tests/audit_alternatives_examples.py` op `decision_checks.alternatives[]`
   (`statistics` met vensters, `annual_return` 3%, bron, peildatum en USD bij indexreeks en uitkomsten).
   De reeks 1985–2024 levert bij H = 3 precies 38 onderling afhankelijke vensters. Bewaar het aandeel
   verliesvensters als historische frequentie en de USD-reeks bij een EUR-aandeel uitsluitend als context.
   Toets nul in reeks en rente, geldige negatieve rente, −100%-vensters, ontbrekende bron, korte reeks,
   latere peildatum en verkeerde rentevaluta of looptijd. Toets Resultaat 6 in het verslag.
2. Toets alle zones, beide normgrenzen (gelijkheid, net binnen/buiten tolerantie), gelijke normen,
   nulnorm met nul-IRR en negatieve IRR. Toets zonder blokkade K(houdgrens) bij 0 en `null` en de drie
   zonestatussen met reden, zonder label (conditionele IRR boven q). Eén kredietlacune blokkeert grens
   en zone met dezelfde reden bij IRR boven q. Toets zonevoorrang zonder IRR, houdgrens of beide.
   Neem bij H = 1 een koers van €100, q = 10%, houdgrens 5%, nul dividend en bruikbare verkoop.
   Bij €109,99999995 verkoop geeft v4 KOPEN en ‘q gehaald’ en slaagt registratie van een geldig koopadvies.
   Bij €109,99999980 volgt HOUDEN en ‘q niet gehaald’ en weigert registratie dat koopadvies.
3. Integratieproef Resultaat 3 omvat exacte migratiewaarden en GET na geldige PUT. Profielbehoud bij
   beide 422-paden, 401 en cookie-Origin-403 (bestaande toegangsproef). Toets voorrang van expliciete q,
   uitschakeling met `houdgrens: null` en veldreden zonder runopslag bij opgeloste houdgrens buiten [0, q].
   Margevariant na profielwijziging toont normen (oud/nieuw), profielherkomst, expliciete wijzigingsreden
   en bytegelijke ouderrun. Toets ook de Ahold-variant ‘Zwakkere dollar’ uit `model-resultaat.json`
   (`variant_groups[].weighted_return`). Dezelfde 9,8039% (afgerond) geeft bij 8% / 5% KOPEN
   en bij 10% / 5% HOUDEN. Zelfde run-ID precies bij gelijke bestaande identiteitsvelden én opgeloste
   normen. Verslagbewijs van één geldige wijziging via Beheer met teruglezing na herladen.
4. Bewaar vóór de bouw ongewijzigde v3-uitvoer met berekende positielimiet en invoer met expliciet
   verliesbudget en concentratiegrens. Vergelijk bij gelijke gedeelde opgeloste invoer alle gedeelde
   v3/v4-uitkomstpaden (inclusief `scenarios`, `gewogen`, `stress.positielimiet`) met A.13-tolerantie
   en exacte statussen. `test_analyses_per_effect` leest v3 zonder netwerk of wijzigingen aan run,
   gekoppelde aanbeveling en Evidence. Bekijk in Analyse de drie versiemeldingen uit Resultaat 5.
   V3-`toon` blijft bytegelijk, v3-`herhaal` weigert met versiemelding. V4-`toon` toont Resultaat 5
   als waarde of status met reden. V4-`herhaal` geeft na profielwijziging nul verschillen uit opgeslagen
   normen, historie en alternatieven.
5. `sh scripts/check.sh` slaagt.

## Beoordeelbare acceptatie

Erwin herkent de gemelde normen en Analyse-uitkomsten.

## Beschermde invarianten

Bestaande rekenregels, runs en aanbevelingen blijven ongewijzigd. De rekenkern blijft vrij van
webrequests, database en imports uit andere modules (import-linter). Snapshot, aannamebestand
en run-uitvoer houden gegevens, keuzes en projecties gescheiden.

## Acceptatietest eigenaar

In acceptatie maakt `sh scripts/verify-ahold-keten-live.sh --acceptatie` een Ahold-run zonder expliciete
normen en toetst via HTTP standaardprofiel, rekenversie 4 en drie opgeslagen Analyse-velden.
Erwin vergelijkt Beheer → Persoonlijke normen en de gemelde run met de scriptuitvoer.

## Buiten deze opdracht

PDF, rapportmodule, adapter naar schema 8 en inhoudelijke adviesonderbouwing vallen onder [R2](../r2-rapport/spec.md).
