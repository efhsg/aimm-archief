# Verplichte gegevens volgens de rekenmethode, en aanvullen wat ontbreekt

**Doel:** de catalogus noemt alleen gegevens verplicht die de rekenmethode gebruikt; alle andere
zijn facultatief. Wat dan verplicht is en ontbreekt, wordt aangevuld, zodat een Ahold-snapshot
`volledig` kan worden.
**Vereiste kwaliteit:** begrip, periode en herkomst exact. Elke aangevulde waarde komt uit een
bron die haar publiceert; ontbreekt die, dan blijft de waarde ontbrekend met reden.
**Aanleiding:** een alleen-lezen proef op `aimm-dev` (19 november 2026, `26ee2b3`, catalogusversie
12) gaf V 244 van 270, V\* 2 van 70 en O 99 van 160. De indeling V/V\*/O stamt uit de
[canonical-validatie §2](../../../../project/aimm_canonical_validatie.md#2-minimale-ahold-gegevenslijst)
en vraagt meer dan de rekenmethode gebruikt: de jaarbrug, liquiditeit en waarde in
[MVP bijlage A](../../../../project/aimm_mvp.md#a4-jaarlijkse-winst--kas--schuld--en-aandelenbrug)
rekenen per boekjaar, met de balans en de koers op de peildatum.
**Sluit:** geen acceptatie-ID; voorwaarde voor "Ahold tot een snapshot". `volledig` betekent dat de
V-gegevens er zijn, geen oordeel over afhankelijke toetsen zoals liquiditeit. Opdracht 5 bevestigt
de indeling later tegen de geharmoniseerde methode.
**Status:** opgesteld op 19 november 2026; indeling op 19 november door Erwin goedgekeurd.
**Cyclus:** [lus van PromptManager](../../../../.claude/rules/workflow.md#lus-van-promptmanager).

## Resultaat

**1. Indeling** in `catalog.py`, `CATALOG_VERSION` + 1. Alleen V en O; V\* vervalt, met de regels
die alleen voor V\* gelden (`blocked_calculation` en de aandachtsreden "blokkeert een berekening").
Een begrip krijgt een verplichting per periode: V voor de perioden in de tabel, O voor zijn overige
perioden. `catalog.py` is de enige eigenaar van de indeling; canonical-validatie §2 verwijst ernaar
in plaats van zelf V of O te noemen.

| Begrip | V | O |
|---|---|---|
| `netto_omzet`, `brutomarge`, `bedrijfsresultaat_ifrs`, `underlying_bedrijfsresultaat`, `afschrijvingen_amortisatie`, `aandelengebaseerde_beloning`, `rentelasten_totaal`, `rentebaten`, `resultaat_voor_belasting`, `belastinglast`, `nettowinst_gewone_aandeelhouders`, `operationele_kasstroom`, `capex_totaal`, `leasebetalingen`, `mutatie_werkkapitaal`, `betaald_dividend`, `inkoop_eigen_aandelen` | 5 boekjaren | kwartalen, met ongewijzigde jaarsom en conflictregels |
| `gewogen_gemiddeld_aantal_aandelen`, `gewogen_gemiddeld_aantal_aandelen_verwaterd` | 5 boekjaren | — |
| `liquide_middelen`, `bruto_schuld_zonder_leases`, `leaseverplichtingen`, `voorraden`, `handelsvorderingen`, `schulden_aan_leveranciers` | 5 jaareinden (rente- en werkkapitaalankers) | — |
| `minderheidsbelangen`, `pensioenverplichtingen` | laatste jaareinde | eerdere jaareinden |
| `slotkoers` | peildatum | reeks van 5 jaar |
| `aandelen_uitstaand` | peildatum | jaareinden |

- Alle andere begrippen zijn O, met hun huidige perioden.
- Uit de catalogus gaan `identiteit`, `leverancierscode`, `rapportagevaluta_standaard` en
  `boekjaarkalender`: AIMM dwingt ze al af (geen dossier zonder effect, geen waarde zonder
  kalenderperiode, valuta bij elke waarde). Ook `capex_onderhoud_groei` gaat eruit: de splitsing
  is een aanname van de analist (bijlage A.5), geen waarneming. Op `aimm-dev` bestaan voor dit
  laatste begrip geen waarnemingen, keuzes of snapshots (gecontroleerd op 19 november).

**2. Aanvullen uit gegevens die AIMM al heeft.** Een nieuw snapshot geeft de controle deze
waarnemingen, van de EODHD-notering van het effect; een bestaande waarneming of keuze gaat voor.

| Begrip | Bron |
|---|---|
| `slotkoers` | Opgeslagen EODHD-koers: de laatste slotkoers op of ten hoogste 7 dagen vóór de peildatum |
| `aandelen_uitstaand` | Opgeslagen EODHD-kwartaalstand: de laatste op of ten hoogste 120 dagen vóór de peildatum |

Het snapshot bewaart de kwartaaldatum die EODHD bij de stand noemt; de grens van 120 dagen
telt vanaf die datum. Een notering in een andere valuta dan EUR valt buiten deze spec.
Ontbreekt het gegeven of is het te oud, dan blijft de combinatie ontbrekend met een reden
die de stap noemt (bijvoorbeeld "importeer koersen").

**3. `underlying_bedrijfsresultaat` 2021** komt uit het Q4 2021-bericht via de bestaande
documentroute; daarvoor is geen code nodig.

**4. Bevestiging in twee groepen.** Elke rij van de bevestiging (HTTP en scherm) zegt of haar
combinatie een V-eis is. Het scherm toont twee tabellen onder elkaar, elk met de bestaande
kolommen en het bestaande filter Toon:

- **Nodig voor fundamentele analyse**: combinaties die een V-eis zijn, zoals netto-omzet
  boekjaar 2025;
- **Aanvullende gegevens**: alle andere, ook netto-omzet 2025-Q1.

De telregel noemt beide groepen apart: "Nodig: x van y tellen · Aanvullend: x van y tellen". Zij telt
de bedragen en aantallen in Bevestiging; slotkoers en aandelen op de peildatum staan daar niet,
hun dekking toont het snapshot.

## Meetbare acceptatie

1. Catalogusversie 13 heeft geen V\*; V en O per periode zijn die van de tabel; de vijf
   geschrapte begrippen bestaan niet meer.
2. Slotkoersen t/m 2026-11-17 geven bij peildatum 2026-11-19 een bruikbare `slotkoers` met datum
   2026-11-17; bij peildatum 2026-11-25 blijft hij ontbrekend.
3. Een kwartaalstand van 2026-09-30 geeft bij peildatum 2026-11-19 bruikbare
   `aandelen_uitstaand`; een stand van 121 dagen oud niet.
4. De bevestiging van Ahold zet netto-omzet boekjaar 2025 bij Nodig en netto-omzet 2025-Q1 en
   leaseaflossingen 2025 bij Aanvullend; `capex_onderhoud_groei` staat er niet meer.
5. Live bij Ahold, vanaf een lege stack: import van EODHD en ESEF, boekjaarkalender 2020–2025 en
   de Q4-berichten 2021–2025 toegevoegd en gelezen. Een snapshot op de laatste handelsdag van de
   koersimport heeft uitkomst `volledig`, met `underlying_bedrijfsresultaat` 2021 3.331 mln EUR.
   De aandelenstand op einde 2025 en op de peildatum komt uit de opgeslagen EODHD-levering,
   met de kwartaaldatum die EODHD noemt.

## Beoordeelbare acceptatie

- Op 375 en 1280 px, licht en donker, ziet Erwin in Bevestiging eerst wat nodig is en daaronder
  de aanvullende gegevens ([ui.md](../../../../.claude/rules/ui.md)).

## Beschermde invarianten

- Een snapshot verandert nooit; bestaande snapshots houden hun catalogusversie en uitkomst.
- Geen snapshot- of leespad doet een webrequest.
- Toegang en afwijzingen van de bestaande routes blijven gelijk.

## Acceptatietest eigenaar

1. De agent draait een live-proef op de branchcode zoals in Meetbare acceptatie 5, met
   `EODHD_API_KEY` en `CLAUDE_CODE_OAUTH_TOKEN` uit de `.env` van de worktree. Verwacht: exit 0
   en uitkomst `volledig`; het verslag noemt per V-begrip de bron.
