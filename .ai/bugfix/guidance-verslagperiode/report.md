# Verouderde guidance telt als actuele verwachting

**Status:** open
**Doel:** Een vooruitblik die door een nieuwer periodiek bericht is ingehaald, telt niet als guidance in het snapshot.
Dan ankert de analyse niet op een verouderde verwachting, en ziet Erwin in Bevestiging waarom guidance ontbreekt.
Permanent en generiek: een vaste regel in de bronregels, voor elk aandeel; niet afhankelijk van wat het model leest.
**Vereiste kwaliteit:** de [principes](../../../CLAUDE.md#principes) en [testing.md](../../../.claude/rules/testing.md);
de bestaande koppeling van document aan verslagperiode (`document_periods`) en de regel ‘het document met de laatste
verslagperiode telt’ uit [documentketen 4a](../../features/.archive/documentketen-4a-tekstbegrippen/spec.md) hergebruiken.
**Vastgelegd:** 11 december 2026, uit de proef van run 460.

## Symptoom

ASML, snapshot `263e57ab` (proef run 460): `guidance` citeert het jaarverslag 2025, ‘Looking to 2026, we expect
full-year revenue between €34 billion and €39 billion.’ Het dossier bevat ook het Q3-2026-bericht (EX-99.3), zonder
vooruitblik. De actuele verwachting is € 43–45 mrd. Het snapshot telt de verouderde vooruitblik toch als ‘leidend’, en
de aannamebeurt kan de groei daarop ankeren: lager dan de werkelijke verwachting.

## Oorzaak

De regel ‘het document met de laatste verslagperiode telt’ kiest alleen tussen documenten mét een guidance-citaat. Een
nieuwer periodiek bericht zonder vooruitblik laat het oudere citaat staan.

## Gewenst gedrag

1. Een guidance-citaat telt niet als het dossier een periodiek bericht (jaarverslag, halfjaar- of kwartaalbericht) met
   een latere verslagperiode bevat. Het snapshot zegt dan ‘ontbreekt’ met de reden, bijvoorbeeld ‘laatste vooruitblik
   uit verslagperiode 2025-12-31; nieuwer bericht 2026-09-30 zonder vooruitblik’.
2. Kapitaalbeleid en hoofdrisico’s houden de regel uit 4a: beleid en risico’s blijven gelden tot een nieuwer document
   ze vervangt.

## Acceptatie

`sh scripts/verify-kwartaalopening-uit-kwartaalbericht-live.sh --acceptatie`. Het log toont bij ASML guidance als
‘ontbreekt’ met de reden; kapitaalbeleid en hoofdrisico’s staan er met citaat.

- Per regel één normaal en één faalgeval: guidance uit het nieuwste periodieke bericht telt; guidance uit een ouder
  bericht naast een nieuwer bericht zonder vooruitblik telt niet.
- `sh scripts/check.sh` slaagt, net als wat `sh scripts/verify-select.sh main` noemt.

## Beschermde invarianten

- Bestaande snapshots en runs blijven gelijk; getallen veranderen niet.

## Buiten deze opdracht

Persberichten als bron van guidance (de actuele vooruitblik binnenhalen); weergave van de periode; de publicatiedatum.
