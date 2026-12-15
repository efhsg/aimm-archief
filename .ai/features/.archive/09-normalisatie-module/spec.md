# Normaliseren uit opgeslagen gegevens

**Status:** accepted

**Doel** — Verwerk opgeslagen leveringen en waarnemingen tot herleidbare waarden per peildatum,
zonder bronverzoek of snapshotvorming.

**Vereiste kwaliteit** — [Architectuur en principes](../../../../CLAUDE.md), [testen](../../../../.claude/rules/testing.md).
Na [08](../08-bronnen-module/spec.md). Behoud de [bestaande definities](../../../../project/aimm_canonical_validatie.md).

## Resultaat

- Geef `aimm.normalization` één publieke API. Verplaats mapping, catalogus, boekjaren,
  bronkeuze, bevestiging, volledigheid, valuta, splitsingen en marktselectie uit Evidence.
  Neem de inhoudelijke delen van `_read`, `_fiscal_inputs` en de snapshothelpers mee, inclusief
  koersen en kalender voor de analyse. Verplaats de aanroep uit `make_snapshot` naar application.
- Verwerk opgeslagen documenten tot tekst en voorstellen met citaat via de bestaande lezers.
  Houd model- en bestandsverkeer buiten de zuivere financiële functies. Behoud de laatste
  geslaagde uitlezing bij uitval.
- Laat application de invoer laden, de functies aanroepen en de uitkomst via bestaande feiten,
  extracten en waarnemingen vastleggen. Bewaar ook de selectie per peildatum die 07 nodig heeft.
  Gebruik voor import, hernormalisatie bij release en voorbereiding van een snapshot dezelfde route.
  Verwijder `ReportNormalizer` en de ongebruikte parameter.
- De eigenaar ziet dezelfde waarden, herkomst en gemelde tekorten bij gelijke invoer.

## Meetbare acceptatie

- Draai `sh scripts/check.sh main` en de door `sh scripts/verify-select.sh main` geselecteerde tests.
- Verwerk dezelfde lokale ESEF-, SEC- en EODHD-invoer opnieuw zonder leveranciers of snapshot.
  Vergelijk bedragen, perioden, valuta, bronkeuze, leases, ontbrekende waarden en meldingen exact
  met de [nulmeting](../../../../project/evaluaties/vijf-stappen.md#vergelijking-voor-en-na).
- Toon dat na een mislukte verwerking de vorige geldige versie leesbaar blijft.

## Beoordeelbare acceptatie

Import en herverwerking delen de financiële afleiding. Een opgeslagen selectie vermeldt de
gebruikte invoer en peildatum. Een latere bronwijziging verandert geen eerdere selectie.

## Beschermde invarianten

Geen wijziging aan rekenmethoden, bronvolgorde, betekenis van nul, catalogus of oude snapshots.
Publiceer geldige feiten en bijbehorende succesregistratie atomair.

## Acceptatietest eigenaar

Erwin opent het dossier van Ahold en ziet bij dezelfde peildatum dezelfde waarden en bronverwijzingen.
