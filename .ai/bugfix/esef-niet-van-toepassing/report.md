# ESEF niet van toepassing buiten de EU

**Status:** open
**Doel:** het dossier zegt eenduidig wat er ontbreekt. Bij een aandeel buiten de EU en de EER zonder ESEF (Apple,
Fiserv, Nvidia) zegt Inrichten terecht "Zonder ESEF", maar Bedrijfsdata toont ESEF als "geblokkeerd" met "Ontbreekt:
ESEF." en Bevestiging meldt "deze bron ontbreekt". Dat suggereert een fout of een handeling voor Erwin.
**Vereiste kwaliteit:** de [principes](../../../CLAUDE.md#principes); KISS en YAGNI; [ui.md](../../../.claude/rules/ui.md).
Alleen weergave in `frontend/src/components/company-data.tsx`, `security-confirmation.tsx` en `security-dossier.tsx`
(dat geeft de security door), met één gedeelde functie op basis van de bestaande `withoutEsef` en `EEA`. Geen
API-wijziging, geen nieuw element. Ontwerp: [design.md](design.md).
**Vastgelegd:** 8 december 2026, na de Apple-proef op aimm-dev (besluit Erwin: "Ja, schrijven").

## Symptoom

Apple op aimm-dev, na "Zonder ESEF" in Inrichten:
- Bedrijfsdata: rij ESEF met badge "geblokkeerd", "Geen geldige ESEF-identifier", "Nog niet geïmporteerd" en de knop
  "Rapportage-identiteit zoeken"; de statusregel zegt "Ontbreekt: ESEF.";
- Bevestiging: "Geen ESEF-identifier: deze bron ontbreekt in de bevestiging."

## Oorzaak

`company-data.tsx` (`blocked`, `esefRow`, `statusText`, "Alle bedrijfsdata importeren" via `run(PARTS)`) en
`security-confirmation.tsx` (`missing_sources`) kennen het besluit "zonder ESEF" (`without_esef_on`) niet. Inrichten
gebruikt `withoutEsef` en `EEA`; het Te doen-punt valt al weg via `hideMissingEsef` in `security-dossier.tsx`.

## Gewenst gedrag

1. **Niet van toepassing.** Eén functie in `company-data.tsx` (bijvoorbeeld `esefNotApplicable(security)`) is waar
   als `withoutEsef(security)` geldt en het ISIN-land buiten `EEA` ligt. Inrichten, Bedrijfsdata en Bevestiging
   gebruiken die. Is zij waar, dan:
   - toont Bedrijfsdata de rij ESEF met badge "niet van toepassing" (`badge-neutral`), bereik "Alleen voor noteringen
     in de EU en de EER", zonder knop;
   - telt ESEF niet mee in de statusregel ("Ontbreekt: …"), en importeert "Alle bedrijfsdata importeren" ESEF niet
     (zoals `startImport` met `skip` al doet), zodat er geen "geblokkeerd" of "niet volledig afgerond" volgt;
   - toont Bevestiging de regel "Geen ESEF-identifier: deze bron ontbreekt in de bevestiging." niet. Het Te doen-punt
     valt al weg (`hideMissingEsef`); dat blijft zo.
2. **EU en EER blijven zoals nu.** Een aandeel met een ISIN uit de EER zonder ESEF houdt "geblokkeerd" en de
   bestaande meldingen: daar hoort ESEF er te zijn.
3. **Wat Erwin daarna ziet:** bij Apple staat in Bedrijfsdata ESEF als "niet van toepassing" en noemt de statusregel
   ESEF niet; Bevestiging noemt ESEF niet als ontbrekende bron.

## Acceptatie

- Geen nieuwe unittest: het is alleen weergave ([testing.md](../../../.claude/rules/testing.md)).
- `sh scripts/check.sh` slaagt, net als de tests die `sh scripts/verify-select.sh main` noemt.
- `sh scripts/verify-esef-niet-van-toepassing-live.sh --acceptatie` importeert Apple (AAPL.US) "zonder ESEF", met
  de opbouw van `verify-rente-niet-apart-gemeld-live.sh`, en noemt de dossierpagina. Erwin ziet daar drie dingen:
  in Bedrijfsdata ESEF als "niet van toepassing" zonder knop; een statusregel zonder ESEF; in Bevestiging geen regel
  "Geen ESEF-identifier…".

## Beschermde invarianten

- Een aandeel met ESEF-identifier toont en importeert ESEF zoals nu.
- De API en `missing_sources` veranderen niet.

## Buiten deze opdracht

- De knop "Toch zoeken in Gegevens" in Inrichten blijft; daarmee kan Erwin ESEF alsnog koppelen.

## Reparatie

- Bedrijfsdata nam ESEF altijd mee in de statusregel en bulkimport. Bevestiging toonde de melding rechtstreeks uit `missing_sources`.
- `esefNotApplicable` gebruikt `withoutEsef` en `EEA`. Voor een aandeel buiten de EER met het besluit ‘Zonder ESEF’ toont Bedrijfsdata de neutrale badge en het bereik zonder handeling. De statusregel en de gedeelde importroute slaan ESEF over. Bevestiging krijgt het aandeel mee en laat de ESEF-melding in dit geval weg.
- De bestaande browserproef importeert Microsoft na de automatische import opnieuw via ‘Alle bedrijfsdata importeren’. Ze verwacht zes afgehandelde onderdelen en een afgeronde import. Vóór de wijziging telde de bulkimport ESEF als zevende, geblokkeerd onderdeel. De live-proef zet Apple (AAPL.US) zonder ESEF klaar en toont de links naar Bedrijfsdata en Bevestiging.
