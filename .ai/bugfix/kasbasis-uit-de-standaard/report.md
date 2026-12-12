# Kasbasis uit de verslaggevingsstandaard

**Status:** open
**Methode met bron:** Onder IFRS staat de aflossing van leaseverplichtingen altijd in de financieringskasstroom
(IFRS 16.50(a); IAS 7.17(e)). Onder US GAAP staan betalingen voor operationele leases in de operationele kasstroom
(ASC 842-20-45-5(c)); alleen de aflossing van financieringsleases staat in de financieringskasstroom (ASC
842-20-45-5(a)). Kasconversie is vrije kasstroom gedeeld door nettowinst (McKinsey *Valuation*, Koller e.a.).
**Doel:** Elk boekjaar met tijdig bewijs uit de verslaggevingsstandaard krijgt een kasbasis. Dan rekent AIMM
voor elk EU- en VS-aandeel de gerealiseerde vrije kasstroom, de kasconversie en de kasbrugtoets uit het snapshot.
Nu blijven ze leeg, tenzij de leasepost zelf een financieringstag draagt.
**Vereiste kwaliteit:** de [principes](../../../CLAUDE.md#principes), [codestandaard](../../../.claude/rules/coding-standards.md)
en [testing.md](../../../.claude/rules/testing.md); het bestaande mechanisme hergebruiken (`kasbasis` in
`analytics/rapportinvoer.py`, `gerealiseerd` in `analytics/kasbrug.py`, de vindplaats van een
ESEF- of SEC-bron); geen nieuw begrip, geen nieuwe bron, geen UI-wijziging.
**Vastgelegd:** 12 december 2026, uit bevinding M3 van de controle van ASML (analyse `2be2fcae`, snapshot `dc5b8083`,
11 december; [verslag](../../../artifacts/controle/ASML-2026-12-11/verslag.md), lokaal).

## Symptoom

In de run van ASML is de kasconversie in alle zeven boekjaren "niet van toepassing", met de reden "Kasbasis van het
boekjaar is onbewezen". De aanbeveling schrijft daarom "gerealiseerde kasconversie ontbreekt" en weegt een
"ontbrekende kasbrug" mee in HOUDEN. Het snapshot heeft de posten wel. Voor 2025: operationele kasstroom 13.826,5
(ESEF, `ifrs-full:CashFlowsFromUsedInOperatingActivities`), capex 2.710,4 (ESEF), betaalde rente buiten CFO 114,5
(ESEF), leasebetalingen 88,7 (document, jaarverslag p. 292) en nettowinst 10.213,0 (ESEF). Het rendement op kapitaal
rekent al (92,8% in 2025).

## Oorzaak

`kasbasis` bewijst `leasebetalingen_buiten_cfo` alleen als de bron van `leasebetalingen` een van de tags in
`FINANCIERINGSTAGS` draagt. ASML tagt die post niet in ESEF; de waarde komt uit het jaarverslag. Zonder kasbasis
geeft `gerealiseerd` geen vrije kasstroom, en dus geen kasconversie en geen kasbrugtoets.

## Gewenst gedrag

1. **Kasbasis uit de standaard.** Per boekjaar telt bewijs dat uiterlijk op de koersdatum van P0 beschikbaar was.
   Een ESEF-bron van `operationele_kasstroom` met `ifrs-full:` geeft `leasebetalingen_buiten_cfo` waar, met als
   vindplaats "IFRS 16.50(a)" en die bron. De SEC-nulpost voor `leasebetalingen` met "geen tag voor financiële
   leases in de 10-K" geeft onwaar, met als vindplaats "ASC 842-20-45-5" en die bron.
   Een getagde leasepost (`FINANCIERINGSTAGS`) blijft bewijs zoals nu en gaat voor. De waarde van `leasebetalingen`
   mag uit elke bron komen. Ontbreekt die waarde terwijl de leases buiten CFO staan, dan noemt `gerealiseerd` dat
   als reden (bestaand gedrag).
2. **Geen bewijs zonder standaard.** Zonder tijdig bewijs uit regel 1 blijft het boekjaar open zoals nu.

*Erwin ziet bij ASML in Aanbevelingen een kwaliteitstekst met kasconversie in plaats van "kasconversie ontbreekt",
en een kasbrugtoets met uitkomst in plaats van "kasbasis onbewezen".*

## Acceptatie

- `sh scripts/verify-kwartaalopening-uit-kwartaalbericht-live.sh --acceptatie` logt uit de eerste analyse voor het
  laatste boekjaar de kasbasis (waarde en vindplaats), de gerealiseerde vrije kasstroom, de kasconversie en de status
  van de kasbrugtoets. Voor ASML 2025 geldt binnen 0,5%: kasbasis waar met "IFRS 16.50(a)", vrije kasstroom
  13.826,5 − 2.710,4 − 114,5 − 88,7 = 10.912,9 en kasconversie 10.912,9 / 10.213,0 = 1,069 (vindplaats: de posten
  onder Symptoom, uit snapshot `dc5b8083`; het nieuwe snapshot moet dezelfde jaarposten hebben).
- `backend/tests/test_rapportinvoer.py`, door bestaande tests aan te passen of aan te vullen, per regel één normaal
  en één faalgeval: `ifrs-full` geeft waar, de SEC-nulpost geeft onwaar bij een operationele kasstroom uit EODHD,
  een getagde leasepost gaat voor. Alleen EODHD of bewijs na de koersdatum laat het jaar open.
- `sh scripts/check.sh` slaagt, net als de integratietests die `sh scripts/verify-select.sh main` noemt.

## Beschermde invarianten

- Bestaande snapshots en analyses veranderen niet; alleen een nieuwe analyse vult de kasbasis zo.
- Een expliciete `historische_kasbasis` van de agent, ook een lege, blijft staan.
- De kasdefinitie blijft "CFO − kascapex − rente en leases buiten CFO" (`kasbrug.DEFINITIE`).

## Buiten deze opdracht

- Kasconversie en rendement op kapitaal als vaste rij in Analyse of in het rapport; nu gaan ze alleen naar de
  aanbeveling.
- Of `leasebetalingen` uit een document alleen de aflossing of ook leaserente bevat.

## Reparatie

**Oorzaak.** `kasbasis` in `analytics/rapportinvoer.py` las alleen de bron van `leasebetalingen` en zocht daar
een tag uit `FINANCIERINGSTAGS`. Bewijs uit de verslaggevingsstandaard (een ESEF-CFO onder `ifrs-full:`, of de
SEC-nulpost "geen tag voor financiële leases in de 10-K") telde niet, dus bij ASML bleef elk boekjaar open.

**Wijziging.** `kasbasis` loopt nu een vaste rij regels af; per boekjaar wint de eerste met tijdig bewijs
(beschikbaar uiterlijk op de koersdatum van P0, zoals eerst):
1. een getagde leasepost (`FINANCIERINGSTAGS`) → waar, vindplaats als voorheen;
2. `STANDAARDBEWIJS`: een ESEF-bron van `operationele_kasstroom` met `ifrs-full:` → waar, vindplaats
   "IFRS 16.50(a) · esef: …"; de SEC-nulpost van `leasebetalingen` → onwaar, vindplaats "ASC 842-20-45-5 · sec: …".
`snapshotwaarden` verwijst naar de post van het bewijs. De waarde van `leasebetalingen` mag uit elke bron komen;
ontbreekt ze, dan noemt `gerealiseerd` dat (ongewijzigd). Een expliciete `historische_kasbasis` van de agent
blijft staan (`aanvulling` ongewijzigd); `kasbrug.DEFINITIE` is niet aangeraakt.

De live-proef `scripts/verify-kwartaalopening-uit-kwartaalbericht-live.sh` logt in de analysestap een regel
`KASBASIS <jaar> <waarde> · <vindplaats> · FCF … · KASCONVERSIE … · KASBRUG <status> …` en eist voor ASML 2025
kasbasis waar met "IFRS 16.50(a)", FCF 10.912,9 mln en kasconversie 10.912,9 / 10.213,0, elk binnen 0,5%.

**Bewijs.** `backend/tests/test_rapportinvoer.py::test_kasbasis_uit_de_verslaggevingsstandaard`, zes gevallen:
`ifrs-full`-CFO met lease uit EODHD geeft waar; SEC-nulpost met CFO uit EODHD geeft onwaar; getagde leasepost
gaat voor; alleen EODHD, een ESEF-CFO na de koersdatum en een SEC-nulpost na de koersdatum laten het jaar open.
Met de oude `rapportinvoer.py` falen de gevallen IFRS en SEC (2 failed, 13 passed); met de fix slaagt het
bestand (15 passed). `sh scripts/check.sh` gaf exit 0 (LAAG 1 GESLAAGD). De integratietests en de live-proef
heeft deze stap niet gedraaid.

### Herstel R1-F1

**Geschonden regel.** Een kasbasis die AIMM uit het eigen snapshot vult, is snapshotinvoer en vraagt geen reden
van de agent (`_valideer_variant`: "alleen wat AIMM nu uit het eigen snapshot vult … is automatisch verklaard").

**Oorzaak.** `_KasbrugContext.voorbereiden` in `application/eerste_analyse.py` zette de aanvulling met
`aannames.update(aanvulling(...))` in de aannames zelf, vóór `Runs.maak`. Daar gaf `aanvulling` dan niets meer
terug, dus herkende `_valideer_variant` de kasbasis niet als AIMM-aanvulling. Een vertrekpunt zonder kasbasis op
hetzelfde snapshot gaf zo bij elke poging "Gewijzigde variantvelden vereisen een reden: historische_kasbasis…".
Vóór deze fix gaf `kasbasis` bij ASML niets, dus trad het daar niet op.

**Wijziging.** `voorbereiden` toetst de kasbrug op een gevulde kopie (`{**aannames, **aanvulling(...)}`) en laat
de aannames zelf ongemoeid; `Runs.maak` vult en verklaart de aanvulling zoals bij elke run. Dit geldt ook voor
dividend en indexrij, die dezelfde route volgen. Geen ander pad zet de aanvulling vóór `Runs.maak`.

**Bewijs.** `backend/tests/test_eerste_analyse.py::test_herziening_bewaart_de_kasbasis_uit_het_eigen_snapshot`:
vertrekpunt zonder kasbasis, daarna een herziening op hetzelfde snapshot met een ESEF-CFO onder `ifrs-full:`. Zonder
de wijziging mislukt de opdracht na drie pogingen op de variantvelden van `historische_kasbasis`; met de wijziging is
ze gereed en draagt de nieuwe run de kasbasis met "IFRS 16.50(a)". `test_eerste_analyse.py`, `test_rapportinvoer.py`
en `test_kasbrug.py`: 89 passed. `sh scripts/check.sh`: exit 0 (LAAG 1 GESLAAGD). Integratietests en live-proef heeft
deze stap niet gedraaid.
