# Analyse-pagina: eerst het antwoord

**Doel** — Het tabblad Analyse beantwoordt voor elk aandeel eerst ‘wat doe ik nu?’: oordeel, prijsladder en
beslissing in één open blok. De rest staat ingeklapt met een titelregel die de kern al noemt, en klapt vanzelf open
als het aandacht vraagt.

**Vereiste kwaliteit** — De [principes](../../../../CLAUDE.md#principes) en [ui.md](../../../../.claude/rules/ui.md). Het
scherm tekent alleen waarden die de API levert en rekent niets nieuws uit. Bestaande handelingen, meldingen en
formulieren blijven; geen rekenregel en geen nieuwe weigering. Ontwerp: [design.md](design.md).

**Aanleiding.** Het advies staat nu drie keer in beeld (modelzone, aanbeveling, prijsladder), de knop **Beslissing
vastleggen** staat in kaart 2 onder broncontrole, kerncijfers en ‘Wat moet waar zijn?’, en de pagina toont tientallen
alinea's. **Opnieuw opstellen** blijft klikbaar terwijl een advies wordt opgesteld (bevinding 3 december 2026).

## Resultaat

1. **Antwoordblok, altijd open.** Bovenaan: de modelzone met de bestaande badges en rendementszin, het
   dichtstbijzijnde omslagpunt uit de broncontrole, de prijsladder met in de zone de tekens voor modelzone en advies,
   en het beslisvlak met **Beslissing vastleggen** als enige primaire knop. Daaronder twee kerncijfers,
   `kasrendement_j1` (met de kasbrug in woorden) en `stress.verlies_p0`; ontbreekt er een, dan staat op die regel
   de eigen opgeslagen reden. De kopregel noemt bij een eerdere analyse van hetzelfde aandeel diens zone en
   rendement naast die van deze analyse. Een geblokkeerde modelzone houdt haar bestaande blok, met **Nieuwe
   analyse** primair. Het beslisvlak blijft beschikbaar met **Beslissing vastleggen** als secundaire knop.
2. **Ingeklapte secties met titelregel.** *Advies*, *Waarom en wanneer omslaan*, *Onderbouwing* en *Alle analyses*
   staan dicht. Elke titelregel is één regel uit opgeslagen waarden, volgens design.md: advies, relatie tot de
   modelzone en tijdstip; dichtstbijzijnde omslag, benodigde multiple tegen de eigen band en kₑ-ruimte; aantallen
   scenario's en voorbehouden plus de kasbrugstatus; aantal analyses.
3. **Vanzelf open.** Een sectie opent bij het laden als ze aandacht vraagt, met de reden in de titelregel: *Advies*
   bij een opdracht die wordt opgesteld of is mislukt; *Onderbouwing* bij een afwijkende kasbrug.
   Wat Erwin zelf open- of dichtklapt, blijft zo tot hij het tabblad verlaat; een andere analyse krijgt opnieuw
   haar eigen beginstand.
4. **Advies.** These in twee regels, de tijdlijn van adviezen en beslissingen, en **Opnieuw opstellen**, uitgeschakeld
   zolang de opdracht `bezig` is. *These en tegenbewijs* toont de dragende aannames als tabel.
5. **Waarom en wanneer omslaan.** Rendement per scenario naar gewicht tegen houdgrens en eis; vier omslagpunten
   als getal met één regel (`gewogen_omslagmultiple`, `omslag_k_e`, `omgekeerde_toets.omzetgroei`,
   `omslaggewicht`); de bestaande broncontroletabel.
6. **Onderbouwing.** Kasbrugtoets, scenario's, afwijkingen van de basislijn (`aannameredenen`), voorbehouden één
   keer, meer gegevens (alle overige bestaande onderdelen) en het bestaande **Verwijderen**, elk ingeklapt.
7. **API.** De analyse levert ook `kasrendement_j1` (vanaf versie 6) en `kasbrugtoets` (vanaf versie 7) als
   opgeslagen document, net als `broncontrole`, en de voorbehouden (`beslissende_lacunes`); bij een oudere run
   `null`. De frontendtypen volgen uit OpenAPI.
8. **Regel.** [ui.md](../../../../.claude/rules/ui.md) krijgt de regel voor ingeklapte secties met titelregel, de
   badge *wordt opgesteld* in `badge-info` en *kasbrug wijkt af* in `badge-warn`.
9. **Wat Erwin ziet.** Op Analyse staat het antwoord met beslisknop op het eerste scherm, ook op 375 px; daaronder
   vier dichte secties met hun titelregel. Tijdens een nieuw advies staat *Advies* open en is de knop uitgeschakeld.

## Meetbare acceptatie

- `sh scripts/check.sh` slaagt, met gegenereerde API-typen zonder verschil (`sh scripts/api-types.sh`).
- `sh scripts/verify-invoerbehoud.sh` slaagt; `scripts/invoerbehoud.mjs` volgt de nieuwe knophiërarchie,
  klapt *Onderbouwing* open vóór **Verwijderen** en kent de nieuwe API-velden, met behoud van 503-invoerbehoud,
  geblokkeerde zone en 409-verwijderen op 375 px.
- Registreer `31-analyse-pagina-overzicht` bij de ketenstap `eersteanalyse`.

## Beoordeelbare acceptatie

Op Ahold, 1280 en 375 px, licht en donker: bij een gewone analyse zonder open formulier of melding staat het
antwoordblok met beslisknop binnen het eerste scherm (375 × 812). Zone, rendement, koopgrens, koers en houdprijs
zijn gelijk aan de run in Analyse (zelfde afronding). Elke titelregel past op één regel, eventueel afgekapt met ‘…’,
en noemt geen ruwe sleutel. Tijdens **Opnieuw opstellen** staat *Advies* open met de knop uit.

## Beschermde invarianten

- Rekenregels, opgeslagen runs en adviezen blijven gelijk; de API voegt alleen velden toe.
- Nieuwe analyse, rapport maken, beslissing vastleggen, opnieuw opstellen en verwijderen werken zoals nu; bestaande
  meldingen blijven letterlijk.
- Alle secties blijven geladen; inklappen verbergt alleen.

## Buiten deze opdracht

Begripsnamen en getallen in de adviestekst (adviesprompt), het rapport en de andere tabbladen.

## Acceptatietest eigenaar

`sh scripts/verify-ahold-keten-live.sh --acceptatie` zet Ahold klaar via de stap `eersteanalyse`.
Erwin klikt **Eerste analyse opstellen**, ziet *Advies* open met de knop uit en daarna het advies, klikt
**Nieuwe analyse** en daarna **Opnieuw opstellen**, en ziet op desktop en telefoon resultaat 9 met ‘t.o.v. nr. 1’.
