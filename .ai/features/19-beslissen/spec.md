# Opdracht 19 — Beslissen en herbeoordelen

**Doel:** Erwin ziet bij een analyse de aanbeveling van een agent, legt zijn eigen beslissing met
reden vast en vergelijkt een herbeoordeling met de run ervoor.
**Vereiste kwaliteit:** aanbeveling en beslissing zijn afzonderlijk herkenbaar, onveranderlijk,
gekoppeld aan één run van het effect, en overleven databaseherstel. Een geblokkeerde koopcase
wordt nooit KOPEN (MVP A.10, §8.7).
**Sluit:** F6.2 en het herstel van besluiten uit F6.5 ([plan §9](../../../project/aimm_plan_van_aanpak.md#9-fase-6--beslissen-en-herbeoordelen)).
**Vereist:** opdracht 18 en bugfix 18a. **Cyclus:** [PromptManager-lus](../../../.claude/rules/workflow.md#lus-van-promptmanager).
**Geraakt:** Equity Intelligence (twee tabellen, adapter), Application (CLI, HTTP,
dossierverwijdering), tabblad Analyse, `verify-backup.sh`, `verify-ahold-keten-live.sh`.
Analytics en de rekenkern niet.

## Resultaat

1. **Aanbeveling:** een agent schrijft met `aimm aanbeveling vastleggen <run>` en één JSON-object
   op stdin: `uitkomst` (KOPEN, HOUDEN, AFBOUWEN, VERKOPEN of ONVOLDOENDE BASIS), `these`, één tot
   drie `dragende_aannames`, `tegenbewijs` en `auteur`. Elke tekst is niet leeg, zonder
   stuurtekens, hooguit 2.000 tekens. KOPEN kan alleen bij "q gehaald" van die run (de bestaande
   lijstprojectie van opdracht 18). De hulptekst noemt de norm uit A.10: these in hooguit drie
   zinnen, aannames met hun getallen uit de run, tegenbewijs dat aanwezig bewijs bespreekt en
   zegt wat de these ontkracht, ONVOLDOENDE BASIS bij een beslissend informatiegat.
2. **Beslissing:** Erwin legt op het tabblad `keuze` (KOPEN, NIET KOPEN, HOUDEN, AFBOUWEN of
   VERKOPEN) en `reden` vast via `POST /api/v1/securities/{id}/analyses/{run_id}/decisions`, met
   de ID van de getoonde aanbeveling als de run er een heeft. Erwins keuze heeft geen blokkade.
3. **Opslag:** twee tabellen in `equity_intelligence`; `aimm_app` alleen `SELECT` en `INSERT`.
   De run is een uitgestelde verwijzende sleutel naar `analytics.runs`, zoals 0025 naar
   `securities.securities` verwijst; een overlappende dossierverwijdering laat zo geen wees
   achter. Dossierverwijdering wist beide met `equity_intelligence.delete_dossier`, volgens
   het patroon van `analytics.delete_dossier`.
4. **Lezen:** lijst en detail van opdracht 18 geven per run de aanbevelingen en beslissingen,
   nieuwste eerst, en per beslissing haar aanbeveling. Toegang en foutcodes als de
   analyseroutes; een aanbeveling van een andere run 404, ongeldige invoer 422.
5. **Herbeoordeling** is een variant (bestaand `aimm analyse variant`, met of zonder nieuw
   snapshot) met een eigen aanbeveling terwijl haar ouder er ook een heeft. Lijst en detail
   noemen haar "herbeoordeling van nr. X"; de vergelijking van opdracht 18 toont wat veranderde.
6. **Scherm** volgens [ui.md](../../../.claude/rules/ui.md): blokken Aanbeveling en Beslissing in
   het detail, elke beslissing met de uitkomst van haar aanbeveling, en een formulier; de lijst
   toont per run de nieuwste uitkomst en keuze.

## Meetbare acceptatie

1. Integratietest: na aanbeveling A, een beslissing op A en aanbeveling B blijven A en de
   beslissing byte-gelijk en verwijst de beslissing naar A. Faalgevallen: KOPEN bij "q niet
   gehaald" of geblokkeerde K(q) exit 1; zonder toegang 401; een run van een ander effect of een
   aanbeveling van een andere run 404; een vierde dragende aanname 422 of exit 1.
2. `UPDATE` en `DELETE` als `aimm_app` geweigerd; dossierverwijdering wist beide.
3. `sh scripts/verify-backup.sh` eindigt met exit 0 en leest na herstel aanbeveling en
   beslissing met dezelfde inhoud, ID's en koppelingen terug via de analyseroute, nadat het ze
   vóór herstel had verwijderd.
4. `sh scripts/verify-ahold-keten-live.sh --keep` eindigt met exit 0 en maakt de proefdata
   hieronder, met teksten die zeggen dat het een proef is.
5. `aimm analyse toon` blijft byte-gelijk; `sh scripts/check.sh` slaagt.

## Beoordeelbare acceptatie

Erwin ziet zonder CLI wat de agent aanbeval, wat hij zelf besloot en op welk advies, en bij een
herbeoordeling wat veranderde en met welk effect.

## Beschermde invarianten

Runs, rekenkern, reken- en contractversies en `toon` ongewijzigd. Queries op de nieuwe tabellen
alleen in de adapter van Equity Intelligence. Geen pad doet een webrequest.

## Acceptatietest eigenaar

De agent draait beide verify-scripts en meldt de links. Erwin opent tabblad Analyse:

- Ahold-ouderrun: aanbeveling HOUDEN en de afwijkende beslissing NIET KOPEN, apart, met reden.
- Ahold-margevariant en USD-koersvariant: elk "herbeoordeling van nr. 1" met eigen aanbeveling,
  de gewijzigde aanname met reden respectievelijk de gewijzigde P0, en het effect.

## Buiten deze opdracht

Aanbeveling in de browser of afgeleid uit de rekenkern, wijzigen of los verwijderen, events,
forecastevaluatie, notities als analysebron, `$aandeel`, `toon` uitbreiden.
