# Nieuwe analyse en rapport vanuit Analyse

**Doel** — Uitkomst eerst. Erwin maakt per aandeel een snapshotvariant met bestaande aannames en downloadt het rapport, zonder CLI of agent.
**Vereiste kwaliteit** — Hergebruik de variantroute van `analyse_run` en het [R2-rapport](../.archive/r2-rapport/spec.md).
**Ontwerp** — [UI-regels](../../../.claude/rules/ui.md) en [artboards](design.md).

## Resultaat

1. **Nieuwe analyse.** POST maakt een variant van een ouderrun.
   - **Toegang.** Schrijfcontract en effect-/oudercontrole volgen [Beslissen](../.archive/19-beslissen/spec.md#resultaat).
   - **Snapshots.** Evidence levert het ID van de slotkoersnotering. Application beperkt paneel en POST via het
     Securities-contract tot snapshots waarvan die notering bij het effect hoort.
     [GET …/snapshots](../.archive/f2-9-dossier-snapshot/spec.md#resultaat) blijft de gedeelde ondernemingslijst.
   - **Invoer.** Verwijs P0 en `opening.aandelen` naar het doelsnapshot. Behoud overige aannames, verwijzingsdatums en
     -perioden. Motiveer gewijzigde snapshotinvoer met `Nieuwe analyse op snapshot <peildatum>`.
   - **Weigering.** Weiger zonder opslag, met begrip en specifieke reden, bij:
     ongeldige verwijzingen (zoals EV-posten buiten het laatste afgesloten boekjaar); ontbrekende of niet-positieve P0
     of openingsaandelen; doelaandelen buiten factor 2 van de ouderrun (schaalreden; precies factor 2 is toegestaan);
     een vastgelegde valuta van P0 die afwijkt van de vastgelegde valuta van de overgenomen financiële invoer.
   - **Beurswaarde.** Voor `uitkeringen.beurswaarde` is f de unieke macht van tien waarvoor f × P0 × openingsaandelen
     van de ouderrun aansluit op de ouderbeurswaarde, in dezelfde eenheid en valuta, binnen
     [A.13](../../../project/aimm_mvp.md#a13-op-te-slaan-uitvoer-en-aansluitcontroles). Bewaar f × P0 ×
     openingsaandelen van het doelsnapshot, met beide bronnen en de P0-handelsdatum. Zonder zo'n f of zonder
     vergelijkbare positieve ouderbeurswaarde blijft de beurswaarde onbeschikbaar, met schaalreden bij getroffen rendementen.
   - **Versie en identiteit.** Gebruik de huidige rekenversie, met het actuele beslisprofiel voor weggelaten normen.
     Sta v4 → v5 toe op hetzelfde snapshot met ongewijzigde invoer en normen. Gelijke ouder, snapshot, effectieve invoer
     en versies geven dezelfde run-ID.
2. **Rapport.** Zonder aanbeveling of onderbouwing bij de nieuwste geeft de PDF ‘advies volgens modelzone, geen
   aanbeveling’, zoneadvies (M) en `[ontbreekt: …]` bij ontbrekende oordelen. Bij terugval zonder zonelabel geeft ze
   ‘geen advies’ met opgeslagen status en reden. Volg verder R2.
3. **Analyse.** Rapport vanaf v5. Open de variant met statusregel. Toon bij weigering de reden in de gekozen analyse.
   Toon koersdatum en ‘Slotkoers’ of ‘Handmatige koers’.
   Toon bij uitkeringsrendement in v4 bruto, vanaf v5 netto en onder v4 ‘niet in deze versie’. ‘Beslissend’ volgt de runprojectie,
   met opgeslagen status bij onbruikbare omslag en een aparte melding bij bruikbare omslag zonder passende historie.
   Klap de [variantvergelijking](../.archive/18-analysescherm/spec.md#resultaat) in. Gelijke bruikbare laddergrenzen geven één grens en twee zones.
   Advies en koppelingen volgen Beslissen, terugval volgt Resultaat 2.

## Meetbare acceptatie

- `sh scripts/verify-ahold-keten-live.sh --acceptatie` maakt na ‘Leverancierstoegang sluiten en Evidence tellen’ via de API
  een v5-variant uit een oudere run op een later snapshot met gewijzigde koers, aandelenstand en geërfde norm, zonder
  leverancier of Claude. Toets ouder, aannames, redenen en herkomst exact volgens Resultaat 1. Toets beurswaarde en
  netto-inkooprendement aan voorbereide bronbedragen binnen A.13. Verwacht `herhaal` zonder verschillen, dezelfde run-ID
  bij herinzending met gelijk profiel en modelzonetekst in de PDF. Meld de variant-URL.
- API-integratieproef volgens Resultaat 1. V4 → v5 slaagt via POST. `aimm analyse variant` weigert dezelfde invoer
  zonder opslag. Toets invoerweigeringen, waaronder USD-koers met EUR-kasstromen, oplosbare EV-verwijzing
  naar vorig boekjaar en volledige tegenover miljoenen aandelen. GET toont het wegens koersherkomst geweigerde snapshot.
  Toets 401, 403, 415 en 404 (ouder onder ander effect) volgens Beslissen, zonder opslag. Verwacht opslag bij verdubbelde
  openingsaandelen en f ≠ 1. Toets beurswaarde en netto-inkooprendement aan voorbereide bronbedragen binnen A.13.
  Bewaak daarbij nul webpogingen (R2-netwerkblokkade) en lees ouderrun, aanbeveling en gekoppelde beslissing identiek terug.
  Verwacht bij onbruikbare ouderbeurswaarde of meerdere passende factoren telkens opslag met onbeschikbare beurswaarde,
  schaalreden bij getroffen rendementen en bruikbaar dividendrendement.
- R2-PDF-proef. Vervang de 409-verwachtingen zonder aanbeveling of zonder nieuwste onderbouwing (weggelaten of leeg,
  na een onderbouwde) door Resultaat 2. Toets `[ontbreekt: …]` op alle R2-vindplaatsen van de vier oordelen, afwezigheid
  van ouder advies en terugval zonder zonelabel. Behoud overige R2-controles.
- `sh scripts/check.sh` slaagt.

## Beoordeelbare acceptatie

Toets Resultaat 3 en het [schermgedrag](design.md) op 375 en 1280 px, licht en donker. Gebruik een dossier met een later
vastgelegd toegelaten snapshot, een leeg dossier, een lege snapshotlijst door koersherkomst, handmatige P0, v3/v4/v5,
geslaagde en geweigerde inzending, beide rapportmeldingen en advieskoppeling op de ouder. Wijs één variantwijziging aan
met bron, reden en effect. Vergelijk ‘Beslissend’ op schermprecisie met de runprojectie bij passende of ontbrekende historie
en bij onbruikbare omslag. Vergelijk de ladder op 375 px met opgeslagen prijzen bij nabije waarden en ontbrekende of gelijke grenzen.

## Beschermde invarianten

- Rekenkern, rekenregels, rekenversie en opgeslagen runs, aanbevelingen en beslissingen veranderen niet.
- Geen webrequest in de nieuwe route of het rapportpad.
- De CLI `aimm analyse` werkt zoals nu.

## Acceptatietest eigenaar

`sh scripts/verify-ahold-keten-live.sh --acceptatie` bereidt de variant voor. Erwin opent de variant, ziet de modelzone
en kiest **Rapport maken** in de kop. Hij ziet de status en PDF-download.

## Buiten deze opdracht

Eerste analyse opstellen, aannames bewerken en aanbevelen vanuit de nieuwe actie. Open punten zijn advies uit andere
analyses, automatisch doorschuiven van EV-verwijzingen naar een nieuw boekjaar en omrekening van openingsaandelen.
