# R2 — Rapport zoals de skill

**Doel** — Download vanuit Analyse het vijfpagina-rapport van de skill `aandeel` voor een AIMM-run.
**Vereiste kwaliteit** — Behoud opmaak, F/M/O-legenda en herleidbaarheid van feiten, model en oordeel.
**Bron** — `/projects/aim/aandeel-report-handoff` (buiten Git, `SHA256SUMS`), export 3.57.2, `source/aandeel/scripts`.
Tekenpad `report7_pdf.render` → `report7.validate` en vijf draw-functies. **Vereist** — R1 (rekenversie 4).

## Resultaat

1. **Renderer.** Hergebruik de skillopmaak, aangepast voor vrije fonts uit de backendimage. R1 levert alle financiële uitkomsten,
   inclusief grensafstanden en totaal uitkeringsrendement. R2 doet geometrie, weergaveafronding, lacunes en adviesconsistentie.
   De rapportmodule heeft geen database of imports uit andere AIMM-modules of skillreken-/datamodules. Alleen Application importeert haar.
2. **Onderbouwing.** Bij `aimm aanbeveling vastleggen` gelden weglaten en `{}` als afwezig. Equity Intelligence accepteert in
   `onderbouwing` alleen kwaliteitsoordeel, risico, kans en volgmoment, elk optioneel met 1–300 tekens niet-lege tekst en minstens één bron.
   Alleen bronposities zijn numeriek (geheel, vanaf 1). Application toetst document-ID en positie bij hetzelfde effect via `Evidence.passage`.
   De onveranderlijke aanbeveling verwijst naar tekst en vindplaats uit één extractierevisie. Evidence bewaart alle drie onveranderlijk.
   Het bestaande verwijderpad trekt geciteerde documenten in en behoudt bestand en bron. Opslag deelt het documentslot via modulecontracten.
3. **Adapter.** Application vertaalt publieke contracten via één pad naar schema 8. Adviesvelden en handelingslabel volgen de nieuwste aanbeveling van de run. Positie is ‘onbekend’.
   1. Voorpagina — aandeel, koersdatum, koers, K(q), gewogen IRR, normen, positielimiet en modelzone uit de run, advies en beschikbare kansen en risico’s.
      Bij onbruikbare K(q), onbeschikbare IRR of positielimiet volstaan de eigen opgeslagen status en redenen. Ontbreken die bij IRR of positielimiet, toon ‘[ontbreekt: veld]’.
      Kasstroombasis `fcfe` betekent ‘Operationele kasstroom min investeringen plus netto schuldopname.’
   2. Prijs en kwaliteit — `price_quality_data` met R1-scenariopaden, waarderingsmaten en beschikbare snapshothistorie.
   3. Waardering — `valuation_view` met R1-waarderings- en normtoetsen en beschikbare adviesduiding.
   4. Bedrijf — snapshotfeiten, runprojecties en beschikbaar kwaliteitsoordeel.
   5. Verantwoording — `audit_page.prepared` met R1-alternatieven, bronnen, vaste begrippen en beschikbare risico’s en volgmomenten.

   Snapshotfeiten en -historie volgen `snapshot_id` van de doelrun. Gevulde `sources7` koppelt waarden aan Evidence-herkomst en
   oordeeltekst aan de vastgelegde vindplaats. Een lokale vindplaats volstaat. Toon ‘publicatiedatum onbekend’ bij een ontbrekende datum.
   Toon ‘[ontbreekt: reden]’ bij lacunes in sector, kerncijfers, omzetblootstelling, sectorgenoten, controlepunten en deeloordelen
   (sector: ‘[ontbreekt: sector]’). Behoud nul, teken en R1-status ‘niet van toepassing’ met reden.
4. **Download.** `GET /api/v1/securities/{id}/analyses/{run_id}/rapport.pdf` volgt [opdracht 18](../.archive/18-analysescherm/spec.md) voor toegang en effect-/runcontrole.
   Oudere rekenversie, ontbrekend advies of onderbouwing, ongeldige of volgens Resultaat 3 onvolledige invoer en geweigerde tekstoverloop geven 409 zonder PDF.
   **Rapport** toont de oorzaak uit de foutrespons in Analyse volgens de [UI-regels](../../../.claude/rules/ui.md).

## Meetbare acceptatie

1. Ahold met één onderbouwingsveld geeft vijf pagina’s in de normale backendimage. Toets Resultaat 3 per pagina, inclusief lacunes en
   ontbrekende alternatieveninvoer. Vergelijk getallen op de weergaveprecisie van de skill, ook een opgeslagen nul en negatieve waarde. P. 1 toont
   F/M/O en P0, K(q) en IRR op centen en 0,1 procentpunt volgens `samenvatting` in de Analyse-API (`p0`, `koopgrens.waarde`, `irr.waarde`).
   Toets koersdatum, kasstroomdefinitie, normen, positielimiet en modeluitkomst (M) aan de doelrun, en een feit (F), periode en bronmarkering
   aan het runsnapshot. Een later snapshot wijkt af in koers en in waarde en bron van dat feit.
   Twee adviezen verschillen in uitkomst, tekst en bron. Verwacht ‘positie onbekend’, modelzone KOPEN en handelingslabel HOUDEN van het nieuwste advies.
   De nieuwste tekst (O) heeft een bronmarkering naar upload en positie op p. 5, zonder URL en met onbekende publicatiedatum. Een geblokkeerde
   v4-run (EV/EBITDA, EBITDA ≤ 0 ook op het stresspad, advies ONVOLDOENDE BASIS) geeft vijf pagina’s met status, redenen of lacunes volgens Resultaat 3 en zonder getallen voor K(q), IRR en positielimiet.
2. Exit 1 zonder nieuw advies bij onbekend veld, lege tekst of bronlijst, 301 tekens in nieuwe tekst, getal buiten bronposities, positie 0,
   onbekend document, document van een ander effect of ontbrekende passage. Een these van 2.000 tekens zonder onderbouwing slaagt.
   Lees na gewijzigde herextractie via Evidence de oorspronkelijke tekst, vindplaats en revisie. Toets ook bij overlap met opslag dat tekst
   en vindplaats bij de vastgelegde revisie horen. Verwijderen bij uitsluitend deze adviesverwijzing geeft 200, intrekmoment, leesbaar bestand
   en oorspronkelijke bron. Hergebruik de overlapproef voor waarnemingen. Opslag eerst behoudt het document bij het geldige advies. Bij wissen eerst faalt opslag.
3. Toets 401 en de drie 404-gevallen uit opdracht 18 zonder PDF. Toets de 409-oorzaken uit Resultaat 4, inclusief overloop bij geldige invoer
   met oorzaak in Analyse. Met een ouder onderbouwd advies geven weglaten en `{}` in het nieuwste advies dezelfde 409 zonder PDF wegens
   ontbrekende onderbouwing. De leesproef van opdracht 18 bewaakt nul externe requests en behoud van runs, Evidence, oudere aanbevelingen en koppelingen.
4. `sh scripts/check.sh` slaagt, inclusief importgrens. Bouwreview toetst tekenpad, bronkoppen met herkomst en versie, modulebeschrijving in `ARCHITECTURE.md` en uitsluiting van leveranciersdata.
   Bewijs eenmalig in het verslag gelijke paginatekst en pixels op 72 dpi bij twee renders (exclusief metadata), zonder overlap of tekst buiten het afdrukgebied.

## Beoordeelbare acceptatie

Erwin herkent de vijf skillpagina’s en beoordeelt inhoud, economische duiding en presentatie.

## Beschermde invarianten

Downloaden behoudt runs, rekenkern, Evidence en aanbevelingen met koppelingen. Modules lezen alleen hun eigen tabellen.
De renderer blijft in de rapportmodule. Leveranciersdata uit het pakket blijven buiten Git.

## Acceptatietest eigenaar

`sh scripts/verify-ahold-keten-live.sh --acceptatie` bewijst de PDF-download van de voorbereide versie-4-run.
Bij exit 0 opent Erwin de gemelde run-URL in Analyse en klikt **Rapport**.

## Buiten deze opdracht

Agentbeurt vanuit de UI (G1, G2), nieuwe feiten in Evidence, pixelgelijkheid met oude voorbeelden en webweergave.
