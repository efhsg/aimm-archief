# Guidance zonder verslagperiode kan verouderd zijn

**Status:** open
**Doel:** Het model ziet bij elk tekstbegrip uit welke verslagperiode het citaat komt, zodat het een verouderde
vooruitblik niet als actuele verwachting gebruikt. Goed genoeg: alleen de periode van het brondocument meegeven; geen
nieuwe bron, geen publicatiedatum, geen scherm.
**Vereiste kwaliteit:** de [principes](../../../CLAUDE.md#principes) en [testing.md](../../../.claude/rules/testing.md);
de bestaande koppeling van document aan periode (`document_periods`) en `SnapshotSource` hergebruiken.
**Vastgelegd:** 11 december 2026, uit de proef van run 460 (documentketen 4a).

## Symptoom

ASML, snapshot `263e57ab` (proef run 460): `guidance` citeert het jaarverslag 2025, ‘Looking to 2026, we expect
full-year revenue between €34 billion and €39 billion.’ De actuele verwachting is € 43–45 mrd (persbericht bij Q3
2026, niet in het dossier). Het Q3-bericht in het dossier (EX-99.3) heeft geen vooruitblik, dus de regel ‘laatste
verslagperiode telt’ valt terug op het jaarverslag. Het model ziet alleen het citaat en de vindplaats, niet dat het
uit februari komt, en kan de groei zo op een te lage verwachting ankeren.

## Oorzaak

De snapshotbron van een tekstbegrip draagt document en passage, maar niet de verslagperiode van dat document. De
prompt (`prompts/aanname.md:30`) noemt de begrippen als anker zonder te zeggen dat een citaat ouder kan zijn dan het
laatste kwartaal.

## Gewenst gedrag

1. De snapshotbron van een tekstbegrip draagt de einddatum van de verslagperiode van zijn document.
2. De promptzin over de tekstbegrippen zegt dat een citaat uit een periode vóór het laatste afgesloten kwartaal
   achterhaald kan zijn, en vraagt dat in de reden te noemen.

## Acceptatie

`sh scripts/verify-kwartaalopening-uit-kwartaalbericht-live.sh --acceptatie`. Het log noemt bij elk tekstbegrip van
ASML de verslagperiode van zijn bron (guidance: boekjaar 2025).

- Per regel één normaal en één faalgeval: een citaat uit een jaarverslag draagt dat boekjaareinde; een citaat uit een
  kwartaalbericht draagt dat kwartaaleinde.
- `sh scripts/check.sh` slaagt, net als wat `sh scripts/verify-select.sh main` noemt.

## Beschermde invarianten

- Bestaande snapshots en runs blijven gelijk; getallen veranderen niet.

## Buiten deze opdracht

Persberichten als bron van guidance; weergave van de periode in Bevestiging; de publicatiedatum.
