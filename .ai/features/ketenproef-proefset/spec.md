# Ketenproef over de proefset

**Status:** open
**Methode met bron:** geen rekenwerk. Testen met equivalentieklassen (ISTQB Foundation Level, black-box technieken):
één aandeel per eigenschap met een eigen codepad staat voor alle aandelen met die eigenschap. De klassen en aandelen
staan in [proefset.md](../../../project/evaluaties/proefset.md).
**Doel:** in één proef zien welke aandelen van de proefset tot een betrouwbare analyse en een rapport komen, en waar
het per oorzaak misgaat. Elke oorzaak wordt daarna één generieke fix, in plaats van één fout per aandeel per
controleronde.
**Vereiste kwaliteit:** de [principes](../../../CLAUDE.md#principes),
[codestandaard](../../../.claude/rules/coding-standards.md) en [testing.md](../../../.claude/rules/testing.md).
Hergebruik `verify-live-lib.sh` (project, log, opruimen, `--acceptatie`), de inricht- en importroute van
[verify-financials-buiten-modelvorm-live.sh](../../../scripts/verify-financials-buiten-modelvorm-live.sh) en voor
AI-toegang, eerste analyse en rapport [verify-ahold-keten-live.sh](../../../scripts/verify-ahold-keten-live.sh). Alleen
de API, zoals de UI haar gebruikt. Geen productcode, geen nieuw begrip, geen nieuwe bron.

## Resultaat

1. **De proefset als data.** `scripts/proefset.tsv` noemt per aandeel naam, EODHD-code en de uitdagingen (U1–U18)
   uit [proefset.md](../../../project/evaluaties/proefset.md). Het script en de evaluatie lezen dezelfde lijst;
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
   - **Oorzaken:** elke weigering en elk ontbrekend verplicht begrip, gegroepeerd op de meldingstekst zonder namen,
     getallen en datums. Per groep: de melding, de geraakte aandelen en hun uitdagingen uit proefset.tsv. Bovenaan
     de groep die de meeste aandelen raakt.
4. **Wat Erwin daarna ziet:** één verslag met zeventien regels en een lijst oorzaken op gewicht. Die lijst is de
   invoer voor de volgende fixes.

## Meetbare acceptatie

- `sh scripts/verify-proefset-live.sh --alleen AD.AS,NN.AS` eindigt met exit 0 en een dekking.md met twee regels.
  Ahold heeft 21 van 21 verplichte begrippen (vindplaats: snapshot `488617d2` op aimm-dev, 8 december 2026; tolerantie
  geen). NN Group meldt buiten de modelvorm met nul verplichte begrippen.
- Een aandeel met een onbekende EODHD-code geeft een regel met de stap "aanmaken" en de melding; de proef gaat door
  en eindigt met exit 0.
- `sh scripts/check.sh` slaagt (shellcheck en syntaxis van de nieuwe scripts).

## Beoordeelbare acceptatie

- Elk aandeel heeft een eindstand: klaar, of een stap met een melding. Geen regel zegt "onbekend" zonder reden.
- Twee aandelen met dezelfde oorzaak staan in één groep.
- De groepen zeggen genoeg om er zonder het log een fix op te schrijven.

## Beschermde invarianten

- Geen wijziging in `backend/` of `frontend/`.
- aimm-dev wordt niet aangeraakt; de proef draait in een wegwerpproject of in de acceptatieomgeving.
- Geen sleutel of token in `artifacts/` of het log.

## Acceptatietest eigenaar

`sh scripts/verify-proefset-live.sh --acceptatie` doorloopt de zeventien aandelen en schrijft
`artifacts/acceptatie/verify-proefset-live.log` en `artifacts/proefset/<datum>/dekking.md`.
Erwin opent dekking.md. Hij ziet per aandeel hoe ver het kwam en een lijst oorzaken op gewicht, en beoordeelt of elke
oorzaak duidelijk genoeg is voor één fix.

## Aannames en risico's

- Duur: uit de [tweede breedteproef](../../../project/evaluaties/breedteproef-2.md) 30–45 minuten per aandeel,
  vooral cijfers lezen. Sequentieel is dat negen tot twaalf uur; het log meldt de duur per aandeel.
- De uitkomst hangt af van live bronnen en de agent; twee proeven kunnen verschillen. Het verslag vergelijkt niet met
  een vorige proef.
- De codes in proefset.md zijn niet nagekeken; een verkeerde code wordt een regel met stap "aanmaken".

## Buiten deze opdracht

- **De fixes voor de oorzaken:** elk een eigen opdracht na het verslag.
- **Herhaling op een schema:** pas als het verslag na de fixes stabiel is.
- **Vergelijking tussen proeven** en een dashboard in de UI.
