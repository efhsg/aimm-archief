# Gerichte herstelbeurt bij Eerste analyse

**Doel** — Weigert **Eerste analyse opstellen** een leesbaar aannamebestand, dan levert de agent alleen de
gewijzigde velden. De eerste beurt blijft gelijk.

**Vereiste kwaliteit** — De [principes](../../../../CLAUDE.md#principes). Hergebruik het bestaande veldpadformaat.
Geen nieuwe controle, rekenregel of route.

**Aanleiding.** Ook bij één fout veld herhaalt de agent nu ruim 400 jaarwaarden.

## Resultaat

1. **Herstelvraag.** AIMM geeft de vorige uitvoer en alle weigeringsredenen. Het eerste aannamebestand dat als
   JSON-object leesbaar is, vormt de basis. Met een basis vraagt AIMM per veldpad een nieuwe waarde (met reden
   waar vereist) of verwijdering. Zonder basis vraagt AIMM het volledige bestand.
2. **Toepassen.** AIMM vervangt of verwijdert velden en vult ontbrekende velden uit de aannamevorm aan.
   Een niet-toepasbare lijst (zoals bij een onbekend pad) wordt met reden geweigerd en laat de basis intact.
   Het samengestelde bestand wordt de basis en doorloopt daarna alle bestaande controles, inclusief `analyse_run`.
3. **Grens.** Hooguit drie beurten in totaal en ‘mislukt’ met de laatste reden. Bij succes bevat de run het
   volledige gevalideerde aannamebestand.

## Buiten deze opdracht

De eerste beurt, de aannamevorm, Nieuwe analyse, varianten en
[velden afleiden uit het snapshot](../../.backlog/22-eerste-analyse-kernkeuzes/spec.md).

## Meetbare acceptatie

- **Eenheidstests (testprovider).** Na de eerste weigering vult beurt twee `opening.cash` aan en corrigeert
  beurt drie `scenarios[basis].jaren[1].payout`. Eén run bevat beide correcties en de overige oorspronkelijke waarden.
  Een lijst met een geldige wijziging vóór een onbekend pad wordt geweigerd. De volgende beurt gebruikt de
  oorspronkelijke waarde. Na drie weigeringen volgt ‘mislukt’ met de laatste reden en nul runs.
- `sh scripts/check.sh` slaagt.

## Beoordeelbare acceptatie

Met een basis vraagt AIMM alleen wijzigingen, anders het volledige bestand. Een verwijderd veld ontbreekt in
het samengestelde bestand. Een ongeldige `payout` op een bekend pad wordt met de bestaande validatiereden geweigerd.

## Beschermde invarianten

- Opgeslagen runs, rekenversie en rekenkern blijven gelijk; een run is herhaalbaar uit haar aannames.
- Financiële brondata komen uit het startsnapshot. Eerste analyse gebruikt bestaande lokale aanbevelingspassages
  en haalt geen bronnen op.

## Acceptatietest eigenaar

`sh scripts/verify-ahold-keten-live.sh --acceptatie` bereidt het dossier voor via de stap `eersteanalyse`.
Erwin start **Eerste analyse opstellen** in een voorbereid dossier zonder analyse, met de vereiste marktbegrippen
in het startsnapshot, en ziet één run verschijnen.
