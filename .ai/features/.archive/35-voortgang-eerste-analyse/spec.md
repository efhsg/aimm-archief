# Voortgang van de eerste analyse

**Doel** — Tijdens de eerste analyse van elk aandeel ziet de belegger welke stap loopt, wanneer analyse en advies
verwacht zijn en waarom de agent bijstelt, op basis van vastgelegde stappen en gemeten duren.

**Vereiste kwaliteit** — De [principes](../../../../CLAUDE.md#principes): bestaande opdracht, polling en kasbrugtoets
hergebruiken. Besluit Erwin, 3 december 2026, zie [ontwerp](design.md).

**Aanleiding.** Het scherm toont een onbepaalde balk en ‘poging gestart’. `application.eerste_analyses` bewaart één
rij per aandeel zonder stappen, eindtijden of herstelredenen. `application.aanbevelingsopdrachten` mist een eindtijd.

## Resultaat

1. **Stappen vastleggen.** Per opdracht bewaart AIMM elke stap met soort, poging, begin, einde en uitkomst:
   `snapshot` (invoer gelezen), `aannames` (AI-beurt 1), `controle` (rekenen en toetsen) en `bijstellen` (herstelbeurt
   van de agent). Een `controle` eindigt `klaar`, `bijstellen` of `mislukt`. Bij `bijstellen` bewaart ze de reden:
   `kasbrug` met boekjaar, `gerealiseerd`, `basis_j1` en relatieve afwijking volgens dezelfde kasbrugtoets, of
   `overig` met de bestaande herstelreden. Eerdere stappen blijven bewaard. De adviesopdracht krijgt een eindtijd.
   AIMM schrijft stappen in korte eigen transacties.
2. **Schatting.** Per soort (`aannames`, `controle`, `bijstellen`, advies) geldt de mediaan van de laatste 20
   afgeronde stappen over alle aandelen. Tijdens `snapshot` geldt `geen_meting`, omdat die stap geen eigen mediaan
   heeft. De eerste schatting is mogelijk zodra `aannames` loopt. De analysetijd is het begin van de lopende stap
   plus haar mediaan en, als die nog volgt, de controlemediaan. Tel de adviesmediaan erbij voor de adviestijd.
   Boven 1,5 maal de mediaan van de lopende stap of bij ontbrekende meting vervallen beide tijden (`langer` of
   `geen_meting`). Verstreken tijden vervallen afzonderlijk.
3. **API.** `EersteAnalyseStand` levert `stappen` en `verwacht` met beschikbare tijden of de toepasselijke reden.
   Frontendtypen komen uit OpenAPI.
4. **Scherm.** De kaart volgt [design.md](design.md). De onbepaalde balk vervalt. De tijdlijn verschijnt bij twee
   schattingen. Bij poging drie is de extra melding alleen de badge ‘laatste poging’. **Snapshot bekijken** opent
   het snapshot van de opdracht in Snapshots, met dezelfde peildatum als op de kaart. `ui.tsx` krijgt `formatTime`
   (‘22:53’) voor vandaag, naast `formatDateTime` in [ui.md](../../../../.claude/rules/ui.md). De mislukte staat blijft gelijk.
   *Hoe werkt dit?* toont het model, de poging en bij `overig` de herstelreden. Voor de link geldt Erwins besluit
   van 4 december 2026: toon *Beheer → Prompts* alleen als die sectie daadwerkelijk bestaat. De sectie valt onder
   [spec 34](../../34-prompts-snoeien/spec.md).
5. **Wat Erwin ziet.** Na **Eerste analyse opstellen** ziet Erwin lopende en afgeronde analysestappen met tijden en
   beschikbare schattingen. Advies is een verwachte mijlpaal tot de advieskaart overneemt. Bij kasbrugherstel noemt
   de uitleg beide vrije kasstromen, het boekjaar van de gerealiseerde en de procentuele afwijking en richting.

## Meetbare acceptatie

- **Schatting.** Eén eenheidstest met drie duren per soort toetst medianen en verwachte tijden, `langer` boven
  1,5 maal de mediaan, `geen_meting` en verstreken tijden vóór die grens.
- De bestaande kasbrugproef toetst de relatieve afwijking en richting bij een lagere verwachte kasstroom.
- `sh scripts/check.sh` en `sh scripts/api-types.sh` (zonder verschil) slagen.
- Registreer `35-voortgang-eerste-analyse` bij de ketenstap `eersteanalyse`.

## Beoordeelbare acceptatie

In de Ahold-run begint `snapshot` bij de opdrachtstart en sluiten de stappen aan. De toets die het kasbrugherstel
startte is leidend voor boekjaar, bedragen (tolerantie 0,5%) en afgeronde afwijking met richting.
Bij herlezing na opslag van een nieuwer snapshot blijven datum en link gelijk. Geen voortgangspercentage.

## Beschermde invarianten

- Analyse, rekenregels, prompts, weigeringen en opgeslagen runs blijven gelijk; geen webrequest erbij.
- Geen AI-beurt binnen een open transactie; een fout bij het vastleggen van een stap breekt de analyse niet af.
- Een opdracht zonder stappen (van vóór deze spec) toont de kaart met alleen het begin.

## Buiten deze opdracht

Prompt en invoer per beurt bewaren en tonen (*AI-beurten zichtbaar*), voortgang binnen de adviesbeurt, annuleren.

## Acceptatietest eigenaar

`sh scripts/verify-ahold-keten-live.sh --acceptatie` zet via `eersteanalyse` Ahold zonder analyse klaar met bekende
afgeronde stap- en adviesduren van een ander aandeel. Erwin klikt **Eerste analyse opstellen**, ziet in die opdracht
‘Analyse ~uu:mm · advies ~uu:mm’ en volgt de stappen met tijden tot de analyse verschijnt.
