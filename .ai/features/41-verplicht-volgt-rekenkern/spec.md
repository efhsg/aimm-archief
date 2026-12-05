# Verplicht volgt de rekenkern, en betaalde rente uit ESEF

**Doel** — Voor elk aandeel betekent "onvolledig" in een snapshot dat de analyse iets mist dat ze echt nodig heeft.
Een begrip is alleen verplicht als de rekenkern het leest voor waardering, opening of kasbrug. Betaalde rente buiten
CFO, die de kasbrug nodig heeft, komt uit ESEF voor elke filer die haar als financieringsstroom tagt.

**Vereiste kwaliteit** — De [principes](../../../CLAUDE.md#principes): bestaande mechanismen (catalogus met
`required_periods`, `IFRS_ESEF`-mapping, de bestaande ESEF-import, de bronregel van Bevestiging, de bestaande
kasbrugtoets met haar grens van 10%, het herlezen na een nieuwe catalogusversie); geen tweede route en geen nieuwe
drempel. ASML is proefgeval. Specreview 293 review_1 verwerkt (VR-01 tot en met VR-08).

**Aanleiding.** Erwin, 5 december 2026: AIMM moet een betrouwbare tool worden, geen geknutsel per aandeel. Bij ASML
bleven na het inlezen van alle documenten vier verplichte begrippen open. Onderzoek (alleen gelezen op aimm-dev en in
de code, git-basis `bb5093da`):

- `pensioenverplichtingen` leest geen enkele module buiten de catalogus; `brutomarge` alleen de ESEF-controle;
  `gewogen_gemiddeld_aantal_aandelen` en `…_verwaterd` alleen de normalisatie.
- `underlying_bedrijfsresultaat` voedt alleen de underlying-marge; `bruto_schuld_zonder_leases` en
  `leaseverplichtingen` alleen de nettoschuld per jaar (`analytics/run_output.py`); ontbreken geeft daar "niet van
  toepassing". De opening gebruikt `bruto_schuld_totaal` (`analytics/basislijn.py`). `betaald_dividend` en
  `inkoop_eigen_aandelen` leest de rekenkern niet; ze voeden het rapport (`rapport_schema.py`) en de AI-vraag
  (`aanbeveling_prompt.py`).
- `betaalde_rente_buiten_cfo` is nodig voor de kasbrug (`analytics/kasbrug.py`). ESEF tagt haar bij ASML, Ahold en
  Shell elk jaar als `ifrs-full:InterestPaidClassifiedAsFinancingActivities` (ASML 2025: 114,5 mln EUR). Bugfix
  esef-tags-en-grote-jaarverslagen liet die mapping weg (ETG-03): de tag zegt niet of er leaserente in zit, en de
  kasbrug trekt rente én leasebetalingen af.
- **Besluiten Erwin, 5 december 2026:** regel 1 (verplicht volgt de rekenkern, strikt toegepast) en de ESEF-rente;
  een dubbel getelde leaserente is hooguit de leaserente en valt binnen de bestaande kasbrugtoets.

## Resultaat

1. **Verplicht volgt de rekenkern.** In `backend/src/aimm/evidence/catalog.py` worden negen begrippen optioneel
   (`required_periods` vervalt): `pensioenverplichtingen`, `brutomarge`, `gewogen_gemiddeld_aantal_aandelen`,
   `gewogen_gemiddeld_aantal_aandelen_verwaterd`, `underlying_bedrijfsresultaat`, `bruto_schuld_zonder_leases`,
   `leaseverplichtingen`, `betaald_dividend` en `inkoop_eigen_aandelen`. Hun `periods`, bron en definitie blijven, dus
   documenten en ESEF blijven ze leveren; het rapport en de AI-vraag lezen ze zoals nu en tonen "niet van
   toepassing" waar een waarde ontbreekt. Het commentaar boven `CATALOG` krijgt één regel: verplicht is alleen een
   begrip dat de rekenkern leest voor waardering, opening of kasbrug; een begrip dat alleen een kengetal, het rapport,
   de AI-vraag of een controle voedt, is optioneel. `CATALOG_VERSION` gaat van 19 naar 20.
2. **Betaalde rente uit ESEF.** `IFRS_ESEF` in `backend/src/aimm/evidence/normalization.py` mapt
   `betaalde_rente_buiten_cfo` op `ifrs-full:InterestPaidClassifiedAsFinancingActivities` (stroom).
   `REPORT_NORMALIZATION_VERSION` gaat omhoog. Het commentaar bij de mapping noemt het besluit: leaserente kan erin
   zitten; de kasbrugtoets vangt dat verschil op. Daarna geldt de bestaande bronregel: de ESEF-waarde telt; een
   gelijke documentwaarde bevestigt haar; een afwijkende documentwaarde geeft een conflict dat Erwin in Bevestiging met
   een keuze oplost, en tot dan meldt de kasbrug dat de rente ontbreekt.
3. **Wat Erwin ziet.** Na de release leest aimm-dev alle jaarverslagen en kwartaalberichten opnieuw (nieuwe
   catalogusversie, bestaande route); een vervangen automatische waarde die hij had gekozen, vraagt in Bevestiging
   opnieuw om een keuze. Daarna importeert Erwin per aandeel in Bedrijfsdata de ESEF-gegevens opnieuw (bestaande
   knop): AIMM haalt de filings opnieuw op en normaliseert ze met de nieuwe mapping. Dan:
   - staat in Bevestiging bij ASML betaalde rente buiten CFO voor 2021–2025 uit ESEF (2025: 114,5 mln EUR), bij
     Ahold en Shell hun eigen ESEF-rente;
   - staan de negen begrippen uit resultaat 1 in Bevestiging onder "Aanvullende gegevens" in plaats van onder "Nodig
     voor fundamentele analyse" (de bestaande groepering op `required`; geen UI-wijziging);
   - noemt een nieuw snapshot ze niet meer als ontbrekend verplicht begrip.

## Meetbare acceptatie

- Pure test van de ESEF-normalisatie in `backend/tests/`: een feit
  `ifrs-full:InterestPaidClassifiedAsFinancingActivities` van 114.500.000 EUR over 2025 geeft
  `betaalde_rente_buiten_cfo` 114.500.000 voor boekjaar 2025; zonder dat feit geen waarneming.
- `sh scripts/check.sh` slaagt.
- De live-proef onder Acceptatietest eigenaar bewijst resultaat 1 en 2 via de API.

## Beoordeelbare acceptatie

De commentaarregel boven `CATALOG` en die bij de mapping zeggen elk in één zin wat resultaat 1 en 2 vastleggen.

## Beschermde invarianten

- De rekenkern, het rapport, de AI-vraag, de kasbrugtoets en haar grens van 10% veranderen niet.
- Documenten lezen dezelfde begrippen als nu: `open_requirements` volgt `periods`, niet `required_periods`.
- Bestaande snapshots, handmatige waarnemingen en keuzes op niet-vervangen waarden blijven bewaard.
- Geen migratie; alleen de module Evidence.

## Buiten deze opdracht

Een regel "0 bij bewezen afwezigheid" voor filers die betaalde rente in de operationele kasstroom taggen (geen huidig
aandeel doet dat); andere verplichte begrippen dan de negen uit resultaat 1; een ESEF-som van leningen (niet
beslisbaar, ETG-03); de leaserente apart uit de ESEF-rente halen; ESEF automatisch opnieuw importeren na een release;
`bruto_schuld_totaal` van EODHD.

## Acceptatietest eigenaar

`sh scripts/verify-verplicht-volgt-rekenkern-live.sh --acceptatie`
Het script maakt ASML aan met ESEF-identifier `724500Y6DUVHQD6OXN27` en importeert ESEF-filing 23718 (gratis,
boekjaren 2023–2025), zonder EODHD en zonder modelbeurt. Het eist via de API van Bevestiging:
- `betaalde_rente_buiten_cfo` uit ESEF met `required` waar: 2023 137,8 mln, 2024 160,0 mln en 2025 114,5 mln EUR (tag
  `ifrs-full:InterestPaidClassifiedAsFinancingActivities` in filing 23718; tolerantie 0,5%);
- voor elk van de negen begrippen uit resultaat 1 dat in de rijen staat: `required` onwaar.
Het log noemt per begrip de uitkomst. Erwin opent ASML → Bevestiging en ziet betaalde rente buiten CFO 2023–2025 met
ESEF als bron onder "Nodig voor fundamentele analyse", en de negen begrippen onder "Aanvullende gegevens".
