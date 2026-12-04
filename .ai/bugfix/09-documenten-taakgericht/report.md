# Documenten zegt niet wat er ontbreekt en wat Erwin kan doen

**Status:** open
**Vastgelegd:** 4 december 2026 (Erwin, ASML op aimm-dev: "de pagina Documenten is erg onduidelijk")
**Herkomst:** aimm-dev alleen gelezen (documenten, zoekrun en figure-runs van ASML,
`00ec33a7-cf54-4a01-9658-0bc0328edebf`); code op `main`. Geldt voor elk aandeel.
**Git-basis bij onderzoek:** `2b7be13`
**Besluiten:** specreview 293 review_1 verwerkt; Erwin, 4 december 2026: Aandacht kijkt over alle zoekruns
(R1-03), en de primaire knop is Rapporten zoeken (R1-04)
**Ontwerp:** [design.md](design.md); [Schermen en huisstijl](../../../.claude/rules/ui.md)

Doel: Erwin ziet op Documenten in één blik welke perioden gedekt zijn, wat ontbreekt en waarom, en welke
knop het oplost. Vereiste kwaliteit: alleen opgeslagen waarden, geen tweede route naast de bestaande zoekrun,
figure-run en extractie.

## Symptoom

Bevestiging van ASML meldt 6 begrippen met "aandacht nodig". Documenten toont niet waarom. Op aimm-dev:

- 10 documenten in kaarten, op toevoegmoment, zonder periode. 8 komen uit één zoekrun; 2 zijn statistiek.
- De zoekrun van 4 december 01:57 (Codex, `gpt-6.1-sol`) vroeg 12 perioden. 8 kandidaten zijn toegevoegd.
  4 zijn overgeslagen met "HTTP 403": 2026-Q3, 2026-Q2, 2023 en 2022, alle van `www.sec.gov`. Dat staat
  als volledige URL in een lijst van 12 regels; de jaarverslagen staan op regel 11 en 12.
- Elke kaart heeft de groene badge "extractie gereed". Vijf kwartaaldocumenten tonen "0 geaccepteerd,
  0 afgewezen". Het model las ze wel; het vond niets.
- De kop heeft drie gelijke knoppen: Alle cijfers opnieuw lezen, Document toevoegen en Rapporten zoeken.
  Zoeken in documenten staat er boven.
- Een mislukte figure-run ("onderbroken door een herstart", 13:54) stond als grijze tekstregel in een kaart.
  Een latere run van hetzelfde document is inmiddels `gereed`.

## Oorzaak

- `frontend/src/components/security-documents.tsx` toont elk gegeven even zwaar. Er is geen samenvatting, geen
  blok voor wat aandacht vraagt en geen ingeklapte sectie (ui.md, *Taakgericht* en *Ingeklapte secties*).
- `reportSearchLabel` en de kandidatenlijst tonen provider, model, volledige URL en de ruwe reden. Dat
  botst met ui.md, *Geen ruwe API-waarden*.
- `EXTRACTION_BADGE` geeft elke status een badge, ook `gereed`. `figuresLabel` gebruikt "geaccepteerd";
  de woordenlijst van ui.md verbiedt dat woord.
- `DocumentResponse` heeft geen periode. Alleen de laatste zoekrun koppelt een periode aan een
  `document_id`. `coverage()` in `backend/src/aimm/evidence/actualiteit.py` leidt de periode af over
  alle zoekruns, maar de API levert die niet. Ook welke gevraagde perioden nog zonder document zijn, staat
  alleen in die functie.

## Gewenst gedrag

Volgens [design.md](design.md):

1. **Periode per document (API).** `DocumentResponse.periods` is een lijst van `ReportPeriodResponse`
   (`kind`, `label`, `start`, `end`). De lijst bevat elke periode waarvoor een zoekrun van dit aandeel het
   document `toegevoegd` of `al aanwezig` vond, met een label uit de gevraagde perioden van die zoekrun.
   Dat is dezelfde selectie als `coverage()`; beide gebruiken één functie. Een ingetrokken document en
   een upload die geen zoekrun vond, krijgen een lege lijst. Eigenaar: Evidence. Application geeft het
   veld door. De frontendtypen komen uit `sh scripts/api-types.sh`; `api-client.ts` leest het veld.
   Er komt geen migratie en geen importgrens wijzigt.
2. **Open perioden (API).** `GET /api/v1/securities/{id}/report-searches/open-periods` geeft elke periode
   die een zoekrun van dit aandeel ooit vroeg en die geen actief document dekt (dezelfde selectie als
   `coverage()`), met `kind`, `label`, `start`, `end` en `candidate`: de laatste kandidaat voor dat label
   over alle zoekruns (nieuwste zoekrun, laatste in de volgorde), als `ReportCandidateResponse`, of leeg.
   Nieuwste periode-eind eerst. Eigenaar: Evidence, zonder netwerk; Application geeft het door.
3. **Kop.** De kop heet "Documenten" en heeft één samenvattingsregel uit opgeslagen waarden: aantal
   documenten, gedekte boekjaren, aantal gedekte kwartalen en aantal aandachtspunten. Een periode is gedekt
   als een document dat niet is ingetrokken haar in `periods` heeft. De kop heeft twee knoppen:
   **Rapporten zoeken** primair (de bestaande knop, met "Opnieuw zoeken" en de bestaande bevestiging bij
   een lopende zoekrun) en **Document toevoegen** secundair. Alle cijfers opnieuw lezen gaat uit de kop.
4. **Aandacht.** Dit blok staat er alleen als er een regel is. Elke regel heeft een statusbadge, een
   onderwerp, de oorzaak in gewone taal en waarvoor het nodig is. Zie design.md voor de vaste teksten. Er
   zijn vier soorten regels:
   - **Open periode.** Elke periode uit regel 2. Badge `ontbreekt`. De oorzaak komt van `candidate`.
     Zonder kandidaat luidt ze "niet gevonden"; is de kandidaat `toegevoegd` of `al aanwezig`, dan luidt ze
     "document ingetrokken". Geen eigen knop: de primaire knop in de kop zoekt opnieuw.
   - **Zoekrun mislukt.** De laatste zoekrun is `mislukt`. Badge `mislukt`; geen eigen knop.
   - **Cijfers lezen mislukt.** De laatste figure-run van een document is `mislukt`. Badge `mislukt`,
     knop **Opnieuw lezen** (de bestaande `startFigures`).
   - **Uitlezen mislukt.** De laatste extractie is `mislukt`. Badge `mislukt`, knop **Opnieuw uitlezen**
     (de bestaande `startExtraction`).
   Is de reden precies `HTTP <n>`, dan vertaalt het scherm haar: 401 en 403 worden "{domein} weigerde de
   toegang", 404 en 410 worden "{domein} heeft het document niet (meer)", elke andere code wordt
   "{domein} gaf foutcode {n}". Andere redenen komen er ongewijzigd te staan; AIMM schrijft ze al in het
   Nederlands. Dezelfde regels gaan via `report()` naar Te doen, in plaats van alleen mislukte extracties.
5. **Tabel.** De documentkaarten worden een tabel met de kolommen Periode, Soort, Cijfers en Document.
   - Volgorde: het eind van de laatste periode, nieuwste eerst; bij gelijk eind eerst het boekjaar. Een
     document zonder periode staat onderaan, nieuwste toevoeging eerst. Periode toont dan "–".
   - Cijfers: "{a} waarnemingen · {r} afgewezen". Bij een run zonder modelbeurt (`gereed`, `model`
     leeg) staat er "niets gevraagd". Bij 0 en 0 met modelbeurt staat er "geen waarden gevonden". Een
     document zonder figure-run krijgt "–".
   - Een badge staat er alleen bij een uitzondering: extractie `bezig`, `geen tekst` of `mislukt`, cijfers
     `wordt gelezen` of `mislukt`, of `ingetrokken`. Zonder uitzondering is er geen badge, ook niet
     "extractie gereed".
   - Een klik op de rij klapt haar open. Dan staan er de bron (domein als link naar de volledige URL, met
     het moment van ophalen), type, grootte en pagina's, het moment van toevoegen, de afgewezen waarden
     en de bestaande acties. Daarbij opent de lezer, zoals nu.
6. **Ingeklapt.** Twee secties staan dicht, met een titelregel volgens ui.md. `Fold` verhuist van
   `security-analyses.tsx` naar `ui.tsx`, want een tweede scherm gebruikt hem nu.
   - **Laatste zoekrun.** Een rij per kandidaat met periode, soort, uitkomst en bron, plus een rij "niet
     gevonden" per gevraagde periode zonder kandidaat. De bron is het domein, als link alleen bij een
     http(s)-adres; anders het adres als tekst. Verder de bestaande voortgang. De sectie opent vanzelf
     bij `bezig` en `mislukt`.
   - **Zoeken in documenten.** De bestaande zoekfunctie. Ze staat onder de tabel.
7. **Weg van het scherm.** Provider en model van zoekrun en figure-run komen niet meer op Documenten. De
   API houdt ze. Het item *AI-beurten zichtbaar* toont ze later bij de analyse. Gegevens is volgens
   ui.md alleen voor aandeel en rapportage-identiteit.
   De badgetabel van ui.md krijgt `wordt gelezen` en `wordt gezocht` onder `badge-info`.
8. **Alle cijfers opnieuw lezen** wordt een secundaire knop in de voet van de tabel. Hij doet hetzelfde
   als nu.
9. **Wat Erwin ziet.** Na de release opent Erwin ASML → Documenten op aimm-dev. Hij ziet:
   - de kop "10 documenten · boekjaren 2024 en 2025 · 6 kwartalen · 4 aandachtspunten";
   - Aandacht met vier regels `ontbreekt`: Kwartaalbericht 2026-Q3 en 2026-Q2, Jaarverslag 2023 en 2022,
     elk met "www.sec.gov weigerde de toegang", en in de kop de primaire knop Rapporten zoeken;
   - een tabel die begint met 2026-Q1, met 2025 (Jaarverslag, 9 waarnemingen · 11 afgewezen) en 2024
     (Jaarverslag, 18 waarnemingen · 11 afgewezen), vijf kwartaalberichten met "geen waarden gevonden", en
     onderaan de twee statistiekdocumenten met "–";
   - geen URL, geen model en geen badge "extractie gereed" zolang hij niets openklapt.
   In Te doen staan dezelfde vier punten met "Naar Documenten". De aantallen gelden voor de stand van
   4 december; de andere sessie kan ze veranderen.

## Acceptatie

- Pure test van de periodeselectie in een nieuw `backend/tests/test_documentperioden.py`. Normaal geval: een
  kandidaat `toegevoegd` voor de gevraagde periode 2024 geeft het document periode 2024, en 2024 is geen
  open periode. Faalgeval: een kandidaat `overgeslagen` voor 2024 geeft geen periode, en 2024 is open met
  die kandidaat; een label dat niet gevraagd is, geeft geen periode en geen open periode.
- `sh scripts/check.sh` slaagt (die controleert ook de gegenereerde typen).
- `sh scripts/verify-ahold-keten-live.sh --acceptatie` draait de stap `documententaak`. Die stap komt in
  de stappentabel met map `09-documenten-taakgericht`, keep `ja` en afhankelijkheid `actualiteit`; de functie
  `stap_documententaak` staat ná `stap_aanbeveling` (`test_actualiteit_proeftoegang.py` knipt het script
  tussen die twee). De stap leest eerst via de API de gedekte perioden (`periods` van alle documenten). Dan
  start ze één zoekrun met een vaste vinder, zoals `stap_actualiteit`. Die vinder noemt één kandidaat: een
  `http://`-adres voor de eerste gevraagde periode die niet gedekt is. Is er zo'n periode niet, dan faalt
  de stap met "geen open periode zonder document". De stap controleert via de API:
  - elk document dat een zoekrun in `actualiteit` heeft toegevoegd (de vaste vinder: 2025-Q1, 2025-Q2,
    2025-Q3; de live zoekrun: 2026-Q1, 2026-Q2, 2026-Q3) heeft precies die periode in `periods`;
  - de Q4-berichten die de basis via een URL toevoegde, hebben een lege `periods`;
  - de nieuwe zoekrun is `gereed` met die kandidaat `overgeslagen` en reden "geen https-adres";
  - geen document heeft die periode in `periods`, en `open-periods` noemt haar met die kandidaat.
  Erwin opent Ahold → Documenten in de acceptatieomgeving. De tabel begint met 2026-Q3 tot en met
  2026-Q1, dan 2025-Q3 tot en met 2025-Q1, elk met zijn periode; de Q4-berichten staan onderaan met "–".
  Onder Aandacht staat de overgeslagen periode met "geen https-adres". In Te doen staat dezelfde periode
  met "Naar Documenten". Hij vergelijkt het scherm met design.md op 375 en 1280 px.

## Buiten deze opdracht

- De ontbrekende ASML-gegevens en de HTTP 403 van `www.sec.gov` (andere sessie).
- Een periode voor een upload. Die blijft "–" tot een zoekrun het document vindt (`al aanwezig`).
- De lezer, het verwijderblok, het brontypeformulier en de teksten van redenen uit de backend.
