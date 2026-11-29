# Gevoeligheidsraster voor de modelzone

**Doel** — Per aandeel toont het raster de modelzone bij de getoonde combinaties van EBIT-marge en verkoopmultiple.

**Vereiste kwaliteit** — Rekenversie 8. Analytics herberekent elke cel volledig volgens MVP A.11.
Adapter en rapport tonen opgeslagen waarden.

## Resultaat

1. **Raster per run.** Alleen bij multipleverkoop in elk scenario. Wijzig voor alle scenario’s en jaren tegelijk:
   - EBIT-marge −1,0, −0,5, 0, +0,5 en +1,0 procentpunt;
   - verkoopmultiple × 0,8, 0,9, 1,0, 1,1 en 1,2 (EV/EBITDA of de vastgelegde P/FCFE-referentiemultiple).

   Per cel de gewogen IRR, modelzone en Basis-FCFE in J1. Onbruikbare cel toont status met reden.
2. **Omslaggewicht.** Kleinste verschuiving in procentpunten die de modelzone wijzigt, naar het scenario
   met de laagste of hoogste IRR. De andere scenario’s leveren naar verhouding in. ‘Geen omslag’ als de
   bruikbare beginzone bij beide doelen tot 100% gelijk blijft. Zonder zonelabel geldt de status met reden uit A.10.
3. **DCF en horizonrendement.** Op H voor Basis `gekozen_verkoop` met eventuele maatstaf en multiple, en
   economische waarde `waardering.p_h`. Ook gewogen IRR en
   [omslag-kₑ](../.archive/09-verkoop-omslag/spec.md#resultaat).
4. **Rapportpagina ‘Waar rust het advies op?’** Achter alle bestaande pagina’s,
   inclusief eventuele kasbuffervervolgpagina’s.
   - Tabel 5 × 5 met aslabels, zonekleur en IRR per cel. Omlijn de middencel. Toon Basis-FCFE in J1 per marge.
   - Omslaggewicht op één regel. Vergelijking uit 3 op één regel in de bestaande geldopmaak voor de rekenvaluta.
     Duid omslag-kₑ volgens de verkoopspec. Zonder waarde toon je de opgeslagen status en reden.

## Meetbare acceptatie

- **Rasterrekentest:** middencel gelijk aan de run; onbruikbare multiple geeft status met reden.
  Met `test_analytics._invoer`, EV/EBITDA 6×, nul EV-posten en houdgrens 5% geeft (+1 pp, × 0,8)
  IRR 7,6%, HOUDEN en Basis-FCFE J1 van 1. Getallen volgens A.13, zone exact.
- **Omslaggewicht:** bij H = 1, P0 100, verkoop 100/110/110/120 in scenariovolgorde, dividend 0, gelijke gewichten,
  q 12% en houdgrens 5% volgt vanuit HOUDEN +15 pp op Positief (±0,01 pp). Met viermaal 110 blijft
  HOUDEN (‘geen omslag’). Met houdgrens uit volgt ‘niet van toepassing’ met reden uit A.10.
- `sh scripts/check.sh` slaagt. `aimm analyse herhaal` geeft 0 verschillen op v8. Gebruik voor de compatibiliteitsproef
  een ongewijzigd Ahold-runrecord uit `voorpagina` dat door rekenversie 6 is geproduceerd. Als het oorspronkelijke record
  niet beschikbaar is, maak het proefrecord met de historische v6-versie van `voorpagina` in een geïsoleerde proefomgeving.
  Onder v8 weigert `aimm analyse herhaal` dat record en noemt het beide rekenversies. De PDF-route levert voor datzelfde
  record een rapport zonder rasterpagina.
- **Ahold-stap `raster`:** v8-uitvoer met omslaggewicht en rasterpagina met 25 cellen voor de P/FCFE-variant uit
  `verkoop`. Middencel volgt de gewogen IRR en zone van de run.
- **PDF-proef:** toets een cel buiten het midden, haar rijwaarde en Resultaat 3 op weergaveprecisie aan de run.
  Toets Resultaat 3 ook buiten EUR en omslag-kₑ zonder interval op opgeslagen status en reden.
  Volg een bronmarkering tot haar vindplaats op p. 5. De HTTP-overloopproef verwacht bij rasteroverloop 409 met oorzaak en zonder PDF.

## Beoordeelbare acceptatie

De lezer wijst zoneomslagen of gelijkblijvende zones aan binnen het getoonde bereik.

## Beschermde invarianten

- Opgeslagen runs veranderen niet. Oudere rapporteerbare runs houden hun rapport zonder rasterpagina.
- De vrije gevoeligheden uit de aannames blijven zoals ze zijn.
- Geen webrequest in een lees- of analysepad.

## Acceptatietest eigenaar

`sh scripts/verify-ahold-keten-live.sh --acceptatie` draait `raster`. Erwin opent de run-URL van het Ahold-gevoeligheidsraster,
klikt op **Rapport maken** en leest in het gedownloade PDF-rapport de modelzones per cel.

## Buiten deze opdracht

Andere rasterassen, kansverdelingen en wijzigingen aan p. 1.
Open punten zijn aanpassing van de alternatievenpagina en een raster voor runs met minstens één verkoopaanname zonder multiple.
