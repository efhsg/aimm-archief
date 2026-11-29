# Aanbevelingsopdracht bij een nieuwe analyse

**Doel** — Elke nieuwe analyse start automatisch een opdracht voor een eigen aanbeveling met these en onderbouwing uit actuele documenten en cijfers van die run. Analyse toont het geldige advies of de foutreden.

**Vereiste kwaliteit** — Eén headless beurt via `AIMM_AI_PROVIDER` met de read-only CLI-aanroep van de figure-reader, zonder tools. Vastleggen gaat uitsluitend via `aanbeveling_vastleggen`, ook voor de CLI. Vereist is [Actuele documenten](../.archive/documenten-actueel/spec.md).

## Resultaat

1. **Start.** Op de achtergrond na een nieuwe run uit `POST …/analyses` (201) of handmatig via `POST …/analyses/{run_id}/aanbevelingsopdracht` (202), met de bestaande [Analyse-toegang en effect-/runcontrole](../.archive/18-analysescherm/spec.md#resultaat).
   Per run schrijft alleen de laatst gestarte opdracht. Application bewaart opdrachtstatus (bezig, gereed of mislukt), reden, provider, CLI-versie, model en aanbeveling-id. Equity Intelligence bezit de aanbeveling.
2. **Actualiteit.** P is `snapshot_peildatum` van de run. Bij een niet-actuele uitkomst zoekt de opdracht op P via de zoekrun en toetst opnieuw na extractie van de toegevoegde documenten. Nog steeds niet actueel geeft ‘mislukt’ met reden.
3. **Invoer.** De run levert de opgeslagen koersdatum en, als M, modelzone, gewogen IRR, q, houdgrens, K(q), houdprijs, V0, stressverlies en per scenario gewicht en IRR.
   De beurt krijgt ook documentpassages met ID en positie voor verwachte perioden in de twaalf maanden vóór P, nieuwste eerst tot 300.000 tekens.
4. **Uitvoer.** JSON volgens `AanbevelingInput`. AIMM zet `auteur` op ‘AIMM · {provider} {model} · {datum}’.
   - De oordelen `kwaliteitsoordeel`, `kans`, `risico` en `volgmoment` volgen het [kopcontract van de voorpagina](../.archive/rapport-voorpagina/spec.md#resultaat). Volgmoment heeft `datum` en `drempel` (omslaggetal met begrip en periode).
   - Elke dragende aanname (1–3) heeft `aanname`, `anker`, `bereik`, `tegenbewijs`, `omslagvoorwaarde` en `bronnen`.
5. **Geldigheid.** Weiger elke overtreding met reden, zonder opslag van de aanbeveling.
   - De vier oordelen en dragende aannames voldoen aan 4 en hebben elk minstens één bron. Aannamebronnen zijn onveranderlijke [R2-citaten](../.archive/r2-rapport/spec.md#resultaat) uit de gebruikte extractierevisie.
   - Minstens één bron komt uit het document van de nieuwste verwachte periode op P. De volgdatum ligt na de koersdatum.
   - Bij afwijking van het handelingslabel van de modelzone of bij afwezigheid van dat label is `afwijking` met bron vereist. KOPEN vereist q gehaald.
6. **Analyse.** De advieskaart toont de laatste opdracht als ‘wordt opgesteld’ met starttijd of bij mislukking met de reden. De knop heet **Aanbeveling opstellen**, of **Opnieuw opstellen** als er al een aanbeveling is. Volg [ui.md](../../../.claude/rules/ui.md).
7. **Rapport.** Ook na een mislukte poging toont het rapport het nieuwste advies van de run als het onderbouwd is, met de [bestaande terugval](../.archive/nieuwe-analyse/spec.md#resultaat) als het ontbreekt of geen onderbouwing heeft.

## Meetbare acceptatie

- **Eenheidstests** met normaal en faalgeval per regel. Toets 5, leesbare oude tekstaannames in Analyse, geslaagde testprovideruitvoer met auteur uit 4, ‘mislukt’ zonder advies bij aanhoudende veroudering, ‘mislukt’ met reden bij ongeldige uitvoer en geen opslag bij een ingehaalde opdracht.
- **API-proef.** De handmatige POST geeft 202. Een run onder een ander aandeel geeft 404 zonder opdracht. Toets 7 na een mislukte herpoging bij een onderbouwd advies.
- `sh scripts/check.sh` slaagt. Ketenstappen `advies` en `usdadvies` schrijven volgens 5 met periodedekking per run. `r2advies`, `tekstruimte` en `voorpagina` lezen vooraf gevulde adviezen. Behoud de bestaande weigeringstoetsen.
- Registreer `aanbeveling-opdracht` bij deze vijf stappen en bij `aanbeveling` (afhankelijk van `actualiteit`). Maak een Ahold-analyse met een snapshot op de peildatum van de actualiteitsproef. Verwacht ‘gereed’ binnen 30 minuten. Toets 4–5 en een bron uit het echte 2026-Q3-bericht. Vergelijk tekst, vindplaats en revisie van één aannamecitaat met de gebruikte passage.
- De PDF toont op p. 1 ‘ADVIES · O’ en de vier onderbouwingskoppen uit 4.

## Beoordeelbare acceptatie

De onderbouwing duidt het bedrijf op basis van de berichten van 2026. Modelcijfers blijven herkenbaar als modeluitkomsten.

## Beschermde invarianten

- Geen HTTP- of LLM-aanroep binnen een open transactie. Een nieuwe analyse en het lezen van Analyse doen geen webrequest en wachten niet op de opdracht.
- Bestaande aanbevelingen en beslissingen veranderen niet en blijven leesbaar.
- De CLI-beurt krijgt geen AIMM-geheim en geen tools.

## Acceptatietest eigenaar

`sh scripts/verify-ahold-keten-live.sh --acceptatie` draait de ketenproeven en bereidt de faalproef voor. Erwin opent de gemelde aanbevelingsrun, leest het advies en kiest **Rapport**. In de faalproef start hij de opdracht handmatig en ziet hij ‘wordt opgesteld’ met starttijd, gevolgd door de foutreden.

## Buiten deze opdracht

Chat, sessiehervatting, nieuws en persberichten, automatisch herbeoordelen zonder nieuwe analyse, oordelen uit andere runs en vergelijking tussen runs. De kasbrugtoets en het gevoeligheidsraster als invoer en de aannametabel op de rasterpagina blijven open tot de bronspecs beschikbaar zijn.
