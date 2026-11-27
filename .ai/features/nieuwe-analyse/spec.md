# Nieuwe analyse en rapport vanuit Analyse

**Doel** — Erwin maakt in Analyse voor elk aandeel een snapshotvariant met bestaande aannames, ziet direct de uitkomst
en downloadt de PDF zonder CLI of agent.
**Vereiste kwaliteit** — Hergebruik de variantroute van `analyse_run` en [R2](../.archive/r2-rapport/spec.md).
**Ontwerp** — [design.md](design.md).

## Resultaat

1. **Nieuwe analyse.** POST volgens het [schrijfcontract van Beslissen](../.archive/19-beslissen/spec.md#resultaat).
   ‘Aannames van’ kiest de ouder. Ouder van een ander aandeel dan in de URL geeft 404 zonder opslag.
   - **Snapshots.** Paneel en POST eisen een slotkoers met herleidbaar notering-ID (Evidence) van het aandeel in
     de URL (Securities). `GET …/snapshots` blijft gelijk.
   - **Invoer.** Verwijs P0 en `opening.aandelen` naar het gekozen snapshot. Los bestaande verwijzingen opnieuw op
     voor dezelfde datum of periode. Motiveer snapshotwijzigingen met `Nieuwe analyse op snapshot <peildatum>`.
     Reken met de huidige versie. Vul weggelaten normen aan uit het actuele beslisprofiel en behoud overige aannames.
     Herhaalde POST met gelijke opgeloste invoer en rekenversie geeft dezelfde run-ID.
   - **Beurswaarde.** Gebruik f × P0 × openingsaandelen. Kies macht van tien f zodat dit bij de ouder binnen
     [A.13](../../../project/aimm_mvp.md#a13-op-te-slaan-uitvoer-en-aansluitcontroles) aansluit op `uitkeringen.beurswaarde`.
     Vereis positief bedrag met bron, op handelsdatum en in valuta van ouder-P0. Bewaar het variantbedrag met beide
     herkomsten, handelsdatum en valuta van nieuwe P0. Zonder bruikbare grondslag of passende f geldt ‘niet van toepassing’ met oorzaak.
   - **Weigering.** Weiger zonder opslag met begrip en reden bij ongeldige verwijzing, ontbrekende of niet-positieve P0
     of aandelenstand, aandelenstand buiten factor 2 van de ouder of een slotkoers die niet aantoonbaar in diens
     rekenvaluta luidt. Behoud de variantcontroles.
2. **Rapport.** Zonder advies of onderbouwing bij het nieuwste advies volgt de PDF de modelzone (M) met
   ‘advies volgens modelzone, geen aanbeveling’ en `[ontbreekt: …]` bij ontbrekende oordelen. Bij terugval zonder
   zonelabel staat ‘geen advies’ met opgeslagen status en reden.
3. **Analyse.** Het scherm rekent niets zelf.
   - **Nieuwe analyse** is primair bij een toegelaten snapshot dat later is vastgelegd dan dat van de nieuwste analyse
     of bij een gekozen run onder v5. Anders is **Rapport maken** primair. Die knop verschijnt vanaf v5.
   - Snapshotmelding en paneeluitleg volgen de invoer in 1. Open de variant met aanmaakstatus. Weigering verschijnt
     in het paneel bij de opengebleven analyse.
   - Na geslaagde opslag geldt de eis voor de ouderkeuze in het opnieuw geopende paneel zodra de analyselijst
     succesvol is herlezen. De eisen voor de primaire knop en snapshotmelding gelden na opslag zodra de snapshotlijst
     succesvol is herlezen. Het gedrag van deze onderdelen bij HTTP 503 op de bijbehorende herlezing is vervolgwerk.
   - Kerncijfers, ‘Beslissend’ en prijsladder volgen de run. Uitkeringsrendement volgt [R1-herstel](../.archive/r1-herstel/spec.md#resultaat).
     Toon ‘niet in deze versie’ alleen bij ontbrekende maat.
   - Toon alleen de aanbeveling van de gekozen analyse. Formulier, geschiedenis en koppelingen volgen Beslissen.

## Meetbare acceptatie

- Live-script na ‘Leverancierstoegang sluiten en Evidence tellen’. POST een v5-variant van een ouder onder v5 op een
  later snapshot met gewijzigde koers en aandelenstand. Toets volgens 1 tegen proefinvoer. Vergelijk opgeslagen ouder- en
  snapshot-ID, herkomst en wijzigingsreden van P0 en openingsaandelen en beurswaardemetadata exact. Vergelijk P0,
  openingsaandelen en beurswaarde op proefschaal binnen A.13. Toets behouden handmatige waarde, opnieuw opgeloste
  verwijzing met andere waarde of bron, gelijke run-ID bij herhaling, nul verschillen bij `herhaal` en PDF-download
  via HTTP. Meld de run-URL.
- API-integratieproef. Toets 401/403/415 volgens [Beslissen](../.archive/19-beslissen/spec.md#meetbare-acceptatie) en
  404 bij geldige ouder en snapshot van een ander aandeel. Toets weigering volgens 1 bij koers van een ander effect
  binnen dezelfde onderneming, onherleidbare notering, stuks tegen miljoenen, afwijkende of onbewezen valuta bij
  hetzelfde aandeel. Runaantal blijft gelijk bij weigering. Precies factor 2 slaagt. Toets opgeslagen status en reden
  zonder passende f, actuele profielnorm en bron bij weggelaten norm met afwijkende oudernorm, en `GET …/snapshots`
  tegen de bestaande proeflijst.
- R2-PDF-proef toetst 2 bij ontbrekend advies, nieuwste zonder onderbouwing naast ouder onderbouwd advies en zone
  zonder label. Behoud ONVOLDOENDE BASIS (O) in R2. Hergebruik R2-controles op rijbehoud en nul webrequests bij POST
  en PDF-terugval. Vergelijk via het analysedetail per actie vóór en na exact de inhoud en koppelingen van een
  bestaande aanbeveling en gekoppelde beslissing.
- `sh scripts/check.sh` slaagt.

## Beoordeelbare acceptatie

Volg ‘Breedte en bediening’ in de [UI-regels](../../../.claude/rules/ui.md). Kies bij de voorbereide ouder **Snapshot**
en **Aannames van**. Na **Analyse maken** opent de variant met modelzone en aanmaakstatus. Toets de primaire knop zonder
later toegelaten snapshot, geen analyse, lege en gefilterde snapshotkeuze, weigering, nabije, gelijke en ontbrekende
laddergrenzen, v4-rendement, v5-status met reden, advieshistorie en besliskoppeling. Vergelijk kerncijfers en ‘Beslissend’
met de run op weergaveprecisie.

## Beschermde invarianten

Behoud rekenkern, rekenregels, rekenversie, bestaande runs, aanbevelingen, beslissingen en CLI-gedrag (`aimm analyse`).
Geen webrequest in de nieuwe route of het rapportpad.

## Acceptatietest eigenaar

`sh scripts/verify-ahold-keten-live.sh --acceptatie` bereidt de variant voor. Erwin opent haar, ziet de modelzone,
kiest **Rapport maken** en ziet statusregel en PDF.

## Buiten deze opdracht

Eerste analyse opstellen, aannames bewerken, aanbevelen vanuit de nieuwe actie, openingsaandelen omrekenen en
EV-verwijzingen doorschuiven naar een nieuw boekjaar.
