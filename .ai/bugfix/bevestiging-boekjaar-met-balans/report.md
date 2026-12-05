# Bevestiging: het boekjaarfilter toont ook de balans aan het einde van dat jaar

**Status:** open
**Vastgelegd:** 5 december 2026 (acceptatie van run 330, spec 41; bevinding R2-F1)
**Herkomst:** code op `main` na run 330, alleen gelezen; geldt voor elk aandeel.
**Git-basis bij onderzoek:** `3be236b7`
**Specreview:** 293 review_1 verwerkt (F1 tot en met F4)
**Ontwerp:** [design.md](design.md); [Schermen en huisstijl](../../../.claude/rules/ui.md); vorige stap:
[spec 41](../../features/.archive/41-verplicht-volgt-rekenkern/spec.md)

Doel: Erwin ziet in Bevestiging onder het standaardfilter "Boekjaar {jaar}" alles wat bij dat boekjaar hoort: de
stromen over het jaar en de standen op de laatste dag ervan. Vereiste kwaliteit: alleen de frontend, met velden die
de API al levert; geen nieuwe route.

## Symptoom

Spec 41 zegt dat Erwin bij ASML onder "Nodig voor fundamentele analyse" de stromen van 2025 en de balans per
31-12-2025 ziet. Bij het openen staat Toon op "Boekjaar 2025". Dan staan alleen de stromen er. De verplichte
balansposten per 31-12-2025 verschijnen pas onder "Alles". Hetzelfde geldt bij elk aandeel en in beide groepen:
onder "Aanvullende gegevens" ontbreken bij elk boekjaar de standen op het jaareinde.

## Oorzaak

`frontend/src/components/security-confirmation.tsx`, regel 389: het filter "Boekjaar {label}" neemt alleen een
regel met `period.kind === "boekjaar"` en hetzelfde label. Een stand heeft geen `period` maar een `on_date`. Een
stand op de einddatum van een boekjaar valt daardoor buiten elk boekjaarfilter. Daarnaast verbergt regel 468
(`withYear`) onder een boekjaarfilter de tekst achter het begrip; voor een stand is dat de datum.

## Gewenst gedrag

Volgens [design.md](design.md):

1. **Boekjaar met zijn balans.** Het filter "Boekjaar {label}" toont een regel als die een stroom over dat boekjaar
   is, zoals nu, of als die een stand is (`period` leeg, `on_date` gevuld) met `period_label` gelijk aan dat label.
   De API zet dat label al: bij een datum het label van de periode die daar eindigt, het boekjaar vóór het kwartaal
   (`_calendar_label` in `completeness.py`). Een stand op een andere datum, zoals een kwartaaleinde of de
   peildatum, blijft alleen zichtbaar onder "Alles" en, als die aandacht vraagt, onder "Aandacht nodig".
2. **Datum bij een stand.** Onder een boekjaarfilter staat bij een stand "op {datum}" achter het begrip, zoals onder
   "Alles"; een stroom blijft daar zonder jaar.
3. **Wat blijft.** De keuzes in Toon, de standaardkeuze (het nieuwste boekjaar), de telling in de balk, het open
   blok en de dekking op Gegevens blijven zoals ze zijn. Alleen `security-confirmation.tsx`; geen API-wijziging en
   geen migratie.
4. **Wat Erwin ziet.** Hij opent een aandeel → Bevestiging. In elke groep toont het standaardfilter "Boekjaar
   {nieuwste}" de stromen van dat jaar en de standen op de laatste dag ervan, met hun datum. Na spec 41 staat onder
   "Nodig voor fundamentele analyse" alleen het nieuwste boekjaar; oudere boekjaren met hun balans staan onder
   "Aanvullende gegevens" bij hun eigen boekjaarfilter.

## Acceptatie

- Geen nieuwe test: dit is presentatie ([testing.md](../../../.claude/rules/testing.md)).
  `sh scripts/verify-invoerbehoud.sh` slaagt.
- `sh scripts/verify-verplicht-volgt-rekenkern-live.sh --acceptatie` maakt ASML (filing 23718) en Heineken (filing
  23635) aan. Het script verandert niet. Erwin opent ASML → Bevestiging in de acceptatieomgeving, op 375 en 1280 px.
  Hij ziet:
  - zonder iets te kiezen, onder "Nodig voor fundamentele analyse" met Toon "Boekjaar 2025": de stromen van 2025,
    waaronder betaalde rente buiten CFO, en de balansposten met "op 31 dec 2025" achter het begrip;
  - onder "Aanvullende gegevens" bij "Boekjaar 2024": de stromen van 2024 en de standen met "op 31 dec 2024";
  - onder "Nodig voor fundamentele analyse" bij "Boekjaar 2024": "Geen combinaties bij dit filter.".

## Buiten deze opdracht

De dekking op Gegevens (`coverage`, alleen stromen); standen op een kwartaaleinde in een eigen filter; de API en de
indeling verplicht of aanvullend.

## Reparatie

**Oorzaak.** In `frontend/src/components/security-confirmation.tsx` nam het filter "Boekjaar {label}" alleen regels
met `period.kind === "boekjaar"`. Een stand heeft geen `period` maar `on_date`, en viel dus buiten elk boekjaarfilter.
Daarnaast zette `withYear` onder een boekjaarfilter voor elke regel de tekst achter het begrip uit, dus ook de datum
van een stand.

**Wijziging.** Alleen `security-confirmation.tsx`:

- Het boekjaarfilter toont een stroom zoals voorheen. Een stand (`period` leeg) toont het als `on_date` gevuld is en
  `period_label` gelijk is aan het gekozen label. De API zet dat label met `_calendar_label` (`completeness.py`). Op
  de einddatum van een boekjaar is dat het boekjaarlabel. Op alleen een kwartaaleinde is het `{jaar}-Q{n}`
  (`actualiteit.py`), en op een andere datum is het leeg. Zulke standen blijven dus buiten elk boekjaarfilter.
- `withYear` is nu `!shown.startsWith("jaar|") || !row.period`. Onder een boekjaarfilter staat daardoor bij een stand
  "op {datum}" (`when`, `formatDate`), en een stroom blijft zonder jaar.

Toon, de standaardkeuze, de telling, het open blok en de dekking zijn niet gewijzigd. De API is niet gewijzigd.

**Bewijs.** Er is geen nieuwe test, omdat dit presentatie is (zie Acceptatie). In de worktree heb ik tijdelijk
`node_modules` van de hoofdmap gekoppeld en daarna weer verwijderd. Met die koppeling slaagden `tsc --noEmit`
(exit 0) en `eslint src/components/security-confirmation.tsx` (exit 0). `verify-invoerbehoud.sh` heb ik niet
gedraaid; dat doen de servercontroles.
