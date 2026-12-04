# Documenten: de knop dicht het gat niet en het gat zegt niet wat het kost

**Status:** open
**Vastgelegd:** 4 december 2026 (Erwin, beoordeling van het periodenraster uit bugfix 09: "punten 1–3")
**Herkomst:** code op `main` na run 317 (bugfix 09), alleen gelezen; geldt voor elk aandeel.
**Git-basis bij onderzoek:** `4359cf6`
**Specreview:** 293 review_1 verwerkt (R1-01 tot en met R1-09)
**Ontwerp:** [design.md](design.md); [Schermen en huisstijl](../../../.claude/rules/ui.md); vorige stap:
[bugfix 09](../.archive/09-documenten-taakgericht/report.md)

Doel: een klik op Rapporten zoeken probeert echt iets anders, Erwin ziet wat een ontbrekende periode kost, en
het raster past op een telefoon. Vereiste kwaliteit: alleen opgeslagen waarden en bestaande mechanismen.

## Symptoom

Bij ASML staan jaarverslag 2022 en 2023 en de kwartalen 2026-Q2 en 2026-Q3 als `ontbreekt`, met als oorzaak
"www.sec.gov weigerde de toegang". Drie problemen:

1. **De knop lost het gat niet op.** Een nieuwe zoekrun vraagt het model zonder de adressen die vorige keer
   weigerden. Het model noemt dan meestal dezelfde adressen van `www.sec.gov` opnieuw, en die weigeren
   opnieuw. Erwin wacht minuten op dezelfde uitkomst.
2. **Het gat zegt niet wat het kost.** Bevestiging meldt begrippen met "aandacht nodig". Documenten zegt
   niet welke daarvan op een ontbrekende periode wachten.
3. **Op de telefoon valt het nieuwste jaar weg.** Vijf jaarkolommen van minstens 104 px passen niet in 375 px.
   Het raster scrollt, en 2026 staat rechts buiten beeld.

## Oorzaak

1. `run_report_search` bouwt `ReportSearchRequest(security.company_name, security.isin, search.periods)`
   zonder `excluded_urls` (`backend/src/aimm/application/use_cases.py:1240`). Het veld en de modelvraag
   bestaan al (`contracts.py`, `adapters/report_prompt.py:61`), maar niemand vult ze.
2. `OpenPeriodResponse` levert alleen periode en kandidaat (`backend/src/aimm/application/http.py:469`).
   De open vereisten per periode (`open_requirements` in `completeness.py`) gebruikt alleen de figure-run.
3. `.period-grid td` heeft `min-width: 104px` (`frontend/src/app/globals.css:1591`). Een ontbrekend vakje
   toont de badge `ontbreekt` (`security-documents.tsx:971`), die die breedte nodig heeft.

## Gewenst gedrag

Volgens [design.md](design.md):

1. **Uitsluiten wat de vorige keer overgeslagen werd.** Een nieuwe zoekrun geeft het model als
   `excluded_urls` de adressen die de direct vorige zoekrun van dit aandeel `overgeslagen` heeft, behalve
   die met een reden "periode … is niet gevraagd". AIMM slaat geen kandidaat zelf over omdat hij in die lijst
   staat: noemt het model zo'n adres toch, dan haalt AIMM het gewoon op. Zo probeert de volgende klik een
   herstelde bron (zoals `www.sec.gov` na de User-Agent-fix) weer. Eigenaar: Application
   (`run_report_search`). Evidence levert de adressen: `running_report_search` geeft ook de overgeslagen
   adressen van de zoekrun daarvóór. Geen migratie, geen nieuwe importgrens.
2. **Wat wacht.** `OpenPeriodResponse.waiting` is een lijst begripssleutels: de begrippen met een open
   vereiste (`open_requirements`) waarvan het `calendar_label` gelijk is aan het label van de periode.
   Eigenaar: Evidence; `open_report_periods` geeft de noteringen via Securities door, zoals
   `start_report_search`. Application geeft het veld door; frontendtypen via `sh scripts/api-types.sh`.
3. **Kop.** Is de vereniging van alle `waiting` niet leeg, dan volgt na de antwoordzin "{n} begrippen in
   Bevestiging wachten hierop." (bij één: "1 begrip in Bevestiging wacht hierop."), met het deel tot
   "Bevestiging" als link naar `#bevestiging`. Heeft de laatste zoekrun minstens één kandidaat
   overgeslagen, dan staat onder de knoppen: "Rapporten zoeken probeert eerst andere bronnen dan de
   adressen die vorige keer werden overgeslagen."
4. **Oorzaakregel.** Onder elke regel "Niet opgehaald: …" staat, als een van haar perioden iets heeft
   wachten: "Wachten hierop: {n} begrippen voor {label}, {m} voor {label}." (enkelvoud bij 1). Alleen
   perioden met n > 0, oudste eerst; zonder zulke perioden vervalt de zin.
5. **Tekens in het raster.** Een ontbrekend vakje toont een kruis (stroke-icoon in een vlak in `--err-bg`,
   kleur `--err`) met toegankelijke naam "{Jaarverslag | Kwartaalbericht} {label} ontbreekt", in plaats van
   de badge. De voet krijgt een legenda: vinkje "document", kruis "ontbreekt", "– niet gevraagd". Op
   ≥ 820 px zijn vakjes minstens 72 px breed. Op < 820 px:
   - vakjes minstens 48 px met 2 px binnenruimte; de rijkoppen zijn "Jaar" en "Q1" tot en met "Q4", met
     "Jaarverslag" en "Kwartaal 1" tot en met "Kwartaal 4" als toegankelijke naam;
   - het raster heeft geen zijmarge binnen de kaart;
   - een uitzonderingsbadge staat onder het vinkje in plaats van ernaast.
   Daarmee past een raster van vijf jaren in 375 px. Bij meer jaren scrollt het raster in zijn eigen
   `table-box`, zoals in 09; de pagina scrollt nooit horizontaal.
6. **Wat Erwin ziet.** Na de release opent Erwin ASML → Documenten op aimm-dev:
   - na de antwoordzin het aantal begrippen in Bevestiging dat wacht, als link;
   - onder de oorzaakregel per ontbrekende periode hoeveel begrippen wachten;
   - kruisen in plaats van badges `ontbreekt`, en op zijn telefoon 2022–2026 in één beeld;
   - na een klik op Rapporten zoeken: een vinkje waar het model een andere bron vond, of dezelfde
     oorzaakregel als het geen andere vond. Dat de vorige adressen niet opnieuw zijn gevraagd, bewijst de
     ketenstap, niet het scherm.
   De aantallen hangen af van de stand van ASML en de andere sessie; het rapport noemt ze daarom niet.

## Acceptatie

- Pure test in `backend/tests/test_rapporten_zoeken.py` van de selectie van `excluded_urls`. Normaal geval:
  de `overgeslagen` adressen van de vorige zoekrun worden uitgesloten. Faalgeval: een adres dat de vorige
  zoekrun `toegevoegd` heeft, dat alleen een oudere zoekrun oversloeg, of met reden "periode … is niet
  gevraagd", wordt niet uitgesloten.
- Pure test in `backend/tests/test_documentperioden.py`. Normaal geval: een open vereiste voor begrip X met
  label 2023 zet X in `waiting` van open periode 2023. Faalgeval: een vereiste met label 2024 staat niet bij
  2023.
- `sh scripts/check.sh` slaagt.
- `sh scripts/verify-ahold-keten-live.sh --acceptatie` draait de stap `documententaak`; de tabelregel krijgt
  map `10-documenten-gaten-dichten` erbij. Na de bestaande zoekrun start de stap een tweede met een vaste
  vinder die controleert dat `request.excluded_urls` precies het `http://`-adres van de eerste bevat, en
  geen kandidaat noemt. De stap controleert via de API: de tweede zoekrun is `gereed`; elke open periode
  heeft een lijst `waiting`; de overgeslagen periode is nog open met de kandidaat van de eerste zoekrun. Hij
  drukt `waiting` van die periode en het aantal jaren in het raster af.
  Erwin opent Ahold → Documenten in de acceptatieomgeving op 375 en 1280 px. Hij ziet een kruis bij de
  overgeslagen periode, de legenda en de zin onder de knoppen. Op 375 px scrollt de pagina niet
  horizontaal; bij hooguit vijf jaren scrollt ook het raster niet.

## Buiten deze opdracht

- De HTTP 403 van `www.sec.gov` zelf (andere sessie).
- "Alle cijfers opnieuw lezen" uit de voet halen; Erwin koos alleen punten 1–3.
- Een ander soort document tonen per vinkje (persbericht of jaarverslag); dat staat in de lezer.
