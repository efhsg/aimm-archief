# F2.7 — Plan

Uitwerking van [spec.md](spec.md); de spec blijft leidend.

**Stand (7 november 2026):** dit plan is uitgevoerd voor de afgebakende proef.
De implementatie staat op `main`; de aanscherping van de spec op 7 november
expliciteert het bestaande gedrag en de grenzen. De jaarverslagaansluiting en
volledige F2.7-acceptatie blijven open. Zie de
[statuscontrole](implementation/report.md#statuscontrole-7-november-2026).

## Indeling

| Bestand | Inhoud |
|---|---|
| `backend/src/aimm/evidence/contracts.py` | Publieke typen: `Concept`, `PeriodRequirement`, `ReportingPeriod`, `Observation`, `CompletenessInput`, `CombinationResult`, `ConceptSummary`, `CompletenessResult`, `IncompleteCalendarError` |
| `backend/src/aimm/evidence/catalog.py` | `CATALOG` en `CATALOG_VERSION`: één begrip per rij van canonical-validatie §2, afwijkingen met reden in de moduledocstring |
| `backend/src/aimm/evidence/completeness.py` | `expand` (stap 1) en `check_completeness` (stap 1–3); pure functies |
| `backend/tests/test_evidence_volledigheid.py` | Twee synthetische Ahold-snapshots en de onderscheidende tests |

Geen migratie, geen opslag, geen route, geen wijziging aan F2.6-code of beschermde paden.

## Keuzes

- **Periode-eis** als getallen per soort (`fiscal_years`, `quarters`, `year_ends`,
  `quarter_ends`), `reference_date` en een reeks (`series_from` of `series_years`).
  Perioden komen uit de boekjaarkalender: de laatste n afgesloten perioden met einde vóór
  de peildatum. Een te korte kalender is `IncompleteCalendarError`: zonder kalender is
  onbekend welke perioden vereist zijn, dus geen gok.
  Een omgekeerde periode, herhaald label of overlap binnen dezelfde soort afgesloten
  kalenderperioden geeft `ValueError`; dubbele invoer mag geen historie aanvullen.
- **Koppeling waarneming → combinatie**: een periode op soort en label; een afwijkend
  begin of einde (kalenderdatums zoals EODHD ze geeft) maakt de waarneming ongeldig. Een
  stand op exact de datum. Een reeks moet het vereiste bereik dekken.
  Ook een verkeerde periodesoort bij hetzelfde label is ongeldig.
- **Status per combinatie**, in deze volgorde:
  1. geen waarneming → ontbrekend;
  2. precies één gekozen, geldige en (bij E→D) bevestigde waarneming →
     beschikbaar, met die waarde;
  3. meerdere van zulke waarnemingen → conflicterend;
  4. een gekozen waarneming die ongeldig of onbevestigd is, of geen enkele geldige → ongeldig;
  5. geldige waarnemingen met verschillende waarden zonder keuze → conflicterend;
  6. anders (geldig maar niet gekozen) → ontbrekend, met reden "geen gekozen waarneming".
- **E→D**: een leveranciers- of handmatige waarde zonder `document_confirmed` telt niet als beschikbaar;
  als kandidaat in een conflict telt hij wel mee (leverancier tegenover handmatig).
- **Samenvatting**: volledig alleen als elke V-combinatie beschikbaar is; een onvolledig
  V*-begrip noemt zijn berekening in `blocked_calculations`; O alleen getoond. `obligations` vat vereist/beschikbaar samen voor V, V* en O.

## Tests

Statussen (ontbrekend, conflicterend en oplossen door kiezen, ongeldig door valuta,
eenheid en kalenderperiode), documentbevestiging bij E→D, V* tegenover O,
periodeuitvouwing met een 53-wekenjaar en acht kwartalen, determinisme zonder netwerk.
