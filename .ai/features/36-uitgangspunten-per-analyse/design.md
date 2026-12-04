# Design uitgangspunten per analyse

Bij een verschil wint de [spec](spec.md); [ui.md](../../../.claude/rules/ui.md) wint voor tokens, componenten en
tekst. Het scherm rekent niets uit: het toont waarden uit de API naast de invoer van Erwin. Canvas: pagina
*Uitgangspunten* ([ontwerp](https://claude.ai/artifact/VQJfFrg4cDuzpXMxhG7AUj#page-uitgang)).

## Eerste analyse opstellen

- In de kaart *Nog geen analyse*, boven de knop: **Horizon** als keuzelijst *1 jaar · 2 jaar · 3 jaar · 5 jaar
  (standaard)*, met ‘De termijn waarover de agent rendement en risico beoordeelt; standaard 5 jaar.’
- Alleen bij 1 of 2 jaar één regel eronder: ‘Bij {n} jaar hangt de uitkomst vooral af van de verkoopwaarde, dus van
  herwaardering en timing.’
- Eén regel in tekst 2: ‘Je persoonlijke normen gelden zoals ingesteld: koopnorm q … · houdgrens … · verliesbudget …
  · concentratiegrens …’, met een link naar *Beheer → Persoonlijke normen*.

## Nieuwe analyse

Het bestaande paneel; volgorde van boven naar onder:

1. **Snapshot** en **Aannames van**, naast elkaar (zoals nu).
2. **Schaal** ‘Verwacht rendement nr. {n} tegen je normen’: één balk van 0% tot ten minste 1,5 × de hoogste waarde,
   in drie zones *VERKOPEN · HOUDEN · KOPEN* van laag naar hoog rendement, begrensd door de houdgrens en de koopnorm
   uit de velden. Merkteken met de exacte waarde voor het verwachte rendement van de ouder; gestippelde streep voor
   de koopnorm van de ouder als die verschilt. Zones verschillen in lichtheid en dragen hun naam; geen zone wordt als
   uitkomst gemarkeerd. Erboven rechts in tekst 2: koopgrens (`formatAmount` met de valuta uit de API, nooit een
   vast €), positielimiet en modelzone van de ouder. Wijkt de rekenvaluta af van de noteringsvaluta, dan staat in
   de kop ‘in {rekenvaluta}’, zodat duidelijk is dat valutarisico er niet in zit. Toegankelijke naam met alle
   waarden. Bij een ongeldige norm volgt de schaal de laatste geldige waarden.
3. Op desktop twee kolommen, op 375 px onder elkaar:
   - **Scenariokansen**: tabel *Scenario · Agent nr. {n} · Nieuw*, vaste volgorde positief, basis, tegenvaller,
     negatief; eronder ‘Samen {som}%; 3/10/4/3 wordt omgerekend.’
   - **Persoonlijke normen**: tabel *Norm · Nr. {n} · Nieuw* met de termen uit Beheer; onder Koopnorm q ‘nominaal,
     vóór belasting en kosten’, met ‘, in {rekenvaluta}’ als die afwijkt van de noteringsvaluta.
   Velden zijn voorgevuld met de waarden van de ouder; een afwijkend veld krijgt ‘gewijzigd’ als gewone tekst.
   Percentages accepteren een komma (`inputmode="decimal"`).
4. **Waarom deze variant?**: één tekstveld, verplicht zodra iets gewijzigd is; ‘Staat bij de analyse, zoals de
   redenen van de agent.’
5. Uitleg in tekst 2: ‘Zelfde scenario’s als nr. {n}, zonder agent; klaar in seconden, daarna oud naast nieuw.
   Nr. {n} blijft staan.’ Dan **Analyse maken** (primair) en **Annuleren**.

## Fouten

- Houdgrens boven de koopnorm: direct onder het veld ‘De houdgrens mag niet boven de koopnorm van {q} liggen.’
  (`role="alert"`, veld `aria-invalid`); **Analyse maken** staat uit tot de fout weg is.
- Gewijzigd zonder reden: dezelfde vorm bij het redenveld.
- De uitkomst van **Analyse maken** is één `StatusLine` met tijdstip; een weigering van de API staat als `alert` in
  het paneel.
