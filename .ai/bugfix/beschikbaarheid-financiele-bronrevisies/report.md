# Eén bewezen beschikbaarheidsdatum per financiële bronrevisie

**Status:** open
**Doel:** bij gelijk bronbewijs levert een herstelde selectie of snapshot hetzelfde oordeel over
beschikbaarheid als een nieuwe selectie. Dit geldt voor alle financiële posten die hun datum
aan die revisie ontlenen.
**Vereiste kwaliteit:** [architectuur en principes](../../../CLAUDE.md),
[financiële definities](../../../project/aimm_canonical_validatie.md) en
[testen](../../../.claude/rules/testing.md).

## Symptoom

[Loop 589, review 7, R7-F1](../../features/.archive/66-zelfstandig-analysesnapshot/implementation/report.md).
Neem een geslaagde ESEF-import met registratiedag 28 november en een mislukte herimport
van dezelfde filing met dag 26 november. In een oudere selectie staat bij betaald dividend
ten onrechte 26 november. Na migratie 0057 geeft die post op koersdatum 27 november nog
een dividendrendement van 0,1. Een nieuwe selectie met dezelfde gegevens sluit de post
terecht uit. Dit is een reproduceerbaar proefgeval.

## Oorzaak

In `backend/migrations/versions/0057_analysesnapshot.py` koppelt `_source` het herstel
van de ESEF-datum aan de verrijking van inkoop, operationele kasstroom en leases.
Daarbuiten blijft een verkeerde dag staan. Ook het SEC-herstel in `_complete` is beperkt
tot leases. Onderzoek per bron welke posten en opslagpaden dezelfde fout kunnen dragen.

## Gewenst gedrag

Normalisatie bepaalt de beschikbaarheid uit de bij de post behorende geslaagde
bronrevisie, onafhankelijk van de naam van de post. Houd de eigen datumregel van elke
bron aan, zoals de lokale ESEF-registratiedag en de SEC-indieningsdag. Een mislukte
poging of een andere revisie mag die dag in geen van beide richtingen verschuiven.

Herstel ook na een al uitgevoerde 0057 ontbrekende en foutief ingevulde datums in
bestaande selecties en snapshots, inclusief snapshots zonder selectie. Gebruik uitsluitend
lokaal bewijs dat bij de oorspronkelijke vastlegging hoort. Bewaar een bewezen latere
datum. Bij ontbrekend of tegenstrijdig bewijs blijft de dag onbekend. Een berekening
die tijdige beschikbaarheid vereist gebruikt de post pas vanaf de bewezen dag.

## Acceptatie

- Reproduceer R7-F1 vóór herstel. Toon daarna op 27 november een onbekend rendement
  en vanaf 28 november bij gelijke overige invoer het juiste rendement. Toets ook een
  andere post buiten de oude uitzonderingen en de omgekeerde fout met een te late datum.
- Vergelijk nieuwe normalisatie en de daadwerkelijke upgrade vanaf 0057 in een geïsoleerde
  testdatabase. Wissel de importvolgorde en toets ook een onduidelijke revisie.
  Behoud correcte ESEF- en SEC-gegevens, inclusief inkoop- en leasegegevens.
- Leg de regressie vast en vermeld de uitkomsten van `sh scripts/check.sh main` en de
  relevante integratietests volgens `sh scripts/verify-select.sh main`.

## Beschermde invarianten

Behoud bedragen, perioden, valuta, bronverwijzingen, identiteiten en koppelingen.
Vingerafdrukken en ontdubbeling blijven kloppen. Afgeronde analyses en rapporten
blijven ongewijzigd. Analyse gebruikt alleen het snapshot. Onbekend blijft onbekend.

## Buiten deze opdracht

Geen nieuwe bronophaalactie, uitzonderingenlijst, controlelaag of wijziging van rekenregels.

## Acceptatietest eigenaar

Laat met de lokale proefgegevens naast elkaar zien welke bronrevisie, datum en uitkomst
de oude en nieuwe route rond de koersdatum opleveren. Dit moet zonder externe bron of
nieuwe agentanalyse te controleren zijn.
