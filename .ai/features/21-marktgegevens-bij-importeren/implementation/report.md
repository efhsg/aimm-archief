# Bouwverslag — Marktgegevens bij importeren

Deze stap verplaatst de bestaande marktzoek-, ophaal- en bewijsroute uit Eerste analyse
naar een zesde importonderdeel. De spec is ongewijzigd.

| Eis | Wijziging en bewijs |
| --- | --- |
| 1 — Marktgegevens importeren | Alleen ontbrekende begrippen volgens de bestaande Evidence-selectie op vandaag. Dezelfde unieke EODHD-notering als snapshots; geen sleutel of fundamentals vereist. `test_import_vraagt_alleen_ontbrekende_begrippen_zonder_snapshot`, `test_zonder_geldige_identifier_geen_zoekbeurt` en de PostgreSQL-keten toetsen dit. |
| 2 — Achtergrondtaak | `POST /marktimports` antwoordt 202. Migratie 0037 bewaart taak en status; een atomische upsert voorkomt een tweede actieve taak. Opstartherstel sluit oude taken af met herstartreden. De browser leest de serverstatus opnieuw na herladen, wacht op de eindstatus en telt zes onderdelen. `test_taak_dubbele_start_herstart_en_toegang` en `scripts/invoerbehoud.mjs`. |
| 3 — Alleen startsnapshot | Evidence geeft ontbrekende marktbegrippen uit de opgeslagen snapshotwaarden. Eerste analyse faalt vóór een AI-beurt met korte namen en de vervolgstap, of maakt een run op precies het startsnapshot. Geen zoekadapter meer in haar uitvoerpad. `test_eerste_analyse_leest_alleen_startsnapshot`, `test_eerste_analyse_met_ontbrekend_begrip_geen_beurt` en de PostgreSQL-keten. |
| 4 — Snapshotdetail | Een eigen blok Marktgegevens met toepassingsvaluta/onderneming, publicatiedag, percentages/verhoudingen, passage en reden; ontbrekende waarden met badge, reden en link. Geen marktwaarden in de gewone waardentabel of de herkomstlijst. De browserproef opent de passage en haar bron-URL. |
| 5 — Eerste analysekaart | Leeg met snapshotknop of instructie; bezig zonder knop, met laadregels en tijdstip; mislukt met reden en bij ontbrekende marktgegevens de primaire link naar Bedrijfsdata. De browserproef leest deze toestanden. |
| 6 — Ketenproef | De stappentabel koppelt 21 aan `marktaanvulling`. De proef importeert eerst marktwaarden, maakt expliciet een snapshot op vandaag en start daarop Eerste analyse. Alle vijf bronbewijzen, publicatiedagen en 0,258 blijven getoetst. Een basis wordt alleen hergebruikt met een vastgelegde bruikbare slotkoers van vandaag; anders koude opbouw. |

## Bestanden

- Application: `marktgegevens.py`, nieuwe taakcontracten en PostgreSQL-adapter; bedrading in
  `bootstrap.py`, `use_cases.py`, `http.py`; Eerste analyse zonder zoekpad.
- Evidence: publieke lezing van ontbrekende snapshotbegrippen. Bij meer passages met hetzelfde
  brongetal krijgt de opgegeven broncontext voorrang. De bestaande bewijscontrole en
  weigeringen blijven gelijk; het bestaande beta-fixture toetst de juiste sectorrij.
- Database: migratie `0037_marktimports.py`, nagelezen: taak per aandeel, statusconstraint,
  cascade bij dossierverwijdering en alleen SELECT/INSERT/UPDATE voor de applicatierol.
- Frontend: Bedrijfsdata, snapshotdetail, Eerste analysekaart, gedeelde API-client en
  via `scripts/api-types.sh` gegenereerde OpenAPI-typen.
- Proeven: marktgegevens- en Eerste analyse-tests, browserketen en live ketenproef.

## Uitvoering

- Eenheidstests: 37 geslaagd, `artifacts/markt-unit.log`.
- Typecontrole backend: geslaagd, `artifacts/markt-mypy.log`.
- Frontendtypecontrole: geslaagd, `artifacts/markt-types.log`.
- PostgreSQL- en browserproef: worden na de lokale vastlegging afgerond; definitieve
  resultaten volgen in dit verslag.

De opgegeven `project/aimm_development_standards.md` bestaat niet. De actuele regels uit
`CLAUDE.md`, `.claude/rules/`, projectconfiguratie en architectuur zijn gevolgd.
De volledige laag 1 en integratiesuite blijven bij de server zoals de bouwopdracht voorschrijft.
De live proef met echte leveranciers is hier niet uitgevoerd.
