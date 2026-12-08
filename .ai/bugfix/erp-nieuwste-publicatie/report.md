# Aandelenrisicopremie uit de nieuwste publicatie

**Status:** open
**Doel:** de marktimport kiest per begrip de nieuwste publicatie die uiterlijk op P verscheen, zodat de
kapitaalkosten en het prijsoordeel op actuele marktgegevens rusten. Nu nam ze voor Novo Nordisk (DKK) een
aandelenrisicopremie uit 2022: 8,84% in plaats van ongeveer 4,2%. Daardoor kwamen de eigenvermogenskosten op 12,4%.
Dat geldt voor elke valuta.
**Vereiste kwaliteit:** de [principes](../../../CLAUDE.md#principes); KISS en YAGNI. Alleen de vaste tekst van
`vraag` in `backend/src/aimm/application/marktgegevens.py` verandert. Er komt geen nieuwe bron in code, geen
ouderdomsgrens en geen nieuwe controle.
**Vastgelegd:** 8 december 2026, na de Novo-proef na bugfix marktgegevens-buiten-eur (besluit Erwin: "Twee aparte
rapporten").

## Symptoom

De marktimport van Novo slaagde met vier begrippen. De aandelenrisicopremie kwam van Forsyningstilsynet: een
Carnegie-studie over de impliciete premie van de Deense markt, gepubliceerd op 22 december 2022, met een waarde van
0,0884. Het meegegeven bronvoorbeeld, Damodarans `ctryprem.html` (update van januari 2026, Denemarken 4,23%), werd
niet gebruikt. De eerste analyse noemde zelf als lacune: "ERP heeft gegevenspeildatum november 2022".

## Oorzaak

De vaste tekst van `vraag` duwt de agent naar oudere en lokale bronnen:
- "er is geen maximale ouderdom";
- "Als de zoekvraag rond P niets bruikbaars geeft, zoek dan ook eerdere publicaties";
- "Zoek niet uitsluitend naar dagkoersen of publicaties in het jaar van P; onderzoek ook studies uit eerdere jaren";
- "Zoek de valutabegrippen ook samen in gepubliceerde capital market studies: risk-free rate en implied equity risk
  premium van brede indices in de gevraagde valuta" en "Markt en index van de bron moeten bij de gevraagde valuta
  horen". Damodarans landenpremie rust op de premie van een volwassen markt plus een landopslag, niet op een index in
  die valuta. De agent verkoos daarom een Deense marktstudie.

Niets laat een nieuwere publicatie voorgaan op een oudere, of het bronvoorbeeld op een eigen vondst.

## Gewenst gedrag

1. **De nieuwste publicatie gaat voor.** De drie zinnen over ouderdom en eerdere publicaties gaan weg. In de plaats
   komt: "Kies per begrip de nieuwste editie die uiterlijk op P verscheen, te beginnen bij het bronvoorbeeld; een
   oudere publicatie of een andere bron alleen als die geen waarde uiterlijk P geeft, en noem dan in de reden
   waarom."
2. **Valuta van de bron.** De twee zinnen over capital market studies en markt en index van de bron worden: "Bron
   en land horen bij de gevraagde valuta; het bronvoorbeeld voldoet daaraan."
3. **Wat Erwin daarna ziet:** bij een valuta zonder opgeslagen aandelenrisicopremie vult de marktimport de nieuwste
   editie van het bronvoorbeeld. Voor Novo (DKK) is dat Damodarans update van januari 2026 (rond 4,2%), of een
   nieuwere. Hij ziet die in Bedrijfsgegevens (peildatum en bron) en in de kapitaalkosten van de eerste analyse.

## Acceptatie

- `sh scripts/check.sh` slaagt, net als de integratietests die `sh scripts/verify-select.sh main` noemt.
- Er komt geen nieuwe test: het gaat om een prompttekst, en die is geen rekenregel of bronregel in code.

## Beschermde invarianten

- Publicatiedag uiterlijk P blijft de harde grens.
- EUR houdt zijn bronvoorbeeld (ValueTrust); rente en premie komen uit dezelfde editie.
- Bestaande snapshots en analyses geven dezelfde uitkomst bij herhalen.

## Buiten deze opdracht

- Een maximale ouderdom of een controle in code.
- Een opgeslagen oudere premie blijft staan, want de import vraagt alleen ontbrekende begrippen. De structurele
  route is een ververstermijn per marktbegrip; die volgt alleen als een proef een verouderde opgeslagen premie
  laat zien.
- De indexvergelijking (eigen bugfix `indexvergelijking-peildatum`).
- De Novo-marktimport na de release: die draait Claude Code daarna los, als waarneming.

## Reparatie

- **Oorzaak.** `vraag` moedigde het zoeken naar eerdere publicaties en lokale indexstudies aan. Daardoor kreeg
  de nieuwste bruikbare editie van het bronvoorbeeld geen voorrang.
- **Wijziging.** De prompt vraagt per begrip eerst om de nieuwste editie van het bronvoorbeeld die uiterlijk op P
  verscheen, met een reden bij uitwijken. De valuta-instructie volgt bron en land. Voor EUR vraagt de prompt
  expliciet om rente en premie uit dezelfde editie.
- **Verificatie.** De diff toont dat alleen de vaste prompttekst verandert. Ruff, de opmaakcontrole en mypy
  slaagden voor `marktgegevens.py`. De bestaande integratietest `test_import_bewijs_snapshot_en_eerste_analyse`
  dekt de importketen met een gesimuleerde zoeker. De keuze van de nieuwste editie zelf is een live-waarneming.
