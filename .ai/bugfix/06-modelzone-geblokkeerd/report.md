# Geblokkeerde modelzone vult Analyse met ruwe redenen

**Status:** open
**Vastgelegd:** 2 december 2026 (Erwin, eerste analyse van Ahold op aimm-dev, Analyse nr. 1)
**Herkomst:** code op `main`, alleen gelezen; geldt voor elk aandeel met een geblokkeerde modelzone.
**Git-basis bij onderzoek:** `8cb63c8`
**Ontwerp:** [design.md](design.md), naar canvas [Analyse: modelzone geblokkeerd](https://claude.ai/artifact/NsR4rRs7BJhkbZRE1n679c#artboard-Geblokkeerd);
[Schermen en huisstijl](../../../.claude/rules/ui.md)

## Symptoom

Bij een geblokkeerde modelzone toont Analyse onder "Modelzone" alle redenen als één alinea van 26 px vet,
met ruwe getallen: "geblokkeerd: Negatief: Jaar 1: buffertekort van 446509170.00000000.: Negatief: Jaar 2: …".
Dat zijn ruwe API-waarden op het scherm (`ui.md`), en de kop is onleesbaar.

## Oorzaak

- `Outcome` in `frontend/src/components/security-analyses.tsx:333` toont `zone ?? statusText(run.modelzone)` in
  de `<strong>` van `.analysis-zone`, die voor één woord (KOPEN, HOUDEN, VERKOPEN) op `--fs-6` staat.
  `statusText` plakt status en alle redenen aaneen.
- De redenen komen uit `financieringsstatus` (`backend/src/aimm/analytics/returns.py:236`) als vrije tekst met
  een onafgerond `Decimal`. De bedragen per scenario en jaar staan gestructureerd in de liquiditeit van elk
  scenario (`Liquiditeit`: jaar, soort, tekort), die het rapport al als kasblokken toont
  (`application/rapport_schema.py`, `_kasblokken`).

## Gewenst gedrag

- Bij een modelzone zonder zone toont de kop "Modelzone" met alleen een `Badge` van de status ("geblokkeerd"),
  geen redenen in de kop.
- Daaronder één zin: "Het model rekent geen rendement: in elk scenario is de geplande uitkering groter dan de
  kas die het snapshot toelaat." met een link naar **Nieuwe analyse**; bij een financieringstekort "… groter dan
  de financiering die het snapshot toelaat."
- Daaronder een tabel "Buffertekort per scenario" (of "Financieringstekort") uit de opgeslagen liquiditeit: een
  rij per scenario, een kolom per jaar met een tekort, bedrag in mln van de runvaluta via de bestaande
  bedragopmaak, "geen" waar het jaar toereikend is. Geen nieuwe berekening of rekenversie.
- Overige redenen van de modelzone (geen tekort) staan als gewone tekstregels onder de tabel.
- Bij een geblokkeerde zone is **Nieuwe analyse** de primaire knop en **Rapport maken** secundair.

## Acceptatie

- `scripts/invoerbehoud.mjs` krijgt één geval: een opgeslagen run met geblokkeerde modelzone toont de badge
  "geblokkeerd", de tabel met "446,5" voor Negatief jaar 1, en geen "446509170" op de pagina.
- `sh scripts/check.sh` slaagt.
- Erwin opent in de acceptatieomgeving een analyse met geblokkeerde modelzone en vergelijkt met het ontwerp.

## Buiten deze opdracht

De oorzaak van het buffertekort in de aannames van de eerste analyse, de tekst van de redenen in `analytics`,
en het rapport.
