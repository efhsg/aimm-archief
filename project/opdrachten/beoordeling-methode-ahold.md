# Opdracht — Inhoudelijke beoordeling van methode en Ahold-doorrekening

**Sluit:** F3.1 deels (de inhoudelijke beoordeling); de afhandeling volgt in opdracht 9.
**Status:** opgesteld op 22 november 2026, na de release van opdracht 8 (run 180, `97afd6a`).
**Wie:** een beoordelaar met aantoonbare ervaring in jaarrekeninganalyse en waardering. Erwin
kiest en benadert de beoordelaar; agents doen dat niet. Een LLM kan het bewijs controleren,
maar vervangt deze beoordeling niet ([kennisborging](../aimm_kennisborging.md#inhoudelijke-validatie-en-leren)).
**Cyclus:** alleen Markdown op `main`; geen code.

## Doel

Een ervaren beoordelaar zegt of de methode en de eerste Ahold-waardering inhoudelijk deugen,
voordat fase 3 sluit. **Vereiste kwaliteit:** elke bevinding is concreet (welke aanname,
regel of uitkomst, en waarom), heet materieel of niet, en krijgt een afhandeling.

## Pakket

Erwin deelt deze vier stukken in de vorm die de beoordelaar wil (link of PDF):

1. [Ahold-aannames](../../.ai/features/.archive/08-ahold-keten/aannames.md): kernaannames, leases,
   Tesco, bèta, kₑ, alternatief en beslisprofiel (één pagina).
2. [Uitvoeringsverslag opdracht 8](../../.ai/features/.archive/08-ahold-keten/implementation/report.md):
   uitkomsten per scenario, toetsen, historische multiples en ontbrekende brongegevens.
3. [Statustabel van bijlage A](../aimm_mvp.md#statustabel): welke rekenregels gelden.
4. [Rekenprotocol](../price_quality_analysis/skill/rekenprotocol.md), als naslag.

Uitkomst op P0 €34,58 (20 november 2026): gewogen horizon-IRR 21,00% en koopgrens K(q) €45,27
bij q 10%; de margevariant (Basis vier jaar 3,4%) geeft 16,72% en €40,88.

## Vragen

1. **Methode.** Past FCFE per blijvend aandeel met economische eindfase, en de scheiding van
   V0, verkoopprijs op H en koopgrens, bij een supermarktketen met veel leaseschuld? Zijn
   leases consequent als financiering verwerkt (schuld, rente, D&A, vervanging)?
2. **Kapitaalkosten.** Is kₑ 5,97% (gemengde bèta 0,30/1,0, ERP van Damodaran plus 22 bp, Rf
   AAA EUR 10 jaar) verdedigbaar, en de band 4,66–6,70%? De open reviewbevinding van run 180:
   de bètavergelijking met Carrefour en Jerónimo Martins sluit kas, schuld en leases niet aan.
3. **Kernaannames.** Dragen omzetgroei, EBIT-marge en stabiele groei met 11% rendement op
   nieuw vermogen het oordeel? Zijn anker, bereik en omslagvoorwaarde bruikbaar? Ontbreekt
   een aanname die zwaarder weegt?
4. **Verkoop op H.** P[H] impliceert EV/EBITDA 8,38×, boven de eigen band van 5,54–6,82×
   (2021–2025). Is de economische verkoopprijs verdedigbaar, of hoort de P/FCFE-verkoop
   (basis-IRR 7,12%) leidend te zijn?
5. **Weglatingen.** Is het verantwoord de Tesco-overname (€1,7 mld inclusief leases) buiten
   alle scenario's te laten, en de kasbuffer op €2,5 mld te zetten?
6. **Scenario's.** Zijn de gewichten 10/25/50/15 en het negatieve stresspad (verlies 19,62%
   bij P0) redelijk?
7. **Prioriteit.** Welke ontbrekende brongegevens uit het verslag (§ Brongegevens voor
   opdracht 10) veranderen de uitkomst het meest?

## Vastlegging

Erwin of een agent schrijft de bevindingen in `project/evaluaties/beoordeling-methode-ahold.md`:

- kop met beoordelaar en ervaring (naam alleen als de beoordelaar dat goedvindt), datum en
  getoetste versie (`97afd6a`, run 180);
- per bevinding een regel: ID (BMA-01, …), vraag, bevinding, materieel ja/nee, afhandeling
  (verwerkt in …, verworpen met reden, of open) en wie besliste.

## Meetbare acceptatie

1. Het verslag noemt een beoordelaar met ervaring in jaarrekeninganalyse en waardering.
2. Elke vraag heeft een antwoord of de vermelding "niet beoordeeld".
3. Elke materiële bevinding heeft een afhandeling; opdracht 9 verwerkt de open punten.

Zonder beoordeling blijft dit deel van F3.1 **niet geverifieerd**; opdracht 9 benoemt dat dan.
