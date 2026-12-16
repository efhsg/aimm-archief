# Betrouwbare beschikbaarheidsdatums bij normalisatie

**Status:** open
**Doel:** AIMM gebruikt bij een nieuwe selectie alleen tijdig bewezen informatie voor
een tijdsafhankelijk kwaliteits- of prijsoordeel. Normalisatie neemt die beslissing één keer.
**Vereiste kwaliteit:** [architectuur en principes](../../../CLAUDE.md) en
[testen](../../../.claude/rules/testing.md).

## Symptoom

[Loop 589, R7-F1](../../features/.archive/66-zelfstandig-analysesnapshot/implementation/report.md)
betrof een oud snapshot. Nieuwe selecties verwerken dat dividendvoorbeeld al goed.
Loop 593 liet wel zien dat een ontbrekende ESEF-registratie een nieuwe selectie kan
afbreken en dat een SEC-stand zonder bewezen indieningsdag kan meetellen.

## Oorzaak

De datum van de gekozen revisie wordt niet overal op dezelfde manier vastgesteld
en gebruikt. Zo bewijst de balansdatum van een aandelenstand geen tijdige indiening.

## Gewenst gedrag

Bepaal bij nieuwe normalisatie de beschikbaarheid voor alle betrokken financiële posten
uit de gekozen, geslaagde bronrevisie. Gebruik voor ESEF de lokale registratiedag en voor
SEC de indieningsdag van het jaar- of kwartaalbericht. Een mislukte poging of andere
revisie verschuift die dag niet. Bij ontbrekend of tegenstrijdig bewijs blijft de datum
onbekend. Laat alleen een tijdige post meetellen waar de datum ertoe doet. Laat de
bestaande bronkeuze de overige kandidaten wegen.

Hergebruik gericht het werk van Loop 593 via `git diff 5e35441c 30b61a12`, met name
`registration_days`, `sec_filing_days` en de proeven voor nieuwe selecties.
Neem alleen over wat de gewone normalisatieroute nodig heeft.

## Acceptatie

- Laat met lokale proefgegevens zien dat een ontbrekende ESEF-datum de selectie niet
  stopt en dat een mislukte herimport de bewezen dag niet verandert.
- Toon dat een SEC-jaarstand pas vanaf de indieningsdag meetelt en een kwartaalbericht
  met strijdige dagen geen tijdige opening bewijst. Hergebruik bestaande proeven.

## Beschermde invarianten

Bestaande selecties, snapshots, analyses en rapporten blijven ongewijzigd.
Opslag bewaart de uitkomst. Analyse en rapportage gebruiken hun bestaande invoer.

## Buiten deze opdracht

Geen migratie 0058, historische reconstructie of tweede normalisatieroute.
Geen nieuwe bronophaalactie, controlelaag of wijziging van rekenregels.

## Acceptatietest eigenaar

Toon uit de proeven de bron, de bewezen of onbekende datum en het gevolg voor de
nieuwe selectie. Bestaand bewijs op de aangeboden versie volstaat.
