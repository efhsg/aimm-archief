# Identiteit zonder ISIN-koppeling

**Status:** open
**Doel:** elk aandeel komt zonder handwerk door stap 1 van Inrichten, "Rapportage-identiteit bevestigen". Blijft
een keuze nodig, dan meldt het overzicht dat ook in Te doen.
**Vereiste kwaliteit:** de [principes](../../../CLAUDE.md#principes); KISS en YAGNI. Bestaande mechanismen:
`establish_reporting_identity` in `backend/src/aimm/application/use_cases.py`, `mark_without_esef` en de punten van
Bedrijfsdata (`points` in `frontend/src/components/company-data.tsx`). Geen nieuwe bron, geen nieuw scherm, geen
nieuw endpoint.
**Vastgelegd:** 8 december 2026, na het inrichten van Fiserv (besluit Erwin: "Bugfixrapport schrijven").

## Symptoom

Bij Fiserv (ISIN `US3377381088`) bleef stap 1 staan met "Geen kandidaat met ISIN-koppeling heeft rapportages in het
register." Erwin moest zelf "Geen van deze: verder zonder ESEF" kiezen. Te doen zei ondertussen "Niets vraagt nu een
handeling".

## Oorzaak

1. `establish_reporting_identity` zet een aandeel vanzelf op "zonder ESEF" alleen als **geen enkele** kandidaat
   rapportages heeft. Bij Fiserv had een kandidaat zonder ISIN-koppeling wel rapportages. Zo'n kandidaat kiest AIMM
   nooit vanzelf, maar hij hield de automatische stap tegen.
2. Te doen verzamelt alleen punten van de onderdelen. Een open rapportage-identiteit levert geen punt op. Alleen een
   ontbrekende EODHD-identifier doet dat (`gegevens|eodhd`).

## Gewenst gedrag

1. **Zonder ESEF als geen ISIN-gekoppelde kandidaat rapportages heeft.** `establish_reporting_identity` zet het
   aandeel op "zonder ESEF" zodra geen kandidaat zowel `isin_linked` als `has_reports` is. Dat vervangt de huidige
   voorwaarde "geen kandidaat heeft rapportages". Precies één kandidaat met beide controles wordt bevestigd, zoals
   nu. Meer dan één blijft een keuze. Aanvaard gevolg: een EU-onderneming die het register niet aan haar ISIN
   koppelt, gaat ook door als "zonder ESEF", met EODHD en waar mogelijk SEC. Punt 2 maakt dat zichtbaar.
2. **Te doen noemt de identiteit.** Bedrijfsdata geeft in `points` (met `security` als extra argument, via de
   bestaande `reportingIdentity` en `withoutEsef` in `company-data.tsx`) het punt `gegevens|identiteit`, vóór
   `bedrijfsdata|datasets`, als de EODHD-identifier er is en:
   - er geen identiteit is en het aandeel niet "zonder ESEF" is: "Rapportage-identiteit", status "keuze nodig",
     reden "Kies in Inrichten de onderneming of ga verder zonder ESEF.";
   - het aandeel "zonder ESEF" is met een ISIN uit de EU of EER: "Rapportage-identiteit", status "onvolledig", reden
     "Zonder ESEF: ongebruikelijk voor een ISIN uit de EU. Zoek in Gegevens." De landenset `EEA` verhuist van
     `dossier-setup.tsx` naar `company-data.tsx`; `dossier-setup.tsx` importeert haar, zodat geen importcyclus
     ontstaat.
3. **Wat Erwin daarna ziet:**
   - Een nieuw aandeel zonder ISIN-gekoppelde kandidaat met rapportages gaat in Inrichten meteen door naar stap 2.
     Stap 1 toont de bestaande tekst "Zonder ESEF", voor een ISIN uit de EU met "ongebruikelijk" en "Toch zoeken in
     Gegevens".
   - Bij een ISIN uit de EU staat dan "Rapportage-identiteit · onvolledig" in Te doen, tot hij in Gegevens een
     identiteit bevestigt.
   - Vraagt stap 1 toch een keuze (twee kandidaten met beide controles, of het register is onbereikbaar), dan staat
     "Rapportage-identiteit · keuze nodig" in Te doen.

## Acceptatie

- De bestaande integratietest
  `test_establish_returns_search_response_for_a_candidate_without_isin_link` in
  `backend/tests/test_reporting_identity_integration.py` wordt het normaalgeval, met een nieuwe naam (zoals
  `test_establish_records_without_esef_for_candidates_without_isin_link`) en nieuwe asserts: kandidaten met
  rapportages zonder ISIN-koppeling geven `without_esef` en een datum in `without_esef_on`.
- `test_establish_confirms_the_preselected_identity_and_listing` blijft het faalgeval: met een ISIN-gekoppelde
  kandidaat met rapportages wordt die bevestigd, niet "zonder ESEF". Geen nieuwe test.
- `sh scripts/check.sh` slaagt, net als de integratietests die `sh scripts/verify-select.sh main` noemt.

## Beschermde invarianten

- Een aandeel met precies één ISIN-gekoppelde kandidaat met rapportages (ASML, Ahold Delhaize) krijgt die als
  rapportage-identiteit, zoals nu.
- Een bestaande identiteit of "zonder ESEF" verandert niet; er is geen migratie.
- Zoeken in Gegevens en "Toch zoeken in Gegevens" werken zoals nu, ook na "zonder ESEF".

## Buiten deze opdracht

- Een regel per land of beurs (bijvoorbeeld "ISIN buiten de EER is altijd zonder ESEF").
- Andere meldingen of teksten van de identiteitszoektocht.

## Reparatie

- Een kandidaat met rapportages maar zonder ISIN-koppeling hield automatisch verdergaan tegen.
  `establish_reporting_identity` gebruikt nu `mark_without_esef` als geen kandidaat beide
  kenmerken heeft. De bestaande bevestiging en keuze blijven in dezelfde route.
- Bedrijfsdata gaf geen identiteitspunt door aan Te doen. Bij een EODHD-identifier levert
  Bedrijfsdata nu vóór het datasetpunt ‘keuze nodig’ voor een open identiteit en ‘onvolledig’
  voor ‘zonder ESEF’ bij een ISIN uit de EU of EER. Inrichten gebruikt dezelfde landenset.
- De hernoemde integratietest
  `test_establish_records_without_esef_for_candidates_without_isin_link` controleert de status
  `without_esef` en de datum in de API-respons en opslag. Onder de oude voorwaarde zou de
  statusassert falen met `choice`. De bestaande test voor automatische bevestiging is behouden.
- De browserproef verwachtte een lege lijst bij een open rapportage-identiteit. De bestaande
  proef in `scripts/invoerbehoud.mjs` verwacht nu ‘Rapportage-identiteit’ met ‘keuze nodig’.
  Na verdergaan zonder ESEF voor het EU-aandeel verwacht zij ‘onvolledig’. Zonder
  EODHD-identifier verwacht zij het identifierpunt en geen identiteitspunt.
  Het nagebootste keuzeantwoord bevat nu twee kandidaten met beide controles.
- De controle op ‘onvolledig’ liet ook een tweede identiteitspunt toe. De browserproef
  controleert na ‘verder zonder ESEF’ voor het EU-aandeel weer dat ‘Geen ESEF-identifier’
  ontbreekt zodra ‘Rapportage-identiteit · onvolledig’ zichtbaar is. De proef faalt als
  beide meldingen in Te doen staan.
