# Design Beheer → Prompts

Bij een verschil wint de [spec](spec.md); [ui.md](../../../../.claude/rules/ui.md) wint voor tokens, kaarten, tekst,
toestanden en bediening.

## Plaats

- In *Beheer* een kaart **Prompts** (h2, `id="prompts"`) onder de bestaande onderdelen. De kaart is volbreed zoals de
  andere beheerkaarten en staat, zoals die, alleen na ontgrendelen in beeld.
- Kop ‘Prompts’ met ‘alleen lezen · wijzigen via een opdracht’ in tekst 2.
- Staat `#prompts` in de URL, dan scrolt de pagina na ontgrendelen naar de kaart.

## Route vanuit de analyse

- In het tabblad *Analyse*, als laatste regel onder *Meer gegevens*, één gewone tekstlink **Gebruikte prompts** naar
  `/beheer#prompts`. Geen knop, geen promptversie per run (die hoort bij *AI-beurten zichtbaar*).

## Inhoud

- Per prompt een ingeklapte sectie (ui.md ‘Ingeklapt’): kop (h3) met de naam (*Aannamebeurt*, *Herstelbeurt*,
  *Adviesbeurt*), titelregel ‘versie {n} · {aantal} tekens’. {aantal} telt de modeltekst zonder metakop, zoals de
  spec meet, met duizendtalpunt via `formatAmount(n, 0)` (‘6.420 tekens’).
- Opengeklapt: de tekst onder de vijf koppen *Rol · Doel · Invoer · Uitvoer · Grenzen* als h4 (14 semibold,
  bestaande stijl), in een leeskolom van hooguit 800 px (de bestaande `.narrow`-breedte); geen bewerkveld, geen
  kopieerknop.
- Geen JSON-invoer of voorbeeldinvoer; die hoort bij *AI-beurten zichtbaar*.

## Toestanden

- De kaart laadt zelfstandig (`Loading`, `role="status"`) en toont een fout alleen in deze kaart (`LoadError` met
  **Opnieuw proberen**), zoals `DecisionProfileCard`.

## Breedte

- 375: één kolom; de titelregel zakt onder de kop, het pijltje blijft zichtbaar en elke `<summary>` is minstens
  44 px hoog.
