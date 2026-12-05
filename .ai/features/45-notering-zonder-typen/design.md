# Design notering zonder typen

Bij een verschil wint de [spec](spec.md); [ui.md](../../../.claude/rules/ui.md) wint voor tokens, componenten en
tekst. Het scherm blijft `frontend/src/components/security-create.tsx`; alles wat hier niet staat, blijft zoals in
[design 42](../.archive/42-notering-kiezen/design.md).

## Stap 2 — Gegevens

- Samenvatting, regel Notering, met MIC: ‘{ticker, mono} · {beurs} ({MIC}) · {valuta} · koerseenheid {mono}’,
  ongewijzigd. Zonder MIC: ‘{ticker, mono} · {beurs} (MIC volgt bij aanmaken) · {valuta} · koerseenheid {mono}’.
- Bij een subeenheid toont de samenvatting de hoofdvaluta en koerseenheid `0.01`, bijvoorbeeld ‘SHEL · London Stock
  Exchange (XLON) · GBP · koerseenheid 0.01’.
- **Aandeel aanmaken** met een lege MIC en een EODHD-code: de bestaande statusregel ‘Aandeel opslaan…’ staat al
  tijdens de opvraag; de knop is dan uit, zoals bij opslaan.
- Mislukt de opvraag: de velden openen, het veld **Beurs (MIC)** krijgt de focus en op de plek van ‘Aanmaken
  mislukt: …’ staat in dezelfde `alert`: ‘Aanmaken mislukt: AIMM kon de beurs (MIC) niet bij de leverancier ophalen:
  {reden}. Vul de MIC in en klik opnieuw op Aandeel aanmaken.’ **Aandeel aanmaken** is daar de knop om het opnieuw te
  proberen. De andere velden houden wat AIMM invulde.
- De regel uit design 42 ‘Ontbreekt na het invullen een verplicht veld, dan geen samenvatting maar direct de velden’
  geldt niet meer voor de MIC; wel voor naam, valuta en koerseenheid.
