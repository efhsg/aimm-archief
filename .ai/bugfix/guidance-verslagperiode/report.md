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

## Reparatie

**Oorzaak.** `confirm` (`evidence/completeness.py`) groepeert de citaten van een tekstbegrip op
de peildatum en `_text_confirmation` laat het citaat met de laatste verslagperiode tellen. Het
kende alleen documenten mét citaat. Een nieuwer jaarverslag of kwartaalbericht zonder
vooruitblik bleef dus onzichtbaar. In de proef van run 460 had het Q3-bericht van ASML ook
geen waarnemingen en geen zoekrun (cijferrun `gereed 0 0`). Zijn verslagperiode staat alleen
als datum in zijn tekst.

**Wijziging.**
- `Evidence._report_end` (`evidence/api.py`) neemt het einde van de laatste verslagperiode,
  uiterlijk op de peildatum, van elk actief jaarverslag of kwartaalbericht van een effect met
  guidance. Het hergebruikt `_report_period`: zoekruns (`document_periods`), waarnemingen op
  het document en anders de data in de tekst. Die tekst wordt alleen in dat laatste geval
  gelezen (`pages` is nu een callable). `_reading_calendar` deelt de kalender met de
  cijferrun: boekjaren plus kwartalen tot de dag.
- `confirm` krijgt die datum als `report_end`. `_outdated_guidance` blokkeert de
  guidance-bevestiging als haar laatste citaat van vóór die datum is. De reden luidt
  ‘laatste vooruitblik uit verslagperiode 2025-12-31; nieuwer bericht 2026-09-30 zonder
  vooruitblik’. De citaten blijven zichtbaar in Bevestiging, met die reden als blokkade.
  Kapitaalbeleid en hoofdrisico’s houden de regel uit 4a.
- `snapshot_rulings` maakt van een geblokkeerd tekstbegrip ‘ontbrekend’ met die reden, in
  plaats van ‘ongeldig’. Opgeslagen snapshots en getallen veranderen niet.
- `verify-kwartaalopening-uit-kwartaalbericht-live.sh` logt `GUIDANCE <status> <reden>` uit
  het snapshot. Het verwacht guidance als ontbrekend met de reden, en kapitaalbeleid en
  hoofdrisico’s met citaat.

**Bewijs.** Faalgeval:
`test_guidance_uit_een_ouder_bericht_naast_een_nieuwer_bericht_zonder_vooruitblik_telt_niet`
(`backend/tests/test_tekstbegrippen.py`). Een jaarverslag 2025 heeft guidance, en een
kwartaalbericht tot 30 september 2026 heeft geen citaat en geen cijfers. Dan ontbreekt guidance
in het snapshot met de reden, en tellen kapitaalbeleid en hoofdrisico’s. Zonder de blokkade
faalt de test, want guidance staat dan in het snapshot. Normaal geval: de bestaande
`test_cijferrun_leest_tekstbegrippen_en_het_snapshot_neemt_het_nieuwste_document`, waarin
guidance uit het nieuwste kwartaalbericht telt. Beide tests slagen (`docker compose run …
pytest -m integration tests/test_tekstbegrippen.py`: 2 passed). Ruff, mypy, lint-imports en
de 451 geselecteerde unit-tests slagen.
