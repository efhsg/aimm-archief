# Overzicht rond kwaliteit en prijs

**Status:** accepted

**Doel** — De belegger ziet wat het bedrijf verdient, welke groei de koers vraagt en wat sinds zijn vorige analyse veranderde. Ook vóór de eerste analyse kan hij de financiële ontwikkeling beoordelen.

**Vereiste kwaliteit** — Volg [design.md](design.md) en de [huisstijl](../../../../.claude/rules/ui.md). Grafieken en getallen komen uit dezelfde lokale gegevens. Elk cijfer heeft een herleidbare periode, eenheid, peildatum, definitie en bron. Een ontbrekend gegeven raakt alleen de afhankelijke uitkomst.

**Visuele referentie** — Gebruik [het prototype](../../../../project/price_quality_analysis/overzicht_prototype.html) bij de bouw en de visuele acceptatie. Bij verschillen geldt eerst deze specificatie, daarna [design.md](design.md) en tot slot het prototype. Neem de voorbeeldgegevens, berekeningen en demonstratielogica niet over in de applicatie.

**Methode en bron** — Hergebruik [historie en ROIC](../../../../backend/src/aimm/analytics/run_output.py), [multiples](../../../../backend/src/aimm/analytics/valuation.py), [kasbrug](../../../../backend/src/aimm/analytics/kasbrug.py) en [beslisregels](../../../../backend/src/aimm/analytics/decision.py). De aanvullende verhoudingen en vergelijkingsregels staan in [Rekenbasis](design.md#rekenbasis).

## Resultaat

1. **Beslissing.** Toon de laatste lokale slotkoers en daarnaast de analyse met het hoogste nummer, haar eigen koers, datum, nieuwste aanbeveling en vastgelegde keuze. Toon rendement, eis, horizon, koopgrens, houdprijs en stressverlies. Een grenspassage leidt naar herbeoordeling. Behoud de links naar Analyse, beslissing en rapport.
2. **Feiten.** Toon koersverloop, waarderingsbanden, jaarreeksen en financiële kwaliteit volgens het ontwerp. Gebruik het nieuwste toegelaten snapshot voor actuele cijfers. Ontsluit de gedeelde berekeningen ook zonder run via de backend. Zonder analyse blijft [Eerste analyse opstellen](../02-eerste-analyse-opstellen/spec.md) beschikbaar met dezelfde toelating, opdracht en herstelroute.
3. **Onderbouwing.** Houd de these, omgekeerde toets, scenario’s, doorslaggevende aannames, lacunes en het [volgmoment](../volgmoment-model/spec.md) bij het runsnapshot. Toon een nieuwer snapshot apart. Vergelijk met de voorgaande analyse op dezelfde basis. Behoud open punten uit Documenten, Bevestiging en Bedrijfsdata.
4. **Bestaande kaarten.** Integreer Kerncijfers, Koers en Te doen volgens het ontwerp en schrap de losse kaarten Laatste notitie, Dekking en Dividend.

## Meetbare acceptatie

- `sh scripts/check.sh` slaagt. Genereer gewijzigde frontendtypen uit OpenAPI. Toets in de backend de [rekenvoorbeelden](design.md#rekenvoorbeelden) en een splitsing tussen analyse en slot.
- Registreer bij implementatie map `05-overzicht-kwaliteit-prijs` voor stap `overzicht` na `advies` in de [Ahold-keten](../../../../scripts/verify-ahold-keten-live.sh). Zet twee analyses en daarna een nieuwer toegelaten snapshot met afwijkende omzet klaar. Vergelijk op 1280 en 375 px de actuele omzet met dat snapshot, P0, gewogen IRR, vier scenariogrenzen, omgekeerde groei en volgmoment met de betreffende `GET …/analyses/{run_id}`. Waarden gelijk na weergaveafronding, periode en valuta exact. Geen pagina-overloop. Bewaar schermbeelden in `artifacts/acceptatie/`.
- Open een tweede dossier zonder run. Openen start nul opdrachten, **Eerste analyse opstellen** start één opdracht met testprovider. Controleer de overgang van bezig naar opgeslagen analyse.
- Actualiseer [invoerbehoud](../../../../scripts/invoerbehoud.mjs) en toets dat **Naar Activiteit** `#overzicht/activiteit` opent.

## Beoordeelbare acceptatie

Op desktop en telefoon zijn actuele koers, oordeel van toen en reden voor herbeoordeling uit elkaar te houden. Een belegger kan groei, kasconversie en historische waardering vergelijken zonder uitleg open te klappen. Ontbrekende waarden ogen nergens als nul.

## Beschermde invarianten

Lezen start geen import, externe aanvraag, LLM of analyserun en wijzigt geen snapshot, rekenversie, aanbeveling of beslissing. De browser rekent geen financiële waarden uit. Geen nieuwe afkeurregel voor bestaande kwaliteitsoordelen. Analistenramingen blijven buiten de fundamentele analyse. Geen nieuwe grafiekbibliotheek.

## Buiten deze opdracht

Open vervolg na [06 Analistenvisie](../../06-analistenvisie/spec.md) — Aparte analistenkaart met rekenregels en controles (besluit 12 december 2026).

## Acceptatietest eigenaar

`sh scripts/verify-ahold-keten-live.sh --acceptatie` zet beide dossiers klaar. Erwin opent Overzicht op desktop en telefoon, wijst de laatste wijziging aan en bekijkt het dossier vóór de eerste analyse. De proef leest `artifacts/acceptatie/verify-ahold-keten-live.log`.
