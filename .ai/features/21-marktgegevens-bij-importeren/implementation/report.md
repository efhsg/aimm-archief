# Bouwverslag — P1-F1: marktbronnen in de ketenproef

P1-F1 is hersteld. De volledige marktketen slaagt op de laatste productcode
`d9a0be8` met exit 0 (`artifacts/verify-ahold-keten-live-20261202T042732Z.log`).
Deze stap behandelt uitsluitend P1-F1. Het aangeleverde ketenlog stopt bij
marktimport met `deels mislukt`, reden `Indexrendement: Geen waarde met bron geleverd`.
De oorspronkelijke zoekvraag levert met de echte Claude-adapter opnieuw een lege
waardenlijst op. Het diagnostische zoekspoor blijft bij algemene bronnen hangen.

## Gewijzigde eisen en bewijs

| Eis | Waarom de wijziging helpt | Uitvoeringsbewijs |
| --- | --- | --- |
| Resultaat 1 en 6: vijf bronwaarden ophalen | De zoekvraag geeft voor ontbrekende EUR-valutabegrippen het bestaande ValueTrust-bronvoorbeeld mee, met gerichte zoekvragen naar de bronzinnen voor rente, ERP en impliciet rendement. Dit staat in gedeelde zoekcontext, zodat ook een vervolgpoging zonder Indexrendement die context behoudt. Andere valuta en alleen ondernemingsbegrippen krijgen dit voorbeeld niet. | Oorspronkelijke vraag geeft geen Indexrendement (`artifacts/p1-zoekdiagnose.log`). De echte zoekbeurt met de laatste vraag levert alle vijf begrippen (`artifacts/p1-vijf-zoekproef.log`), zonder vooringevulde marktwaarden. De volledige keten op `d9a0be8` haalt ze op, bewaart de bronbewijzen en maakt snapshot en Eerste analyse op hetzelfde snapshot-ID (`artifacts/verify-ahold-keten-live-20261202T042732Z.log`). |
| Publicatiedag ≤ peildatum behouden | De bestaande ValueTrust-edities krijgen hun publicatieverwijzing en publicatiedag mee; die worden onderscheiden van de gegevenspeildatum. Voor het bestaande Damodaran-voorbeeld is de jaarlijkse updatedag met vindplaats genoemd. | De echte zoekbeurt levert voor de drie ValueTrust-waarden 6 maart 2025, voor belasting 17 december 2025 en voor bèta 9 januari 2026. De uitgevers vermelden deze datums op hun bestaande publicatiepagina's. Zie `artifacts/p1-valuetrust-publicaties.log`, `artifacts/p1-damodaran-publicatie.log` en `artifacts/p1-laatste-bronbewijzen.log`: de vijf daadwerkelijk opgeslagen waarnemingen zijn ook tegen de betreffende publicatiedagen getoetst (exit 0). |
| Resultaat 1 en 6: broncontext uit dezelfde belastingbron | De zoekbeurt moet voor de al voorgeschreven Nederlandse tabel 26 het letterlijke rijlabel `Vpb-tarief 2e schijf` en jaarkolom `2026` leveren, zonder rijtekst van een andere webpagina bij de PDF te voegen. | De vorige keten haalde vijf waarden op en maakte snapshot en analyse, maar stopte terecht omdat de belastingcontext uit een andere pagina kwam (`artifacts/p1-belastingpassage.log`, `artifacts/verify-ahold-keten-live-20261202T042007Z.log`). De laatste keten slaagt met rijlabel, kolom 2026, passage 22, tabel 26 en de schijf boven € 200.000 (`artifacts/verify-ahold-keten-live-20261202T042732Z.log`). |
| Bestaande bronroute en bewijscontrole behouden | Alleen de zoekvraag en haar context veranderen. Bij een onleesbare PDF vraagt zij gericht zoeken naar de bronzin. Documentophaling, extractie, mechanische bewijscontrole, waarnemingsopslag en de drie zoekpogingen blijven gelijk. | De 19 bestaande unitgevallen slagen, inclusief ontbrekend brongetal, onjuiste waarde, toekomstige datum en bron- en extractiefouten. De gerichte opslagketen met EUR, USD, lokale waarden en geweigerd brongetal slaagt in vijf integratiegevallen. |

Het bronvoorbeeld is dezelfde ValueTrust-studie als in
`backend/tests/fixtures/market-observations.json`; de oudere editie komt van
dezelfde uitgever. Er is geen nieuwe leverancier, bewijscontrole of opslagroute.
De publicatieverwijzingen zijn [ValueTrust nieuws](https://value-trust.com/news/)
en [Damodaran datasets](https://pages.stern.nyu.edu/adamodar/New_Home_Page/datacurrent.html).

## Bestanden

- `backend/src/aimm/application/marktgegevens.py`: zoekinstructie en uitsluitend voor de gevraagde EUR-begrippen samengesteld bronvoorbeeld.
- Dit verslag; de bestaande todo-regel verwijst al hierheen.

Spec, API-contracten, frontendtypen, ketenasserties en financiële rekenregels
zijn niet aangepast.

## Uitvoering

| Commando | Resultaat | Log |
| --- | --- | --- |
| `cd backend && uv run --locked pytest -q -m 'not integration' tests/test_marktgegevens.py` | Exit 0; 19 geslaagd op de laatste code | `artifacts/p1-unit.log` |
| `cd backend && uv run --locked ruff check src/aimm/application/marktgegevens.py` | Exit 0 | `artifacts/p1-lint.log` |
| `cd backend && uv run --locked ruff format --check src/aimm/application/marktgegevens.py` | Exit 0 | `artifacts/p1-format.log` |
| `cd backend && uv run --locked mypy src/aimm/application/marktgegevens.py` | Exit 0 | `artifacts/p1-types.log` |
| `docker compose run --build --rm test pytest -q -m integration -n 0 -p no:cacheprovider tests/test_marktgegevens_integration.py -k test_import_bewijs_snapshot_en_eerste_analyse` | Exit 0; vijf geslaagd | `artifacts/p1-keten-integratie.log` |
| Echte providerzoekbeurt met de laatste zoekvraag voor alle vijf begrippen (`artifacts/p1-vijf-zoekinvoer.json`) | Exit 0; vijf voorstellen, met bovengenoemde publicatiedagen. Deze gerichte proef doet geen opslag. | `artifacts/p1-vijf-zoekproef.log` |
| `PROMPTMANAGER_TASK_PATH=.ai/features/21-marktgegevens-bij-importeren sh scripts/verify-ahold-keten-live.sh --acceptatie` | Exit 0 op `d9a0be8`; vijf bronwaarden, bronbewijs per waarde, belastingtarief 0,258, snapshot op vandaag en Eerste analyse op datzelfde snapshot | `artifacts/verify-ahold-keten-live-20261202T042732Z.log` |
| `docker compose exec -T api python -` voor de vijf opgeslagen publicatiedagen en de belastingcontext | Exit 0; juiste publicatiedagen, belastingrij, jaarkolom en passagepositie | `artifacts/p1-laatste-bronbewijzen.log` |
| `git diff --check d0ccd0e`; spec-hashcontrole | Exit 0; geen whitespacefouten, spec-hash gelijk | `artifacts/p1-diff.log`, `artifacts/p1-spec-hash.log` |
| `sh scripts/verify-select.sh d0ccd0e` | Selectie van de gerichte wijziging: laag 1 en `tests/test_marktgegevens_integration.py` | `artifacts/p1-selectie.log` |

De eerste bronverwijzing
leverde al een geslaagde keten op (`artifacts/verify-ahold-keten-live-20261202T035842Z.log`,
exit 0), maar daarin waren gegevenspeildagen als publicatiedag gebruikt. Twee
vervolgpogingen vonden niet alle waarden (`artifacts/verify-ahold-keten-live-20261202T040433Z.log`
en `artifacts/verify-ahold-keten-live-20261202T041232Z.log`, beide exit 1).
De laatste vraag maakt de broncontext gemeenschappelijk voor de valutabegrippen
en geeft hun concrete zoekvragen mee; daarmee slaagt de losse vijfbegrippenproef.
De daaropvolgende volledige keten op `3b4f2d8` slaagde voor import, vijf opgeslagen
waarden, snapshot en Eerste analyse, maar stopte op de belastingcontext
(`artifacts/verify-ahold-keten-live-20261202T042007Z.log`, exit 1). De zoekbeurt had
een rijtekst van de Belastingdienst bij de juiste Financiën-PDF gezet. Het
letterlijke PDF-rijlabel en de jaarkolom staan nu expliciet in de zoekinstructie.
De ketenassertie en passagekeuze zijn behouden. De laatste uitvoering slaagt
met alle vijf bronbewijzen en de juiste belastingcontext; geen bekend resterend
punt voor P1-F1 na deze proef.

Een eerste scriptstart stopte terecht op ongecommitte code; een start zonder
opdrachtpad draaide de standaard ouderrun, die slaagde. De marktketen is daarna
steeds met `PROMPTMANAGER_TASK_PATH=.ai/features/21-marktgegevens-bij-importeren`
uitgevoerd. De bronversiecontrole is behouden.

Volledige laag 1 en de brede integratiesuite zijn niet uitgevoerd. De twee
SQLAlchemy-deprecatiewaarschuwingen in de gerichte integratieproef komen uit
bestaande Equity Intelligence-code. Spec-hash blijft
`3831a241390b8d938a00169b1d4a0de80f0d30529e33de6fd417369f799590f6`.
