# Triage en herstel — ESEF leidend

**Datum:** 11 november 2026.
**Review:** [review_1](../../../../artifacts/spec-review/esef-leidend/review_1/reviews.md),
strategisch feature architect; oordeel niet bouwgereed, zonder letterlijk PASS/FAIL.
**Gereviewde spec:** SHA-256 `c94c2ebddedadf77a636f15d64e9d5f989b0b16be32dd954209b173a3687c654`.
**Context:** `main`, HEAD `c7f434154c2b18420d5419dbd60559e3c770151d`; de spec was ongevolgd.
De hash is vóór de triage volledig gecontroleerd en gelijk aan de gereviewde versie.
De werkboom bevatte al andere Markdown-wijzigingen en verplaatsingen; die vallen buiten dit herstel.

## Classificatie vóór herstel

**Punten:** 14 | **Afgewezen:** 0 | **Geldig:** 14 (hoog 1, middel 6, laag 7).
**Status bij start:** HERSTEL VÓÓR BOUW. Alle punten betreffen documentatie; moeite S per punt.
Het onderstaande register is vóór wijziging van de productdocumenten opgesteld.

| ID | Ernst | Toets en bewijs | Herstel |
|---|---|---|---|
| F-01 | Hoog | MVP §3 vraagt expliciete selectie; canonical-validatie §4 besluit 9 noemt ieder verschil een conflict. De sessie heeft ESEF-voorrang en documentconflicten al besloten. | Leg die bestaande besluiten nu vast in MVP, besluiten 8/9 en notitie. De toekomstige bouwer wijzigt deze productkeuze niet. |
| F-02 | Middel | `evidence/api.py`, `_chosen`, weigert kiezen bij `bevestigd`. De spec laat gelijke documentonderbouwing bij een falende ESEF-controle open. | Documentonderbouwing maakt de betreffende waarde automatisch bruikbaar; de mislukte broncontrole blijft zichtbaar. Toets bij AC5. |
| F-03 | Middel | `Evidence.reports` levert ook vergelijkende cijfers uit verschillende geselecteerde filings; `completeness._conflict_reason` kent herpresentaties. De spec heeft alleen een regel per filing. | Eén falende controle in de relevante selectie blokkeert de automatische combinatie; toets met twee filings bij AC5. |
| F-04 | Middel | ESEF-adapter bewaart controlefeiten; normalisatie werpt `InvalidDeliveryError`. De spec vermengt opgeslagen controle-invoer met importfalen. | Controleer tijdens lokale afleiding. Parse-/precisiefouten zijn begrensde controle-uitkomsten; wijzig importgedrag niet. |
| F-05 | Middel | Canonical-validatie §5 schrijft synthetische fixtures voor. AC1/AC2 gebruiken echte bedragen. | Gebruik synthetische bedragen in AC1/AC2; echte bronbedragen blijven alleen bij de live-acceptatie. |
| F-06 | Middel | De toekomstige bouwer krijgt nu opdracht een andere open spec te wijzigen. Dossier-snapshot verwacht onder meer een keuze die overbodig wordt. | Werk die spec nu als auteur bij; leg ESEF vóór dossier-snapshot vast in de todo. Geef de bouwer geen opdracht andere acceptatie te herschrijven. |
| F-07 | Middel | De aanname over handwerk heeft geen telling of referentie. De historische notitie is geen actuele dekkingstest. | Voeg status- en bruikbaarheidstellingen op dezelfde lokale dataset toe. Label de oude regel als herleid; voer geen oude code uit. Kalender blijft een apart voorstel, zonder nieuwe bouwopdracht. |
| F-08 | Laag | `SnapshotOrigin` kent alleen `bevestigd` en `keuze`; de spec schrijft wisselende herkomst voor bij automatisch ESEF. | Gebruik consequent de bestaande code `bevestigd` voor automatische opname; bronsoort ESEF en bronregelversie maken de toegepaste regel expliciet. |
| F-09 | Laag | `snapshot_observations`/`_unconfirmed` maken een gekozen ESEF-waarde zonder document nu ongeldig. | Een bestaande ESEF-keuze telt in nieuwe snapshots onder dezelfde controles als een nieuwe ESEF-keuze; behoud ID, reden en waarde. |
| F-10 | Laag | De spec herhaalt doelen, bronregels, acceptatie-uitleg en opleveringen. | Schrap herhaling en zet de opleveringen bij Resultaat. Behoud de vereiste PRD- en loopkoppen; de exacte voorgestelde samenvoeging past niet bij beide validatiecontracten. |
| F-11 | Laag | De tekst definieert ongeldige precisie niet; de grens met 41,5 kan de bedoelde toets verbergen. | Gebruik uitsluitend gehele grenswaarden met expliciete precisie per feit in AC4. |
| F-12 | Laag | De eigenaartest noemt uitkomsten maar geen vaste bewijsregels. | Leg letterlijke logregels vast voor automatische opname, conflict, correctie, herstel en ongewijzigde historie. |
| F-13 | Laag | De weigering bij `leidend` staat alleen bij Resultaat. | Voeg CLI-weigering, HTTP 422 en nul nieuwe keuzerijen toe aan AC8. |
| F-14 | Laag | `postgres._snapshot_value_from` weigert onbekende herkomst met `ValueError`; `release.sh --revert` kan die oude lezer terugzetten. | Introduceer geen nieuwe opgeslagen herkomstcode. Leg een regressiecriterium vast voor lezen met de decoder van vóór de wijziging. Geen risicoacceptatie nodig. |

## Autorisatie en afbakening

De eigenaar koos in deze sessie ESEF-voorrang, gerichte blokkades, documentconflicten en een beperkte spec.
F-01 en F-06 maken die richting consistent vóór implementatie. F-14 krijgt een technische oplossing
binnen die richting. Geen nieuw productbesluit of extra bouwfase is nodig.
Dit is triage van een specificatie, geen codetriage op een deliverybranch. De codecyclus
met branchcommit en `/finalize-changes` start hier niet; alleen Markdown wordt aangepast.

## Herstelvolgorde

1. MVP, besluiten en notitie op de eerder gekozen richting aansluiten.
2. Bronregel, foutgrenzen, snapshotcompatibiliteit en acceptatie in de spec herstellen.
3. Dossier-snapshot en de todo op dezelfde volgorde en verwachtingen aansluiten.
4. Herstel-diff, verwijzingen en specstructuur controleren; geen applicatietests uitvoeren.

## Uitkomst en bewijs

Alle 14 punten zijn in de documentatie verwerkt. De spec telt nu 274 regels en 10
acceptatiecriteria, tegenover 310 regels en 9 criteria bij de review. F-10 is door schrappen
van herhaling en verplaatsen van opleveringen opgelost; de verplichte koppen blijven behouden.

- **F-01:** MVP 1.21, besluiten 8/9 en de notitie leggen de eerder gekozen richting vast.
- **F-02/F-03/F-04:** AC3/AC5 beschrijven documentonderbouwing, meerdere filings en lokale controlefouten.
- **F-05/F-11/F-13:** AC1/AC2 zijn synthetisch, AC4 heeft gehele grenswaarden en AC8 toetst de keuzeweigering.
- **F-06:** dossier-snapshot is nu door de auteur aangepast; de todo zet ESEF leidend ervoor.
- **F-07:** AC10 meet dezelfde dataset vóór/na, met de oude bronregel expliciet als herleid.
  De historische 18 combinaties blijven een referentie; de proef mag actuele aantallen niet verzinnen.
- **F-08/F-09/F-14:** één bestaande opslagcode voor automatische opname, expliciete regel voor oude
  ESEF-keuzes en een criterium voor lezen met de oude decoder. Geen nieuwe opgeslagen enumwaarden.
- **F-12:** de eigenaartest heeft letterlijke logregels na inhoudelijke asserties.

**Documentcontrole:** `validate-spec` op `.ai/features/.archive/esef-leidend/spec.md` gaf exit 0,
zonder bevindingen. De validator waarschuwt dat `.ai/config/prd-linter.yaml` ontbreekt;
projectspecifieke verbodspatronen zijn niet gecontroleerd. Zie
[validatorlog](../../../../artifacts/spec-review/esef-leidend/triage/validate-spec.log).
De lokale documentcontrole gaf exit 0: 7 documenten, 160 lokale verwijzingen en de vijf
verplichte loopkoppen in beide specs, zonder bevindingen. Zie
[documentcontrole](../../../../artifacts/spec-review/esef-leidend/triage/document-check.log).
`git diff --check` voor de gewijzigde gevolgde documenten gaf exit 0; zie het
[log](../../../../artifacts/spec-review/esef-leidend/triage/diff-check.log).

**Zelfcontrole:** bronregel, documentcorrectie, twee filings, parsefout, intrekking en
oude snapshotlezer doorgelopen op de tekst; verwijzingen en afhankelijkheden samen gelezen.
Twee verduidelijkingen tijdens herstel: documentonderbouwing geeft geen vrijgave aan toekomstige
automatische extractie zonder ESEF; de oude lezer krijgt geen nieuwe opgeslagen enumwaarden.
Applicatiecode, tests en live-proef zijn niet uitgevoerd of gewijzigd.

**Startvoorwaarde:** de gewijzigde documenten zijn nog niet gecommit of gepusht. De lus
moet de bijgewerkte eigenaarregels op de gecommitte `main` kunnen lezen vóór zij start.
Dit is documentherstel, geen claim dat ESEF leidend al gebouwd of geaccepteerd is.
