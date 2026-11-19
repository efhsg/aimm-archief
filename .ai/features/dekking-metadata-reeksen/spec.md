# Ontbrekende verplichte waarden aanvullen uit opgeslagen gegevens

**Doel:** de verplichte waarden die in een Ahold-snapshot ontbreken, worden aangevuld uit
gegevens die AIMM al heeft. Niets meer.
**Vereiste kwaliteit:** elke waarde komt uit opgeslagen gegevens, hoort bij de vereiste periode of
peildatum en noemt haar herkomst. Is er geen gegeven, dan blijft de waarde ontbrekend.
**Aanleiding:** een alleen-lezen proef op `aimm-dev` (19 november 2026, `26ee2b3`) gaf V 244 van
270. Van de 26 ontbrekende V-combinaties komen er 25 van acht begrippen die nooit een waarneming
krijgen, hoewel de gegevens in de database staan. De 26e, `underlying_bedrijfsresultaat` 2021,
vult Erwin aan door het Q4 2021-bericht aan het dossier toe te voegen.
**Sluit:** geen acceptatie-ID; voorwaarde voor "Ahold tot een snapshot".
**Status:** opgesteld op 19 november 2026, op 19 november ingekort op verzoek van Erwin.
**Cyclus:** [lus van PromptManager](../../../.claude/rules/workflow.md#lus-van-promptmanager).

## Resultaat

Een nieuw snapshot geeft de volledigheidscontrole deze waarnemingen. Catalogus en controleregels
blijven gelijk. Een bestaande waarneming of keuze gaat voor.

| Begrip | Waarde | Gegeven |
|---|---|---|
| `identiteit` | Naam, ISIN, beurs, ticker en noteringsvaluta, op de peildatum | Securities, via de use-case |
| `leverancierscode` | De geldige EODHD-identifier (`AD.AS`), op de peildatum | Securities, via de use-case |
| `boekjaarkalender` | Aantal weken per vastgelegd boekjaar en kwartaal | Boekjaarkalender |
| `rapportagevaluta_standaard` | Valuta van de ESEF-omzet van het boekjaar, en "IFRS" | ESEF-waarnemingen |
| `slotkoers` | De reeks over 5 jaar en de slotkoers op de peildatum | Koersen (EODHD `eod`) |
| `dividend_per_aandeel` | De reeks vanaf 2016 | Dividenden (EODHD `div`) |
| `splitsingen_kapitaalhandelingen` | De reeks vanaf 2014 | Splitsingen (EODHD `splits`) |
| `aandelen_uitstaand` | De stand op de peildatum | EODHD-kwartaalstand (`fundamentals`) |

- Een reeks dekt het bereik dat bij haar import is opgevraagd; een reeks zonder gebeurtenissen
  is geldig.
- Op de peildatum telt de laatste slotkoers van ten hoogste 7 dagen eerder, en de laatste
  kwartaalstand van ten hoogste 120 dagen eerder. Het snapshot bewaart de werkelijke datum.

## Meetbare acceptatie

1. Boekjaar 2024-01-01 t/m 2024-12-29 geeft `boekjaarkalender` 52; een kwartaal van 98 dagen 14.
2. Slotkoersen t/m 2026-11-17 geven bij peildatum 2026-11-19 een bruikbare `slotkoers`; bij
   peildatum 2026-11-25 blijft hij ontbrekend.
3. Een dividendimport vanaf 2016-01-01 met het eerste dividend op 2016-04-21 geeft een bruikbare
   reeks; een splitsingenimport zonder gebeurtenissen na 2014 ook.
4. Een kwartaalstand van 2026-09-30 geeft bij peildatum 2026-11-19 bruikbare
   `aandelen_uitstaand`; een stand van 121 dagen oud niet.
5. Live bij Ahold: in het snapshot van `verify-f2.9-live.sh` zijn de acht begrippen `beschikbaar`
   voor alle combinaties die de vastgelegde kalender kent.

## Beoordeelbare acceptatie

- Geen.

## Beschermde invarianten

- Een snapshot verandert nooit.
- Geen snapshot- of leespad doet een webrequest.
- Evidence leest geen tabellen van Securities.

## Acceptatietest eigenaar

1. De agent draait `DOCKER_HOST=unix:///run/pma-docker/docker.sock sh scripts/verify-f2.9-live.sh`
   op de branchcode, met `EODHD_API_KEY` uit de `.env` van de worktree; het script importeert
   daarvoor ook koersen, dividenden en splitsingen van `AD.AS`. Verwacht: exit 0 en Meetbare
   acceptatie 5.
