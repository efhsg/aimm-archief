# Design opening op de peildatum

Bij een verschil wint de [spec](spec.md); [ui.md](../../../../.claude/rules/ui.md) wint voor tekst, datum en badges.
Alles hieronder komt uit het veld `opening` van de analyse (datum, soort, gevulde posten); het scherm leidt niets af.

## Analyse

- **Broncontrole** (spec 31, *Waarom en wanneer omslaan*): alleen bij een post in `opening.posten` een tweede regel
  ‘per {datum}’ (`formatDate`, 13, tekst 2) onder de postnaam. Eigen agentwaarden, schuld bij operationele leases en
  oudere runs zonder `opening` krijgen geen datum.
- **Onderbouwing → Meer gegevens → Openingswaarden**: kop ‘Opening per {datum}’; bij soort `boekjaareinde`
  ‘Opening per {datum}, laatste boekjaareinde’.

## Rapport

- Broncontrolepagina: ‘per {datum}’ in de kolom Herkomst, niet in de kolom Post (breedte 70 pt), en alleen bij posten in
  `opening.posten`.
- Een terugval staat als eerste voorbehoud op p. 5 (spec 32); er komt geen eigen element bij.
