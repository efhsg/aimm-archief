# Trage leesrequests

**Status:** open
**Doel:** Een dossier opent vlot, ook terwijl imports lopen en bij elk aantal aandelen, omdat een leesrequest alleen
leest wat de normalisatie al opsloeg.
**Vereiste kwaliteit:** de [principes](../../../CLAUDE.md#principes): elke stap werkt op wat de vorige opsloeg. Eén
vaste regel in de structuur; geen cache, geen extra werkproces, geen nieuwe infrastructuur. Prestaties horen niet bij
de testkern ([testing.md](../../../.claude/rules/testing.md)): het bewijs is een structuurcontrole en een meting.
**Vastgelegd:** 12 december 2026, na Erwins melding "wel wat traag" op de iPad. Metingen op aimm-dev (`fc7c620c`,
7 aandelen, 55 leveringen), alleen lezend: GET-requests, het API-log (`aimm.http`) en een profiel in het API-proces.
**Besluit Erwin, 12 december 2026:** opslaan bij normaliseren, niet onthouden in het proces.

## Symptoom

| Meting via HTTP | Uitkomst |
|---|---|
| Requests van één dossier tijdens een importreeks (125 stuks, waarvan 12 imports) | per minuut gemiddeld 2,3 tot 5,5 s; traagste GET 14,1 s |
| `securities/activiteit`, `<id>/confirmation`, `<id>/documents` in rust | 1,2 tot 1,8 s, 0,5 tot 0,7 s en 0,37 s |
| Zes keer `confirmation` tegelijk, zonder import | elk 2,3 tot 2,5 s; API 107 tot 130% van één kern, database 47% |

De private ingang voegt 20 tot 40 ms toe en is niet de oorzaak. Op de laptop is het even traag.

## Oorzaak

**Leesroutes normaliseren opnieuw.** Buiten de normalisatie opent `evidence/api.py` op dertien plekken een ruwe
levering (`delivery_payload`: `:2793`, `:2810`, `:3093`, `:3155`, `:3188`, `:3202`, `:3221`, `:3243`, `:3263`,
`:3281`, `:3312`, `:3566`, `:3645`) en leidt daar bij elk request opnieuw uit af wat de route nodig heeft. Een
levering is gemiddeld 443 kB JSON; een SEC-levering 3,6 tot 4,2 MB. Het zwaarst weegt `sec_filings`
(`evidence/normalization.py:687`).

| Route (profiel in het proces) | Totaal | Database | Python | Queries | Ruwe leveringen gelezen |
|---|---|---|---|---|---|
| `securities/activiteit` (7 aandelen) | 770 ms | 218 ms | 551 ms | 294 | 22 (141 ms) |
| `<id>/confirmation` | 327 ms | 93 ms | 234 ms | 42 | 7 (74 ms) |
| `<id>/documents` | 211 ms | 76 ms | 136 ms | 44 | 3 (32 ms) |

Onder de profiler zit 1,1 van de 1,2 s van de activiteitenlijst in de keten `_markt` → `market_values` →
`_fiscal_inputs` → `_sec_values`; bij `confirmation` 0,40 van 0,64 s in `sec_filings`, twee keer per request.

**Eén proces.** Dit rekenwerk draait in één Python-proces (`docker/backend.Dockerfile:130`); gelijktijdige requests
wachten op elkaar. Dat maakt van 0,5 s per request de 6 tot 14 s tijdens een importreeks.

**Niet de database.** Die is ruim 100 MB. De waarnemingstabellen worden via hun index gelezen (5.422 rijen in 10 ms);
volledige tabelscans alleen op tabellen onder 350 rijen. Niet verklaard: via HTTP duurde een request ongeveer twee
keer zo lang als in het profiel.

## Gewenst gedrag

1. **Vaste regel.** Alleen de normalisatiestap (import en `Evidence.renormalize`) leest een ruwe levering. Wat een
   leesroute of analyse uit een levering nodig heeft, slaat de normalisatie op in tabellen van Evidence, bij de
   levering en haar normalisatieversie. Dit geldt voor elke bron en elk aandeel.
2. **De structuur dwingt de regel af.** De opslaginterface van het leespad heeft geen methode die een payload
   teruggeeft; alleen de normalisatiestap krijgt die lezer. Een nieuwe leesroute kan de regel dus niet breken.
3. **Opslaan wat gelezen wordt.** De bouwer loopt de dertien plekken na en slaat de uitkomsten op die het leespad
   gebruikt, zoals bedrijfscontext en CIK, de reden buiten modelvorm, valuta per boekjaar, kwartaalbalansdata en de
   SEC-waarden en meldingen per filing met hun datum. Geen tweede kopie van de ruwe levering in een andere vorm.
4. **Bestaande leveringen.** De normalisatieversie gaat omhoog. Opnieuw normaliseren uit de opgeslagen payload
   bestaat al (`Evidence.renormalize`, `aimm import … --opgeslagen`), maar loopt nu pas bij de volgende import. De
   release vult daarom elke bewaarde levering waaruit het leespad leest, ook die achter een ouder snapshot (`:3645`),
   vóór de nieuwe API verzoeken beantwoordt en zonder leveranciersrequest. Het releaselog noemt het aantal.
5. **Wat Erwin daarna ziet:** een dossier op de iPad opent merkbaar sneller en de panelen blijven binnenkomen terwijl
   imports lopen.

## Acceptatie

- `sh scripts/check.sh` slaagt, net als de integratietests die `sh scripts/verify-select.sh main` noemt.
- `grep -rn "delivery_payload" backend/src/aimm` vindt aanroepen alleen in de normalisatiestap en de opslagadapter.
- Onder Reparatie staat per route uit de tabel hierboven, op proefdata van de bouwer en vóór en na: aantal queries,
  aantal gelezen ruwe leveringen (na: 0) en duur, los en met zes tegelijk. De antwoorden zijn vóór en na gelijk.
- Geen live-proef: er verandert geen live-data en geen productgedrag.
- Eigenaar, proefgeval aimm-dev: Claude Code legt vóór de release de antwoorden van de drie routes vast en herhaalt
  na de release het lezende profiel. Verwacht: geen ruwe levering gelezen, antwoorden gelijk op tijdvelden en nieuwe
  imports na, en `securities/activiteit` en `confirmation` hoogstens half zo lang als in de tabel. Daarna opent Erwin
  op de iPad een dossier dat imports start; Claude Code leest het API-log over die minuten. Een GET boven 2 s is dan
  een nieuwe bevinding (rekenwerk van de import in hetzelfde proces), geen deel van deze opdracht.

## Beschermde invarianten

- Antwoorden, snapshots en berekeningen blijven gelijk: dezelfde waarden, bronvolgorde en herkomst.
- Ruwe leveringen blijven bewaard en ongewijzigd; opnieuw normaliseren zonder leveranciersrequest blijft werken.
- De API blijft één proces: opstartherstel (`application/herstel.py`) en het slot op modelbeurten
  (`application/use_cases.py:1100`) rekenen daarop.
- Geen leespad doet een webrequest. Toegang blijft gelijk.

## Buiten deze opdracht

- De vele kleine queries per aandeel in de activiteitenlijst (ongeveer 40). De bouwer meldt wat na deze reparatie
  overblijft; groeit dat hinderlijk mee met het aantal aandelen, dan is dat een nieuwe bevinding.
- Meer werkprocessen, een cache en hoe vaak de pagina herlaadt.
- De structuurspecs [07](../../features/07-evidence-opslag-interfaces/spec.md) tot en met
  [11](../../features/11-evidence-facades/spec.md): zij blijven gedragsneutraal en verplaatsen de code zoals die na
  deze reparatie staat.
- De private ingang, Tailscale en de duur van de imports zelf.
