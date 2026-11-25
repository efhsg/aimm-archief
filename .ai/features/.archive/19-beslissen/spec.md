# Opdracht 19 — Beslissen en herbeoordelen

**Doel:** Erwin leest agentadvies, bewaart zijn gemotiveerde keuze en vergelijkt herbeoordeling met ouderrun.
**Vereiste kwaliteit:** advies en beslissing blijven ook na databaseherstel apart herkenbaar,
onveranderlijk en elk gekoppeld aan één run van het effect. Koopblokkade verbiedt KOPEN-advies
([MVP A.10](../../../../project/aimm_mvp.md#a10-persoonlijke-koopgrens-en-beslislogica), §8.7).
**Sluit:** F6.2 en beslisherstel uit F6.5 ([plan §9](../../../../project/aimm_plan_van_aanpak.md#9-fase-6--beslissen-en-herbeoordelen)).
**Vereist:** opdracht 18 en bugfix 18a.
**Geraakt:** Equity Intelligence, Application en tabblad Analyse.

## Resultaat

1. **Aanbeveling:** `aimm aanbeveling vastleggen <run>` leest één JSON-object van stdin met `uitkomst`
   (KOPEN, HOUDEN, AFBOUWEN, VERKOPEN of ONVOLDOENDE BASIS), `these`, één tot drie `dragende_aannames`,
   `tegenbewijs` en `auteur`. Per tekst 1–2.000 tekens zonder stuurtekens. KOPEN vereist "q gehaald"
   volgens de lijstprojectie van opdracht 18. CLI-hulp noemt de regel voor ONVOLDOENDE BASIS uit MVP A.10
   en vraagt maximaal drie thesezinnen, aannames met getallen uit de run en tegenbewijs dat bestaand
   bewijs bespreekt en aangeeft wat de these ontkracht.
2. **Beslissing:** Analyse-formulier met `keuze` (KOPEN, NIET KOPEN, HOUDEN, AFBOUWEN of VERKOPEN),
   `reden` (minstens één teken buiten witruimte) en ID van het getoonde advies indien aanwezig.
   `POST /api/v1/securities/{id}/analyses/{run_id}/decisions`. KOPEN mag bij koopblokkade.
3. **Opslag:** Equity Intelligence bezit beide. `aimm_app` leest en voegt toe. Wissen vergt hele
   dossierverwijdering die Securities voor hetzelfde dossier in dezelfde transactie startte
   ([patroon](../../../../ARCHITECTURE.md#securities)). Bij overlap met vastleggen blijven runkoppelingen geldig.
4. **API en [scherm](../../../../.claude/rules/ui.md):** lijst krijgt per run alleen nieuwste uitkomst en keuze.
   Detail geeft beide geschiedenissen nieuwste eerst, met advieskoppeling per beslissing. Detailscherm toont
   Aanbeveling (alle velden uit 1) en Beslissing (keuze, reden en bij koppeling een herkenbare verwijzing naar die adviesversie).
   Toegang en foutcodes volgens opdracht 18. POST volgens
   [schrijfcontract](../../../../project/aimm_implementation_plan.md#6-single-user-toegang-fase-1b), met 422 bij ongeldige invoer.
5. **Herbeoordeling:** `aimm analyse variant` met of zonder nieuw snapshot. Advies op variant én ouder.
   Lijst en detail tonen "herbeoordeling van nr. X", vergelijking volgens opdracht 18.

## Meetbare acceptatie

1. Integratieproef: adviezen A en B verschillen in uitkomst en gekoppelde keuze. Lijst toont B's
   uitkomst en keuze, detail beide geschiedenissen nieuwste eerst. A en eerste beslissing blijven
   bytegelijk en gekoppeld. Beslissing zonder advies bewaart keuze en reden en blijft ongekoppeld
   na later advies. De agent toetst `aimm aanbeveling vastleggen --help` aan Resultaat 1.
   Exacte q-grensgevallen uit `test_analyses_per_effect`: KOPEN-advies slaagt bij "q gehaald", faalt
   (exit 1) bij "q niet gehaald" of geblokkeerde K(q). Bij blokkade wordt Erwins gemotiveerde KOPEN
   opgeslagen. Zonder toegang 401, run onder ander effect of advies van andere run 404, vierde
   dragende aanname 422 of exit 1, reden met alleen witruimte 422 zonder nieuw besluit. Geldige sessiecookie
   met verkeerde `Origin` geeft 403, met verkeerd mediatype 415, beide zonder opslag.
2. Als `aimm_app` falen directe `UPDATE`, `DELETE` en losse verwijderaanroep bij Equity Intelligence.
   Bij weigering blijven beide records staan. Dossierverwijdering wist beide en laat advies, beslissing en koppeling
   in een tweede dossier ongewijzigd. Bij één overlap met vastleggen verdwijnt het dossier geheel of blijft het na weigering intact, zonder weeskoppelingen.
3. `sh scripts/verify-backup.sh` leest beide na verwijdering en herstel identiek terug via de
   analyseroute (inhoud, ID's, koppelingen), exit 0.
4. `sh scripts/verify-ahold-keten-live.sh --keep` maakt proefruns en adviezen (exit 0). De agent opent
   op de Ahold-ouderrun het Analyse-formulier bij het eerste HOUDEN, voegt een tweede HOUDEN met andere
   these toe en bewaart NIET KOPEN uitsluitend via het open formulier. Na herladen toont het detail
   die keuze, de opgegeven reden en de koppeling aan het eerste advies. De lijst toont bij die run HOUDEN en NIET KOPEN. Teksten vermelden de proef.
5. `aimm analyse toon` blijft bytegelijk. `sh scripts/check.sh` slaagt.

## Beoordeelbare acceptatie

Erwin ziet zonder CLI advies, beslissing, hun koppeling, wijziging en effect bij herbeoordeling.

## Beschermde invarianten

Analytics, runs, rekenkern, reken- en contractversies en `toon` blijven ongewijzigd. Queries voor
de vastleggingen blijven in de adapter van Equity Intelligence. Geen pad doet een webrequest.

## Acceptatietest eigenaar

De agent draait beide verify-scripts. Erwin opent de gemelde Analyse-links.

- Ahold-ouderrun toont beide HOUDEN-adviezen volledig. NIET KOPEN staat apart met reden en verwijzing naar het eerste advies.
- Advies op Ahold-margevariant, USD-koersvariant en hun gemelde ouderruns. Varianten tonen
  "herbeoordeling van nr. 1", gewijzigde aanname met reden respectievelijk gewijzigde P0, en effect.

## Buiten deze opdracht

Aanbeveling in de browser of afgeleid uit de rekenkern, wijzigen of los verwijderen, events,
forecastevaluatie, notities als analysebron, `$aandeel`.
