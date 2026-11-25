# R2 — Rapport zoals de skill

**Doel** — Download vanuit Analyse het vijfpagina-rapport van de skill `aandeel` voor een AIMM-run.
**Vereiste kwaliteit** — Behoud de skillopmaak en F/M/O-legenda. De lezer kan feiten, modeluitkomsten en oordeel herleiden en ziet waarom het advies afwijkt van de modelzone.
**Bron** — `/projects/aim/aandeel-report-handoff` (buiten Git, `SHA256SUMS`), export 3.57.2, `source/aandeel/scripts`.
Tekenpad `report7_pdf.render` → `report7.validate` en vijf draw-functies. **Vereist** — R1 en [R1-herstel](../.archive/r1-herstel/spec.md) (rekenversie 5).

## Resultaat

1. **Renderer.** Hergebruik de skillopmaak, aangepast voor vrije fonts uit de backendimage. De v5-run levert alle financiële uitkomsten,
   inclusief grensafstanden en netto uitkeringsrendement. R2 doet geometrie, weergaveafronding, lacunes en adviesconsistentie.
   De rapportmodule heeft geen database of imports uit andere AIMM-modules of skillreken-/datamodules. Alleen Application importeert haar.
2. **Onderbouwing.** Bij `aimm aanbeveling vastleggen` gelden weglaten en `{}` als afwezig. Equity Intelligence accepteert in
   `onderbouwing` alleen kwaliteitsoordeel, risico, kans en volgmoment, elk optioneel met 1–300 tekens niet-lege tekst en minstens één bron.
   Alleen bronposities zijn numeriek (geheel, vanaf 1). Application toetst document-ID en positie bij hetzelfde effect via `Evidence.passage`.
   De onveranderlijke aanbeveling verwijst naar tekst en vindplaats uit één extractierevisie. Evidence bewaart alle drie onveranderlijk.
   Het bestaande verwijderpad trekt geciteerde documenten in en behoudt bestand en bron. Opslag deelt het documentslot via modulecontracten.
3. **Adapter.** Application vertaalt publieke contracten via één pad naar schema 8. Adviesvelden en handelingslabel volgen de nieuwste aanbeveling van de run. Positie is ‘onbekend’.
   1. Voorpagina — aandeel, koers, K(q), gewogen IRR, normen, positielimiet en modelzone (M) uit de run, advies (O) en beschikbare kansen en risico’s.
      Zet koersdatum en adviesdatum naast elkaar. Toon bij afwijkend advies de vastgelegde these (O) als reden voor die keuze.
      Toon ‘Netto uitkeringsrendement’ uit `uitkeringsrendement.totaal`, gesplitst in dividend en netto inkoop (`netto_inkooprendement`), met periode en grondslag,
      of de opgeslagen status en reden. Schema 8 krijgt deze rendementen in plaats van bedragen. Validatie en tekenpad rekenen niet na en tekenen een negatieve netto inkoop met teken, zonder gestapelde balk.
      Heeft een R1-gevoeligheid (`gevoeligheden[]`) een ingevuld zonelabel dat afwijkt van de centrale zone, toon dan naast het oordeel de gewijzigde aanname, gewogen horizon-IRR en bijbehorende zone (M).
      Een gevoeligheid zonder zonelabel, zoals een financieringsblokkade, toont haar status en reden en geldt niet als zoneomslag.
      Bij gelijke koop- en houdnorm en een bruikbare positieve K(q) toont de koersgrafiek KOPEN tot en met K(q) en VERKOPEN erboven.
      Bij onbruikbare K(q), onbeschikbare IRR of positielimiet volstaan de eigen opgeslagen status en redenen. Ontbreken die bij IRR of positielimiet, toon ‘[ontbreekt: veld]’.
      Kasstroombasis `fcfe` betekent ‘Operationele kasstroom min investeringen plus netto schuldopname.’
   2. Prijs en kwaliteit — `price_quality_data` met R1-scenariopaden, waarderingsmaten en beschikbare snapshothistorie.
   3. Waardering — `valuation_view` met R1-waarderings- en normtoetsen en beschikbare adviesduiding. Een omslagpunt benoemt de modelzone waarop het betrekking heeft.
   4. Bedrijf — snapshotfeiten, runprojecties en beschikbaar kwaliteitsoordeel.
   5. Verantwoording — `audit_page.prepared` met R1-alternatieven, bronnen, vaste begrippen en beschikbare risico’s en volgmomenten.
      Historische rijen gebruiken de opgeslagen `statistics`, ook lege p10/p90 met `limitation`. De aandeelregel gebruikt `modelverdeling.gewogen_irr`
      en `gewicht_verliesscenarios` en noemt dat ‘gewicht verliesscenario’s’, niet ‘modelkans op verlies’.

   Snapshotfeiten en -historie volgen `snapshot_id` van de doelrun. Gevulde `sources7` koppelt waarden aan Evidence-herkomst en
   oordeeltekst aan de vastgelegde vindplaats. Een lokale vindplaats volstaat. Toon ‘publicatiedatum onbekend’ bij een ontbrekende datum.
   Toon ‘[ontbreekt: reden]’ bij lacunes in sector, kerncijfers, omzetblootstelling, sectorgenoten, controlepunten en deeloordelen
   (sector: ‘[ontbreekt: sector]’). Behoud nul, teken en R1-status ‘niet van toepassing’ met reden.
4. **Download.** `GET /api/v1/securities/{id}/analyses/{run_id}/rapport.pdf` volgt [opdracht 18](../.archive/18-analysescherm/spec.md) voor toegang en effect-/runcontrole.
   Een rekenversie lager dan 5, ontbrekend advies of onderbouwing, ongeldige of volgens Resultaat 3 onvolledige invoer en geweigerde tekstoverloop geven 409 zonder PDF.
   **Rapport** toont de oorzaak uit de foutrespons in Analyse volgens de [UI-regels](../../../.claude/rules/ui.md).

## Meetbare acceptatie

1. De v5-proefrun van Ahold met één onderbouwingsveld geeft vijf pagina’s in de normale backendimage. Toets Resultaat 3 per pagina, inclusief lacunes en
   ontbrekende alternatieveninvoer. Vergelijk getallen op de weergaveprecisie van de skill, ook een opgeslagen nul en negatieve waarde. P. 1 toont
   F/M/O en P0, K(q) en IRR op centen en 0,1 procentpunt volgens `samenvatting` in de Analyse-API (`p0`, `koopgrens.waarde`, `irr.waarde`).
   Toets koersdatum, kasstroomdefinitie, normen, positielimiet en modeluitkomst (M) aan de doelrun, en een feit (F), periode en bronmarkering
   aan het runsnapshot. Een later snapshot wijkt af in koers en in waarde en bron van dat feit.
   Twee adviezen verschillen in datum, uitkomst, these en bron. Het nieuwste motiveert HOUDEN met een publicatie van ná de koersdatum.
   P. 1 toont beide datums uit run en aanbeveling, ‘positie onbekend’, modelzone KOPEN (M), HOUDEN (O) en de reden uit de nieuwste these.
   Volg de bronmarkering van het nieuwste onderbouwingsveld naar beide uploads en posities op p. 5. Bij de latere publicatie staat de datum, bij de ongedateerde upload zonder URL ‘publicatiedatum onbekend’.
   Het acceptatiescript voegt aan de [R1-herstel](../.archive/r1-herstel/implementation/report.md#acceptatiescript)-run een gevoeligheid toe waarin een lagere verkoopwaardering de zone KOPEN wijzigt.
   Vergelijk aanname, gewogen IRR (op 0,1 procentpunt) en zone op p. 1 met die R1-uitkomst. ‘Financiering Tesco-overname’ staat er met status en reden, zonder zoneomslag. De omslagtekst op p. 3 beschrijft uitsluitend de modelzone.
   P. 1 toont netto uitkeringsrendement, dividend en netto inkoop met periode en grondslag, gelijk aan `uitkeringsrendement` in de Analyse-API op weergaveprecisie.
   Een proefrun met negatieve netto inkoop houdt het teken. De p. 5-proefinvoer uit R1 (H = 3, 13 niet-overlappende vensters) toont geen band en wel de opgeslagen limitation.
   Met gelijke normen en een bruikbare positieve koopgrens toont de PDF één grens met twee zones. Op de grens hoort de koers bij KOPEN.
   Een geblokkeerde v5-run (EV/EBITDA, EBITDA ≤ 0 ook op het stresspad, onderbouwd advies ONVOLDOENDE BASIS) geeft vijf pagina’s met status, redenen of lacunes volgens Resultaat 3 en zonder getallen voor K(q), IRR en positielimiet.
2. Exit 1 zonder nieuw advies bij onbekend veld, lege tekst of bronlijst, 301 tekens in nieuwe tekst, getal buiten bronposities, positie 0,
   onbekend document, document van een ander effect of ontbrekende passage. Een these van 2.000 tekens zonder onderbouwing slaagt.
   Lees na gewijzigde herextractie via Evidence de oorspronkelijke tekst, vindplaats en revisie. Toets ook bij overlap met opslag dat tekst
   en vindplaats bij de vastgelegde revisie horen. Verwijderen bij uitsluitend deze adviesverwijzing geeft 200, intrekmoment, leesbaar bestand
   en oorspronkelijke bron. Hergebruik de overlapproef voor waarnemingen. Opslag eerst behoudt het document bij het geldige advies. Bij wissen eerst faalt opslag.
3. Toets 401 en de drie 404-gevallen uit opdracht 18 zonder PDF. Een v4-run met een onderbouwd advies geeft 409 zonder PDF wegens de rekenversie.
   Toets de overige 409-oorzaken uit Resultaat 4, inclusief overloop bij geldige invoer
   met oorzaak in Analyse. Met een ouder onderbouwd advies geven weglaten en `{}` in het nieuwste advies dezelfde 409 zonder PDF wegens
   ontbrekende onderbouwing. De leesproef van opdracht 18 bewaakt nul externe requests en behoud van runs, Evidence, oudere aanbevelingen en koppelingen.
4. `sh scripts/check.sh` slaagt, inclusief importgrens. Bouwreview toetst tekenpad, bronkoppen met herkomst en versie, modulebeschrijving in `ARCHITECTURE.md` en uitsluiting van leveranciersdata.
   Bewijs eenmalig in het verslag gelijke paginatekst en pixels op 72 dpi bij twee renders (exclusief metadata), zonder overlap of tekst buiten het afdrukgebied.

## Beoordeelbare acceptatie

Erwin herkent de vijf skillpagina’s en kan op de voorpagina aanwijzen waarom het advies afwijkt, welke informatie later bekend werd en bij welke verkoopwaardering de modelzone verandert.

## Beschermde invarianten

Downloaden behoudt runs, rekenkern, Evidence en aanbevelingen met koppelingen. Modules lezen alleen hun eigen tabellen.
De renderer blijft in de rapportmodule. Leveranciersdata uit het pakket blijven buiten Git.

## Acceptatietest eigenaar

`sh scripts/verify-ahold-keten-live.sh --acceptatie` bewijst de PDF-download van de voorbereide v5-run.
Bij exit 0 opent Erwin de gemelde run-URL in Analyse en klikt **Rapport**.

## Buiten deze opdracht

Agentbeurt vanuit de UI (G1, G2), nieuwe feiten in Evidence, pixelgelijkheid met oude voorbeelden en webweergave.
