# Ketenproef over de proefset

**Status:** accepted
**Methode met bron:** geen rekenwerk. Testen met equivalentieklassen (ISTQB Foundation Level, black-box technieken):
één aandeel per eigenschap met een eigen codepad staat voor alle aandelen met die eigenschap. De klassen en aandelen
staan in [proefset.md](../../../../project/evaluaties/proefset.md).
**Doel:** in één proef zien welke aandelen van de proefset tot een betrouwbare analyse en een rapport komen, en waar
het per oorzaak misgaat. Elke oorzaak wordt daarna één generieke fix, in plaats van één fout per aandeel per
controleronde.
**Vereiste kwaliteit:** de [principes](../../../../CLAUDE.md#principes),
[codestandaard](../../../../.claude/rules/coding-standards.md) en [testing.md](../../../../.claude/rules/testing.md).
Hergebruik `verify-live-lib.sh` (project, log, opruimen, `--acceptatie`), de inricht- en importroute van
[verify-financials-buiten-modelvorm-live.sh](../../../../scripts/verify-financials-buiten-modelvorm-live.sh) en voor
AI-toegang, eerste analyse en rapport [verify-ahold-keten-live.sh](../../../../scripts/verify-ahold-keten-live.sh). Alleen
de API, zoals de UI haar gebruikt. Geen productcode, geen nieuw begrip, geen nieuwe bron.

## Resultaat

1. **De proefset als data.** `scripts/proefset.tsv` noemt per aandeel naam, EODHD-code en de uitdagingen (U1–U18)
   uit [proefset.md](../../../../project/evaluaties/proefset.md). Het script en de evaluatie lezen dezelfde lijst;
   proefset.md verwijst ernaar.
2. **`scripts/verify-proefset-live.sh [--alleen CODE,…] [--acceptatie]`** doorloopt per aandeel de route van de UI:
   - aandeel aanmaken uit `/securities/search` op de EODHD-code, rapportage-identiteit vaststellen;
   - EODHD (koersen, dividend, splitsingen, fundamentals), ESEF of SEC waar van toepassing, marktimport;
   - Rapportages zoeken (ophalen, uitlezen, cijfers lezen), Bevestiging en een snapshot op de dag van de proef;
   - eerste analyse door de agent en het rapport (`rapport.pdf`).

   Elke stap heeft een tijdslimiet. Een weigering, fout of tijdsoverschrijding beëindigt alleen dat aandeel; de proef
   gaat door met het volgende. Aandelen draaien naast elkaar waar de app dat toelaat. `--alleen` beperkt de set voor
   het bouwen.
3. **Het verslag `artifacts/proefset/<datum>/dekking.md`**, naast het log:
   - **Per aandeel één regel:** laatste bereikte stap; verplichte begrippen beschikbaar van het totaal uit
     `LEESBEHOEFTE` (`verplicht=True`, of nul buiten de modelvorm); ontbrekende verplichte begrippen; aantal
     afwijkingen tussen bronnen uit het snapshot; opening (datum en bron); status van de analyse; rapport ja of nee;
     duur.
   - **Dekking per analysedoel:** een tabel met de verplichte begrippen als rijen en de aandelen als kolommen. Elke
     cel noemt de leidende bron (ESEF, SEC, document, EODHD) en de status: beschikbaar, ontbreekt, of conflict. De
     rijen staan in twee blokken, zoals `LEESBEHOEFTE` ze indeelt: **kwaliteit** (de stromen van het laatste
     boekjaar) en **prijs** (de balans per jaareinde en `aandelen_uitstaand` en `slotkoers` op de peildatum).
   - **Conflicten:** per verplicht begrip met een conflict de leidende bron en waarde, de afwijkende bron en waarde
     en het verschil in procenten, uit de bestaande meldingen van het snapshot.
   - **Oorzaken:** groepeer weigeringen op melding zonder aandeelnamen, getallen en datums. Groepeer ontbrekende
     verplichte begrippen op begrip en melding, en conflicten op begrip en bronpaar. Toon elke oorzaak met de
     aandelen en hun uitdagingen uit proefset.tsv, meeste aandelen eerst.
4. **Wat Erwin daarna ziet:** één verslag met zeventien regels, per analysedoel welke bron elk verplicht begrip
   levert en hoe volledig en eenduidig dat is, en een lijst oorzaken op gewicht. Die lijst is de
   invoer voor de volgende fixes.

## Meetbare acceptatie

- `sh scripts/verify-proefset-live.sh --alleen AD.AS,NN.AS` eindigt met exit 0 en een dekking.md met twee regels.
  Voor Ahold klopt het aantal beschikbare verplichte begrippen exact met het snapshot van deze proef (noemer 21 uit
  `LEESBEHOEFTE`). NN Group meldt buiten de modelvorm met nul verplichte begrippen.
- Een aandeel met een onbekende EODHD-code geeft een regel met de stap "aanmaken" en de melding; de proef gaat door
  en eindigt met exit 0.
- `sh scripts/check.sh` slaagt (shellcheck en syntaxis van de nieuwe scripts).

## Beoordeelbare acceptatie

- Elk aandeel heeft een eindstand: klaar, of een stap met een melding. Geen regel zegt "onbekend" zonder reden.
- Twee aandelen met dezelfde oorzaak staan in één groep.
- Uit de dekkingstabel blijkt per aandeel of het prijsoordeel en het kwaliteitsoordeel op beschikbare en eenduidige
  verplichte begrippen rusten.
- De groepen zeggen genoeg om er zonder het log een fix op te schrijven.

## Beschermde invarianten

- Geen wijziging in `backend/` of `frontend/`.
- aimm-dev wordt niet aangeraakt; de proef draait in een wegwerpproject of in de acceptatieomgeving.
- Geen sleutel of token in `artifacts/` of het log.

## Acceptatietest eigenaar

De acceptatiestap voert na het opstarten van de omgeving de volledige live-proef hieronder uit.
Erwin opent `artifacts/proefset/<datum>/dekking.md`. Hij ziet per aandeel hoe ver het kwam en een lijst oorzaken op gewicht, en beoordeelt of elke
oorzaak duidelijk genoeg is voor één fix.

### Volledige live-proef na het opstarten

De acceptatiestap draait `sh scripts/verify-proefset-live.sh --acceptatie` buiten de opstart-hook en wacht tot alle
zeventien aandelen een eindstand hebben. De stap bewaart het gefilterde log van deze proef als
`artifacts/acceptatie/verify-proefset-live.log` en controleert het bijbehorende `artifacts/proefset/<datum>/dekking.md`.

## Aannames en risico's

- De proef ziet alleen wat de code meldt. Een model dat bij een sector misleidt zonder melding (U15, Realty Income),
  blijft onzichtbaar; dat toetst de controle van een analyse door de beleggingsexpert, niet deze proef.
- De leidende bron volgt de bronvolgorde (besluit D2). Is de leidende waarde fout en de afwijkende juist, dan
  toont de proef het conflict maar niet welke juist is.
- Duur: uit de [tweede breedteproef](../../../../project/evaluaties/breedteproef-2.md) 30–45 minuten per aandeel,
  vooral cijfers lezen. Sequentieel is dat negen tot twaalf uur; het log meldt de duur per aandeel.
- De uitkomst hangt af van live bronnen en de agent; twee proeven kunnen verschillen. Het verslag vergelijkt niet met
  een vorige proef.
- De codes in proefset.md zijn niet nagekeken; een verkeerde code wordt een regel met stap "aanmaken".

## Buiten deze opdracht

- **Optionele begrippen en tekstbegrippen** in de dekkingstabel: de rekenkern leest ze niet als voorwaarde, dus ze
  veranderen het oordeel niet; het snapshot toont ze al.
- **De fixes voor de oorzaken:** elk een eigen opdracht na het verslag.
- **Herhaling op een schema:** pas als het verslag na de fixes stabiel is.
- **Vergelijking tussen proeven** en een dashboard in de UI.
