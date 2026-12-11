# AIMM — Na de MVP

**Datum:** 22 november 2026

Op 22 november 2026 besloot Erwin het MVP in te korten tot de centrale vraag voor één aandeel
([voorstel en besluiten](evaluaties/mvp-versnellen.md)). Dit document parkeert de geschrapte
functionaliteit met haar oorspronkelijke eisen, zodat niets verloren gaat. Het is geen
werklijst: een onderdeel komt pas terug als de [todo](aimm_todo.md) het oppakt, bij zijn
trigger. Pak het dan op als eigen spec en toets de eisen hieronder opnieuw tegen de code van
dat moment.

## Overzicht

| Onderdeel | Was | Trigger |
|---|---|---|
| Efficiënte actualisatie en import | fase 4, opdracht 10–12 | een tweede aandeel of een herhaald tekort aan invoer |
| Micron en SEC-XBRL | opdracht 13, F6.4 | bereikt op 7 december 2026: AIMM richt zich op Europese en Amerikaanse aandelen; naar de [todo](aimm_todo_archief.md#europese-en-amerikaanse-aandelen-besluit-7-december) |
| AI-dialogen in de app | fase 5, opdracht 14–17, MVP-criterium 14 | de analyse in Claude Code schiet tekort |
| Forecastevaluatie | F6.3, MVP-criterium 10 | de eerste herbeoordeling na nieuwe cijfers |
| Rapport, export en dashboard | MVP §2, F6.1 deels, criterium 11 deels | Erwin wil een analyse delen |
| Analyseprofielen | MVP-criterium 13 | een tweede bedrijfstype |
| Opschonen | fase 3, vóór opdracht 9 | concrete hinder bij een nieuwe route of module |
| Menselijke beoordeling van F3.1 | opdracht 8 | Erwin vindt een beoordelaar |

## Functies uit MVP §2

| Functie | Oorspronkelijk MVP-resultaat |
|---|---|
| Verwachting toetsen | Een forecast vergelijken met een later gerapporteerde uitkomst en de betekenis vastleggen |
| Rapport delen | Leesbaar rapport met de bestaande grafieken en PDF-vorm van `$aandeel`; reproduceerbare invoer en uitvoer exporteren |
| Chatten over een dossier | Blijvende dialoog via Codex CLI en Claude Code met abonnementen: vervolgvragen, modeltegenvragen, geselecteerde bron-/analyserevisies, gestreamde antwoorden en herleesbare historie; native sessiehervatting via kleine adapters |

## Oplevercriteria uit MVP §8

10. **Evaluatie:** minimaal één eerdere forecast kan aan nieuwe resultaten worden getoetst. Koerswinst is niet automatisch bewijs van een juiste these; een tijdelijke koersdaling bewijst geen slechte instap.
13. **Analyseprofielen:** alle vier profielen en minimaal één combinatie zijn met praktijkdossiers of kleine fictieve gevallen doorlopen. Profielkeuze, versie, motivatie, ontbrekende gegevens en controle-uitkomsten zijn herleidbaar. Alleen een profiellabel veranderen wijzigt bij gelijke financiële invoer geen rekenuitkomst; gewijzigde aannames worden expliciet vastgelegd. De persoonlijke rendementseis en rapportindeling blijven consistent.
14. **Chat:** de CLI-adapters met abonnementslogin, duurzame runs, contextverwijzingen en getypeerde tools voldoen aan de acceptatie in het [chatontwerp](aimm_chat_architecture.md). Een dialoog met modeltegenvraag, gekoppeld gebruikersantwoord en inhoudelijk vervolg werkt met de relevante eerdere context en blijft hervatbaar na herladen of herstart. Browserreconnect veroorzaakt geen nieuwe modelaanroep; het afronden van een run sluit het gesprek niet.

Uit criterium 2: het oorspronkelijke AI-antwoord kan worden teruggelezen. Uit criterium 11:
grafieken en export gebruiken dezelfde run en definities. Uit criterium 12: retries en
onderbroken jobs veroorzaken geen dubbele vastlegging.

## Fase 4 uit het plan van aanpak

### Fase 4 — Efficiënte actualisatie en uitbreiding

**Doel:** dossiers gecontroleerd actualiseren zonder eerdere bron- of analyseversies te verliezen.

**Scope:** de bestaande EODHD-import uitbreiden met benodigde datasets en efficiënte
herhaalbare actualisatie. Voeg de PostgreSQL-worker toe bij de eerste werkelijke
achtergrondtaak, voor zover nog niet aanwezig. Begin met door de gebruiker gestarte actualisatie; planningen alleen bij een concrete behoefte.
Maak geen algemeen ETL-platform of meerdere leveranciersadapters vooraf.

| ID | Verificatie | Verwachte uitkomst |
|---|---|---|
| F4.1 | Normaliseer een vaste leveranciersfixture met bekende perioden, eenheden en valuta | Gegevens vullen het contract uit fase 3 correct; bron en beschikbaarheidsmoment zijn vastgelegd |
| F4.2 | Importeer dezelfde levering tweemaal en daarna een gewijzigde levering | Geen dubbele feiten bij herhaling; nieuwe revisie bij wijziging; bestaande analyses behouden hun oorspronkelijke bronversie |
| F4.3 | Onderbreek een import en simuleer een leverancierfout of limiet | Geen half-gepubliceerde dataset; zichtbare taakstatus; herstel veroorzaakt geen dubbele vastlegging |
| F4.4 | Actualiseer een beperkte echte dataset en analyseer daarna met geblokkeerde leverancierstoegang | Gerichte actualisatie slaagt; geselecteerde waarden sluiten aan op de bewaarde bronrespons; analyse gebruikt uitsluitend de opgeslagen revisie |
| F4.5 | Herhaal een laadopdracht binnen de ingestelde actualiteitsregel; forceer daarna actualisatie en lever een correctie van een oudere periode aan | Herhaling doet nul onnodige requests; expliciete refresh doet alleen de benodigde requests; correctie wordt een nieuwe revisie en wijzigt geen historische analyse |
| F4.6 | Actualiseer een bron waarvoor een handmatige correctie is geselecteerd en lever afwijkende nieuwe leveranciersdata aan | Correctie en oude bron blijven bestaan; conflict is zichtbaar; een andere selectie vraagt een nieuw snapshot en wijzigt geen eerdere analyse |

**Bewijs:** vaste fixtures voor normale controles, import-/jobreferenties en één
gerichte live controle. Voeg requesttellingen en gekozen actualiteitsregels toe.
Geen account of toegang betekent dat F4.4 niet geverifieerd
is; fixtures alleen bewijzen geen werkende externe koppeling. Geheimen blijven buiten logs.

## Fase 5 uit het plan van aanpak

### Fase 5 — AI-dialogen en headless opdrachten

**Doel:** met het dossier analyseren en doorvragen via CLI-abonnementen, met blijvende sessies.

**Scope:** eerst de CLI-proef, daarna de minimale uitvoering uit het chatontwerp.
Codex komt eerst; Claude volgt als afzonderlijk controleerbare stap binnen deze fase.
Chat en headless opdrachten gebruiken dezelfde interne AIMM-uitvoering en bestaande
lees-/rekentools. Voeg passagegebonden brongebruik en expliciet kwalitatief onderzoek
toe volgens het MVP en chatontwerp. Gericht webonderzoek alleen bij aantoonbare
CLI-ondersteuning; aangeleverde bronnen blijven de basisroute. Geen directe model-API,
automatisch providerwisselen, crawler of eigen agentframework.

| ID | Verificatie | Verwachte uitkomst |
|---|---|---|
| F5.1 | Voer de CLI-proef uit vóór de volledige integratie, per aangesloten provider | Abonnementslogin, twee beurten, hervatting na containervervanging, annulering en beperkte rechten zijn aangetoond |
| F5.2 | Voer een dialoog met tegenvraag en vervolgantwoord; herlaad de browser en hervat | Sessiebinding en relevante context blijven correct; reconnect veroorzaakt geen extra modelaanroep of dubbele antwoorddelen |
| F5.3 | Laat chat en een headless opdracht dezelfde dossier-/rekentool gebruiken | Beide volgen hetzelfde uitvoeringscontract; toolresultaat verwijst naar de juiste lokale bron/run en veroorzaakt nul leveranciersrequests; headless maakt geen kunstmatig gesprek |
| F5.4 | Controleer dubbele starts, workeruitval, annulering, ontbrekende sessie en login-/quotumfouten | De bedoelde statussen uit het chatontwerp; geen dubbele effecten of API-fallback; een oude worker kan niet alsnog publiceren |
| F5.5 | Voer de overige chatacceptatie uit; neem de sessieopslag op in de back-up en herstel een back-up | Beide providers voldoen aan hun contract; gesprekken en benodigde sessies blijven na herstel hervatbaar; AIMM heeft geen PromptManager-toegang nodig |
| F5.6 | Beantwoord een vraag uit een geselecteerde PDF-passage en aangeleverde tekst; controleer ook een foutieve bronreferentie en een kwalitatieve conclusie met relevant tegenbewijs volgens kennisborging | Onderbouwing komt overeen met de passage; citaat opent de juiste revisie/pagina; onbekende verwijzing wordt niet als geverifieerd getoond; feiten, aannames, gevolgtrekkingen en onzekerheden zijn onderscheiden en relevant tegenbewijs is verwerkt |
| F5.7 | Onderzoek een recente ontwikkeling via geselecteerde bronnen; controleer de CLI-capaciteit en voer gericht webonderzoek uit als die ondersteund is | Gebruikte passages, herkomst en tijden zijn lokaal vastgelegd; bij webondersteuning bewijst een echte beperkte run dit; anders is de actie niet beschikbaar en slaagt de aangeleverde-bronnenroute zonder claim van live onderzoek |

**Bewijs:** echte beperkte abonnementsruns voor de providerintegratie en een testprovider
voor deterministische fout-/herstelcontroles. Leg geredigeerde sessie-/runreferenties,
CLI-versies, events en toolresultaten vast. Voor F5.6 wordt ook de inhoudelijke relatie tussen claim en passage beoordeeld;
alleen een geldige bron-ID volstaat niet. Bij F5.7 is een gecontroleerde ontbrekende
CLI-capaciteit met werkende bronaanlevering een geldige beperkte uitvoering; een
niet-onderzochte capaciteit blijft niet geverifieerd. Een werkende Codex-stap mag als deelresultaat
worden opgeleverd; fase 5 is pas geheel gereed als ook de afgesproken Claude-stap is geverifieerd.

## Uit fase 6 van het plan van aanpak

| ID | Verificatie | Verwachte uitkomst |
|---|---|---|
| F6.1 | Wijzig een scenario en vergelijk dashboard, detailweergave en export | Alle tonen dezelfde run en definities; alleen de bedoelde invoer verandert; oorspronkelijke analyses blijven behouden |
| F6.3 | Koppel een eerdere forecast aan een latere waarneming uit een vaste testset; leg een onderbouwde verklaring of onbekende oorzaak vast volgens kennisborging | Afwijking wordt correct getoond; aannames, bronproblemen, methodebeperkingen en rekenfouten worden waar onderbouwbaar onderscheiden; geen actuele kennis wordt als oorspronkelijke aanname opgeslagen |

F6.1 blijft in het MVP voor het analysescherm; dashboard en export staan hier. F6.4 gebruikt
in het MVP Ahold en fictieve gevallen; Micron volgt met opdracht 13.

## Opdrachten uit de todo

- [ ] **10. Import aanvullen voor fase 3** — sluit F4.1, F4.2, F4.4 en F4.5. Bestaande EODHD-import uitbreiden voor de databehoeften uit fase 3. F2.6 bevat al actualiteitsregels, expliciete force-refresh en hergebruik van identieke leveringen; zie het [verslag](aimm_implementation_report_phase2.md#f26-eodhd-import-en-lokaal-leespad-claude-3-november-2026). Aanvullende financiële datasets en de volledige F4-acceptatie blijven open. Fixturecontroles en een beperkte echte leveranciersimport uitvoeren.
  - [ ] **Ahold-broninvoer** — onderdeel van opdracht 10, uit het [verslag van opdracht 8](../.ai/features/.archive/08-ahold-keten/implementation/report.md#brongegevens-voor-opdracht-10). Leg de opening op de peildatum systematisch aan
    via LTM-omzet en de brug van kwartaalultimo naar peildatum voor kas, schuld,
    werkkapitaal en aandelen. Leg per boekjaar ook de verwaterde underlying WPA, de
    aandelenbasis, kortlopende beleggingen en minderheidsbelangen vast. Splits leasehoofdsom, leaserente, leasevervanging en
    gebruiksrechtafschrijvingen. Verbind onderhouds- en groeicapex, cash-equivalente SBC,
    margedrivers, financieringsverval en een liquiditeitsbuffer met hun bronnen. Bewaar
    de gedateerde marktinputs en een indexpad op dezelfde kasstroombasis.
- [ ] **11. Worker en onderbroken import** — sluit F4.3. PostgreSQL-worker toevoegen bij de eerste taak die duurzame achtergrondverwerking nodig heeft; herhaling en onderbreking controleren. Tekstextractie gebruikt nu `BackgroundTasks` in het API-proces; na procesuitval kan `bezig` blijven staan en is handmatig herstarten nodig. Zie [extractieverslag](../.ai/features/.archive/f2-8-tekstextractie/implementation/report.md#open-punten).
- [ ] **12. Conflict met een gekozen correctie en afsluiting fase 4** — sluit F4.6. Hergebruik, requesttellingen, leverancierscorrecties en behoud van historische snapshots controleren; ook conflicten met geselecteerde handmatige correcties toetsen. Daarna één doorloop met een oordeel per criterium.
- [ ] **13. SEC-XBRL voor Micron**. Nodig voor F6.4. SEC-XBRL als tweede implementatie van de [rapportagebron](../.ai/features/.archive/esef-import/spec.md) bouwen bij de start van het Micron-dossier, volgens [besluit 9](aimm_canonical_validatie.md#4-voorgestelde-eigen-getypeerde-structuur): de XBRL-gegevens van de SEC (`companyfacts` per CIK) als primaire bron voor jaar- én kwartaalcijfers van een Amerikaans effect. Contract, opslag, koppeling, bevestiging en het identiteitsscherm bestaan dan al; nieuw zijn de adapter (CIK zoeken via de SEC, User-Agent met contactgegevens), een US GAAP-tabel per begrip en de afleiding van losse kwartalen uit cumulatieve perioden. Andere landen (VK, Japan, overig) pas bij een concreet aandeel. Zonder ESEF levert EODHD intussen de boekjaren en de rekenvaluta volgens [Boekjaren en verslagperioden](aimm_canonical_validatie.md#boekjaren-en-verslagperioden) en het [valutabesluit](aimm_canonical_validatie.md#besluit-valuta-erwin-4-december-2026). Ontbrekende cijfers kunnen uit het jaarverslag of als analistinvoer worden aangevuld via Bevestiging.

- [ ] **14. CLI-proef met Codex** — sluit F5.1 voor Codex. Eerst de [CLI-proef](aimm_chat_architecture.md#cli-proef-vóór-de-volledige-ai-integratie) uitvoeren.
- [ ] **15. Codex: chat en headless** — sluit F5.2–F5.4. Codex aansluiten volgens de [minimale eerste uitvoering](aimm_chat_architecture.md#minimale-eerste-uitvoering). Dialogen en headless opdrachten op dezelfde interne AIMM-uitvoering aansluiten. Streaming, annulering, toolrechten en fout-/herstelgedrag controleren volgens het chatontwerp.
- [ ] **16. Passage als bron en kwalitatief onderzoek** — sluit F5.6 en F5.7. Passagegebonden brongebruik en inhoudelijk juiste verwijzingen naar PDF-pagina's of tekstpassages verifiëren. Kwalitatieve conclusies toetsen op onderscheid tussen feiten, aannames en gevolgtrekkingen, onzekerheden en relevant tegenbewijs volgens kennisborging. Kwalitatief onderzoek met geselecteerde bronnen realiseren; CLI-ondersteuning voor gericht webonderzoek aantonen vóór aanbieden, anders de aangeleverde-bronnenroute gebruiken.
- [ ] **17. Claude, sessies en afsluiting fase 5** — sluit F5.1 voor Claude en F5.5. Claude aansluiten en diens abonnementslogin en sessiehervatting afzonderlijk bewijzen. Persistente CLI-opslag verifiëren; CLI-sessies vallen buiten de [back-up](aimm_techstack.md#back-up--vastgesteld). Daarna één doorloop F5.1–F5.7 met een oordeel per criterium.
- [ ] **Opschonen** — buiten de nummering, na opdracht 8 en vóór de afsluiting van fase 3 (evaluatie voorstel 6 en 7). Op 21 november verschoven van vóór opdracht 6 (besluit Erwin): opdracht 6–8 voegen geen HTTP-routes toe en raken `http.py` niet; `evidence/api.py` krijgt alleen in opdracht 8 één publieke leesfunctie voor koersen uit een levering (besluit Erwin, 22 november); uiterlijk vóór opdracht 18. Eén exception handler voor `SecurityNotFoundError` (CQ-02), daarna `application/http.py` per domein splitsen met gelijke OpenAPI (CQ-01). Evidence-ronde als refactorloop: CQ-08, CQ-09, EVI-2026-02 tot en met -04, en `evidence/api.py` per deelgebied splitsen (CQ-03). Zie de [code-evaluatie](evaluaties/fase-2/code.md). De [refactorloop](../.ai/features/.archive/99-refactor-loop/spec.md) is nog een ontwerp en hangt af van PromptManager.
- [ ] **Menselijke beoordeling van methode en Ahold** — de [opdracht](opdrachten/beoordeling-methode-ahold.md) van opdracht 8; voor het MVP volstaan de LLM-beoordeling en Erwins besluiten (besluit 5 van het voorstel). F3.1 noemt die beperking.
