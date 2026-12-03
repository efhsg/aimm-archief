# Design voortgang eerste analyse

Bij een verschil wint de [spec](spec.md); [ui.md](../../../../.claude/rules/ui.md) wint voor tokens, badges en tekst.
Het scherm toont alleen `stappen` en `verwacht` uit de API en rekent zelf niets uit. Canvas: pagina *Eerste analyse
bezig* ([ontwerp](https://claude.ai/artifact/VQJfFrg4cDuzpXMxhG7AUj#page-eerste)).

## Kaart

- **Kop** ‘Eerste analyse wordt opgesteld’. Statusregel: `badge-info` ‘stap {n} van 4’, dan ‘Analyse ~{tijd} ·
  advies ~{tijd} · je kunt deze pagina verlaten’ (tijden via `formatTime`). Een verstreken tijd valt weg, de andere
  blijft. Zonder tijden: ‘nog geen schatting’ (`geen_meting`) of ‘duurt langer dan gebruikelijk; de agent werkt nog’
  (`langer`).
- **Links** de stappenlijst (`ol`, `aria-current` op de lopende stap): *Snapshot gelezen*, *Aannames opstellen*,
  *Rekenen en controleren*, *Advies*. Klaar: vinkje, eindtijd rechts in mono, bij *Aannames* de duur. Lopend: open
  cirkel met stip en ‘· bezig’; bij *Rekenen en controleren* tijdens `bijstellen` ‘· agent stelt bij’. Nog niet:
  lege cirkel, alleen de naam. *Advies* is een verwachte mijlpaal (‘~{tijd}’); zodra de analyse gereed is, neemt de
  bestaande advieskaart het over.
- **Rechts** ‘Nu’ met een inhoudelijke titel: bij *Aannames* ‘Scenario’s en aannames met bron’; bij een
  kasbrugcontrole ‘Verwachte kasstroom {p}% te hoog’ of ‘te laag’, volgens de richting uit de API; bij `overig`
  ‘Controle: de agent stelt bij’.
  Daaronder:
  - **Tijdlijn**, één balk van start tot advies, gevuld tot nu, met een streep bij de analyse; labels ‘gestart
    {tijd}’, ‘analyse ~{tijd}’, ‘advies ~{tijd}’. Alleen bij twee schattingen. Toegankelijke naam met dezelfde tijden.
  - **Uitleg**, alleen voor de lopende stap. Kasbrug: ‘De verwachte vrije kasstroom voor het eerste jaar,
    {basis_j1}, ligt {p}% boven (of onder) de {gerealiseerd} die {bedrijf} in {boekjaar} echt binnenhaalde. De agent
    verklaart dat met een bron, of stelt groei, marge of investeringen bij. Dit is een gewone controle; daarna rekent
    AIMM opnieuw.’ Bedragen via `formatAmount` in mrd; cijfers uit de toets die het herstel startte.
  - **Intussen**: ‘Snapshot bekijken’ opent het snapshot van de opdracht in Snapshots · ‘snapshot van
    {formatDate}’ met dezelfde peildatum.
  - *Hoe werkt dit?* (ingeklapt): model, poging {n} van 3, bij `overig` de herstelreden, en een link naar
    *Beheer → Prompts* alleen als die sectie bestaat (speccorrectie #30).

## Laatste poging

Bij poging 3 wordt de badge `badge-warn` ‘laatste poging’; verder verandert er niets. Eerdere pogingen tonen geen
pogingnummer buiten *Hoe werkt dit?*.

## Breedte

- 375: één kolom; ‘Nu’ met tijdlijn en uitleg eerst, de stappenlijst eronder, dan *Intussen* en *Hoe werkt dit?*.
