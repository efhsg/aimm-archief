# Design Beheer → Prompts

Bij een verschil wint de [spec](spec.md); [ui.md](../../../.claude/rules/ui.md) wint voor tokens, kaarten en tekst.

## Plaats

- In *Beheer* een kaart **Prompts** (h2) onder de bestaande onderdelen. De kaart is volbreed
  zoals de andere beheerkaarten en staat, zoals die, alleen na ontgrendelen in beeld.
- Kop ‘Prompts’ met ‘alleen lezen · wijzigen via een opdracht’ in tekst 2.

## Inhoud

- Per prompt een ingeklapte sectie (regel ‘Ingeklapte secties’ in ui.md): kop (h3) met de naam (*Aannamebeurt*,
  *Herstelbeurt*, *Adviesbeurt*), titelregel ‘versie {n} · {aantal} tekens’. {aantal} telt de modeltekst zonder
  metakop, zoals de spec meet, met duizendtalpunt via `formatAmount(n, 0)` (‘6.420 tekens’).
- Opengeklapt: de tekst onder de vijf koppen *Rol · Doel · Invoer · Uitvoer · Grenzen* als h4 (14 semibold, bestaande
  stijl), in een leeskolom van hooguit 800 px (de bestaande `.narrow`-breedte) binnen de kaart; geen bewerkveld, geen kopieerknop.
- Geen JSON-invoer of voorbeeldinvoer; die hoort bij *AI-beurten zichtbaar*.

## Breedte

- 375: één kolom, titelregel onder de kop.
