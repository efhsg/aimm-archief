# Aannames herzien

**Doel** — Een analyse blijft actueel zonder dat haar oordeel tussen runs verschuift door de keuze van het model. Het
model herziet de aannames vanaf de vorige run: wat geen nieuw feit raakt, blijft staan, en elke wijziging noemt het
feit dat haar draagt. Goed genoeg voor het kwaliteits- en prijsoordeel; geen extra modelbeurten om variatie weg te
middelen.

**Vereiste kwaliteit** — De [principes](../../../../CLAUDE.md#principes) en [testing.md](../../../../.claude/rules/testing.md).
De bestaande eerste-analyse-opdracht en de bestaande herbeoordeling met ouder; geen tweede route. Ontwerp:
[design.md](design.md).

**Aanleiding.** Een eerste analyse start alleen bij een aandeel zonder analyse (`start_met_peildatum`,
`application/eerste_analyse.py:125`, ‘Dit aandeel heeft al een analyse’). Daarna kopieert ‘Nieuwe analyse’ de
aannames van een ouder; Erwin wijzigt daar alleen kansen en normen. Wie de aannames na nieuwe feiten wil laten
bijwerken, moet de analyses verwijderen en blanco opnieuw beginnen. Zo ging ASML op 10 december van KOPEN (houdprijs
± €1.406) naar HOUDEN (± €1.350) zonder ander feit: het model koos alle aannames opnieuw.

## Resultaat

1. **Herzien starten.** Bij een getoonde analyse staat ‘Aannames laten herzien’. Het start de bestaande opdracht
   (voortgang, controles en herstelbeurten zoals bij de eerste analyse) op het nieuwste snapshot, met deze analyse als
   vertrekpunt. Zonder analyse blijft ‘Eerste analyse opstellen’ zoals nu. *Erwin ziet dezelfde voortgang als bij een
   eerste analyse.*
2. **Vertrekpunt als invoer.** De vraag aan het model bevat de aannames van het vertrekpunt met hun redenen. Het doel
   in de vraag: houd elke aanname vast, tenzij een feit in het snapshot of een geciteerde passage een andere waarde
   rechtvaardigt; noem dat feit in de reden. Een ongewijzigde aanname houdt haar reden.
3. **Uitkomst.** Een nieuwe analyse heeft het vertrekpunt als ouder. Erwin ziet oud en nieuw in
   ‘Herbeoordeling van nr. N’ en de reden per gewijzigde aanname. Bij een volgens Analytics identieke variant blijft
   de getoonde analyse staan en eindigt de opdracht als gereed met ‘Geen aanname gewijzigd’.

## Buiten deze opdracht

Het dragersoverzicht en de ankers (stap 2 van het ontwerp), nieuw rekenwerk, een herziening die vanzelf start bij een
nieuw jaarverslag, opnieuw blanco beginnen naast bestaande analyses, `aanbevelingspassages` (documentketen stap 4).

## Meetbare acceptatie

- Een vaste lezer wijzigt op hetzelfde snapshot één aanname met reden. De analyse heeft een ouder en precies die
  invoerwijziging. Toets bij een identieke variant resultaat 3. Zonder bestaande analyse start de eerste analyse zoals nu.
- De vraag bevat de aannames en redenen van het vertrekpunt; een eerste analyse zonder vertrekpunt vraagt hetzelfde
  als nu.
- `sh scripts/check.sh` slaagt, net als de integratietests die `sh scripts/verify-select.sh main` noemt. Frontendtypen uit OpenAPI.
- Ketenstap en map `aannames-herzien` na `eersteanalyse`. Herzie Ahold op hetzelfde snapshot met het echte model.
  Log beide modelzones en de uitkomst uit resultaat 3, met oud, nieuw en het genoemde feit per wijziging.

## Beoordeelbare acceptatie

Erwin kan bij elke gewijzigde aanname het feit aanwijzen; een wijziging zonder feit is een afwijking.

## Beschermde invarianten

- Bestaande analyses, snapshots en de route ‘Nieuwe analyse’ blijven gelijk.
- Geen HTTP of LLM binnen een open transactie; het model leest alleen snapshot en passages, zoals nu.

## Acceptatietest eigenaar

`sh scripts/verify-ahold-keten-live.sh --acceptatie`. Erwin controleert resultaat 3 en opent daarvoor een eventuele
nieuwe analyse uit het log.
