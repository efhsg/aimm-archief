# Architectuurreview AIMM van bron tot rapport

15 december 2026 · Statische review van `main` op `4a4c7529`. Norm en voorrang staan in
[CLAUDE.md](../../CLAUDE.md#architectuur). De verwijzingen hieronder beschrijven de code vóór de bouw.

**Belangrijkste bevinding** — Opslaan voert werk van normalisatie uit. Bij het lezen van een
analyse en het maken van een rapport komt daar opnieuw rekenwerk bij. Alleen bestanden verplaatsen
laat die afhankelijkheden bestaan. Begin met een ruwe levering die zonder normalisatie bewaard kan
worden. Maak daarna per overgang het opgeslagen resultaat zelfstandig bruikbaar.

## Aanroepen en ingrepen

| Grens | Bewijs in de code | Kleinste ingreep |
|---|---|---|
| Halen → normaliseren | [ESEF](../../backend/src/aimm/evidence/adapters/esef.py#L132) filtert vóór opslag op gemapte begrippen en tekstblokken. De downloadhash betreft het origineel, de opgeslagen payload een selectie. Weggefilterde feiten zijn lokaal niet terug te halen. | Bewaar nieuwe leveringen vóór inhoudelijke selectie. Verplaats selectie en bijbehorende entiteitsbepaling samen. Behoud de leesbaarheid van bestaande selecties. |
| Bronverzoek in Evidence | [lookup_listing_mic](../../backend/src/aimm/evidence/api.py#L1073) doet een providerrequest. [Import, rapporten en web](../../backend/src/aimm/application/use_cases.py#L535) spreken adapters direct aan. | Eén bron-API voor EODHD, SEC, ESEF, zoekopdrachten en downloads. Ook valuta en marktgegevens volgen deze weg. Houd het lezen van al bewaarde documenten erbuiten. |
| Import → publicatie | [record_import](../../backend/src/aimm/evidence/api.py#L5327) en [record_report](../../backend/src/aimm/evidence/api.py#L5503) bewaren en starten meteen publicatie. [Runtime.normalization](../../backend/src/aimm/application/bootstrap.py#L278) geeft nog een Evidence met toegang tot ruwe data. | Splits bij de bestaande levering-ID. Bewaar de ruwe levering zelfstandig. Publiceer feiten en succesregistratie samen na verwerking. De vorige geldige versie blijft bij uitval bruikbaar. |
| Snapshot → normaliseren | [make_snapshot](../../backend/src/aimm/evidence/api.py#L3501) hernormaliseert fundamentals en ESEF. [_read](../../backend/src/aimm/evidence/api.py#L3089) bepaalt onder meer kalender, valuta en bevestiging. [Bootstrap](../../backend/src/aimm/application/bootstrap.py#L133) laat opslag terugbellen naar Securities. | Bereid de waarden per peildatum in normalisatie voor. Geef noteringen expliciet mee. Laat opslag alleen de vastgelegde selectie lezen en bevriezen. |
| Analyse → veranderlijke invoer | [Eerste analyse](../../backend/src/aimm/application/eerste_analyse.py#L465) en [advies](../../backend/src/aimm/application/aanbevelingsopdracht.py#L62) lezen [actuele passageversies](../../backend/src/aimm/evidence/api.py#L5075). [snapshot_invoer](../../backend/src/aimm/application/use_cases.py#L2326) vraagt jaarultimo’s apart op. | Leg benodigde waarden en geciteerde context vast bij het snapshot. Houd een actuele vindplaats voor navigatie apart. Hergebruik die invoer voor eerste analyse, variant en advies. |
| Lezen → berekenen | [analyse_multiples](../../backend/src/aimm/application/use_cases.py#L2557) leest snapshot en jaarultimo’s opnieuw. [analysis_read](../../backend/src/aimm/application/analysis_read.py#L436) bepaalt koopstatus. | Bereken één keer in analytics. Laat scherm en rapport dezelfde opgeslagen uitkomsten gebruiken. |
| Rapport → dossier en berekening | [_lees en _koersbereik](../../backend/src/aimm/application/rapport.py#L40) lezen onder meer actuele kalender, documenten en koersen en rekenen valuta om. [_volgprijzen](../../backend/src/aimm/application/rapport_schema.py#L423) berekent drempels. Ook `volgmoment_van` leest de kalender opnieuw. | Geef rapportage de opgeslagen uitkomst met bronverwijzingen en expliciet gekozen adviesversie. Laat alleen ordening, afronding, labels, bronnummering en weergave over. |

## Wat blijft

- [HTTP](../../backend/src/aimm/application/http.py#L2826) en [CLI](../../backend/src/aimm/application/cli.py#L936)
  starten bij één gebruikersactie eerst een eventuele import. Dat mag. Deel deze volgorde in
  application en houd het afzonderlijk opslaan zonder provider bereikbaar.
- In de onderzochte analysepaden is geen live bronverzoek aangetoond. Een gerichte
  [broncontrole](../../backend/src/aimm/application/broncontrole_opdracht.py#L92) is een eigen actie.
  Behoud gemotiveerde aannames, herstel van ongeldige agentinvoer en adviesvalidatie waar ze
  het oordeel beschermen. Een herstelpoging mag geen opgeslagen feit veranderen.
- Behoud de opslag van leveringen, feiten, snapshots, runs en aanbevelingen. Gebruik bestaande
  verwijzingen als die onveranderlijk zijn. Leg alleen ontbrekende historische gegevens extra vast.
  Bij oudere runs blijven ontbrekende historische gegevens herkenbaar.

## Bouwvolgorde

Na verwerking van de overlap met lus 559 in documentkeuze, bevestiging en Evidence, per rij één lus.
Controleer de actuele code vóór de start. De nummers zijn bestaande spec-ID's.

| Volgorde | Opdracht | Grens die daarna zelfstandig werkt |
|---|---|---|
| 1 | [08 Bronnen](../../.ai/features/.archive/08-bronnen-module/spec.md) | Ophalen en stoppen na ruwe opslag |
| 2 | [09 Normalisatie](../../.ai/features/.archive/09-normalisatie-module/spec.md) | Dezelfde levering offline verwerken, inclusief de selectie per peildatum |
| 3 | [07 Opslag](../../.ai/features/.archive/07-evidence-opslag-interfaces/spec.md) | Een snapshot vastleggen zonder normalisatie of bron |
| 4 | [10 Analyse](../../.ai/features/.archive/10-analyse-uit-evidence/spec.md) | Rekenen op een vast snapshot en de uitkomsten bewaren |
| 5 | [14 Rapport](../../.ai/features/.archive/14-application-dun/spec.md) | Presenteren zonder aanvullende gegevens of berekening |

Spec 11 vervalt. Vier facades, lege verzamelinterfaces, methodetellingen en nieuwe lintregels
lossen geen van de aangetroffen aanroepen op. Neem de noodzakelijke interfaceverkleining mee in 07.

## Vergelijking voor en na

Gebruik per lus de bestaande gerichte tests en een geïsoleerde kopie. Leg vóór de bouw de
levering-ID's, peildata, profielen, aannames en adviesversies vast. Vergelijk na de laatste lus
dezelfde dossiers met die nulmeting. De [eerdere proef](../aimm_implementation_report.md#beleggingen-en-leases-14-december-2026)
telde 17 aandelen, 16 snapshots, 15 analyses en 12 pdf’s. De 16 herberekeningen waren een aparte
reeks. Leg per reeks ook vast waar en waarom een dossier uitviel.

Vergelijk genormaliseerde waarden, ontbrekende posten, valuta, bron en periode, volledige
rekenuitvoer, kwaliteits- en prijsoordeel en zichtbare rapportinhoud. Verwacht bij dezelfde
invoer exact dezelfde financiële waarden. Houd technische ID’s, tijdstempels en pdf-metadata
buiten de inhoudsvergelijking. Verklaar verschillen per eerste afwijkende stap. Een verse
agentbeurt met nieuwe aannames is geen herhaling van dezelfde berekening.
