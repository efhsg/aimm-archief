# Design Historische multiples · rij Bij P0

Eén rij in de bestaande tabel **Historische multiples** van **Analyse**. Er komt geen nieuw scherm bij.
[ui.md](../../../../.claude/rules/ui.md) geldt voor tokens, datums en periodes.

| Element | Inhoud en bron | Opmaak |
|---|---|---|
| Rijlabel | ‘Bij P0’ | bestaand |
| K/W | de multiple; daaronder ‘{periode} · aandelen per {datum}’ uit `bij_p0.kw.periode` en `bij_p0.kw.aandelen_datum` | bestaande `small.analysis-post-date.muted`; periode via `formatMeasurementPeriod`, datum via `formatDate` |
| EV/EBITDA | idem uit `bij_p0.ev_ebitda` | idem |
| Terugval | een reden (bijvoorbeeld ‘aandelen per boekjaareinde 2025: …’) staat als gewone reden bij de maat | bestaand `Measure` |

Een run zonder `aandelen_datum` (rekenversie 17 en eerder) houdt de oude weergave: het rijlabel
‘Bij P0 · boekjaar {jaar}’, of bij TTM ‘boekjaar {jaar}’ onder de K/W en de periode onder EV/EBITDA.

Voorbeeld GOOGL: K/W ‘boekjaar 2025 · aandelen per 2 nov 2026’; EV/EBITDA ‘twaalf maanden t/m
30 sep 2026 · aandelen per 2 nov 2026’.
