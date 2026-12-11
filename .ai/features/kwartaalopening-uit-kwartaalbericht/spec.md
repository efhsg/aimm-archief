# Kwartaalopening uit het kwartaalbericht

**Doel** — Een analyse opent op het laatste afgesloten kwartaal. Openingsposten uit het kwartaalbericht in het dossier
vullen de EODHD-balans aan, met citaat. Zo sluiten opening, aandelen, koers en TTM-omzet in tijd op elkaar aan.

**Vereiste kwaliteit** — De [principes](../../../CLAUDE.md#principes) en [testing.md](../../../.claude/rules/testing.md).
Verzamelen vóór het snapshot ([documentketen](../../../ARCHITECTURE.md#documentketen)); de bestaande cijferrun met haar
extra vraag ([automatisch nalezen](../.archive/automatisch-nalezen/spec.md)) en het bestaande kwartaallabel dat een
document al mag dragen voor TTM-stromen (`record_observation`, `evidence/api.py:2652`).

**Aanleiding.** ASML, analyse 11 december 2026: de opening valt op 31 december 2025, de aandelen op 30 september 2026
en de koers op 10 december 2026. De EODHD-kwartaalbalans van 30 september 2026 mist `accountsPayable` (ook die van 30
juni). De opening neemt de vijf posten alleen samen (`evidence/completeness.py:1596`): ‘de EODHD-kwartaalbalans van
2026-09-30 is niet bruikbaar (schulden_aan_leveranciers ontbreekt)’. Zonder kwartaalopening is er ook geen TTM-omzet
(`op_kwartaalopening`, `analytics/basislijn.py:162`), hoewel EODHD de kwartaalomzet 2026 levert. Het dossier bevat de
ASML Financial Statements US GAAP Q3 2026 met de balans per 27 september 2026 (passage 5). De leesbare tekst daarvan
noemt kas, maar schulden aan leveranciers alleen samengevat in ‘Current liabilities’. EODHD geeft voor dat
kwartaal kas €8,03 mrd tegen €12,92 mrd in de huidige opening.

## Resultaat

1. **Ontbrekende posten vragen.** Levert de EODHD-kwartaalbalans van het laatste afgesloten kwartaal vóór de peildatum
   één tot vier geldige openingsposten, dan vraagt de cijferrun de ontbrekende posten per kwartaaleinde aan de
   kwartaalberichten die dat kwartaal beslaan, met dezelfde periodekoppeling en hetzelfde kwartaallabel als bij TTM-stromen.
   *Na toevoegen of opnieuw lezen staan de gevonden posten met documentwaarde en citaat in Bevestiging.*
2. **Opening aanvullen.** Voor die ontbrekende posten telt de documentwaarde met bron `document` als het kwartaaleinde
   hooguit 31 dagen van de EODHD-balansdatum ligt (zoals `Q4_MARGE`). Met alle vijf posten opent de analyse op de
   EODHD-balansdatum. TTM volgt die datum en levering. *Noemt het kwartaalbericht de ontbrekende posten, dan opent een
   nieuw snapshot op het kwartaaleinde en toont de analyse de TTM-omzet en kas, schuld en werkkapitaal van dat kwartaal.
   Het ASML-bericht Q3 2026 noemt geen schulden aan leveranciers; dat snapshot blijft op 31 december 2025 openen.*

## Buiten deze opdracht

Een kwartaal zonder geldige EODHD-openingspost, kortlopende beleggingen (optioneel, zoals nu), zoeken naar een
ontbrekend kwartaalbericht, de kasbrug.

## Meetbare acceptatie

- Per regel één normaal en één faalgeval. Bij ontbrekende liquide middelen en schulden aan leveranciers vraagt de cijferrun
  beide aan het bijbehorende kwartaalbericht en toont het snapshot TTM-omzet uit EODHD.
  Zonder geldige EODHD-openingspost blijft de opening op het boekjaareinde. Een volledig kwartaal vraagt niets extra.
  Een documentwaarde binnen 31 dagen vult de opening aan, een van een ander kwartaal niet.
- Een snapshot met een volledige EODHD-kwartaalbalans blijft gelijk.
- `sh scripts/check.sh` slaagt, net als de integratietests die `sh scripts/verify-select.sh main` noemt.
- De eigen [ASML-proef](#acceptatietest-eigenaar) importeert EODHD-fundamentals. Levert EODHD `accountsPayable` per
  2026-09-30, dan stopt de proef en logt de bronafwijking. Anders voegt ze via de URL-route de ASML Financial Statements
  US GAAP Q3 2026 (EX-99.3) toe en laat de cijferrun het lezen. Het log meldt de vraag van de cijferrun naar schulden aan
  leveranciers per kwartaaleinde en per vraag het antwoord van de lezer (aantal voorstellen en reden). Vindt de lezer
  geen documentwaarde, dan maakt de proef een snapshot dat op 2025-12-31 blijft openen en logt ze de bronbeperking.
  Vindt ze er wel een, dan meldt het log de documentwaarde met citaat, de opening op 2026-09-30 en een TTM-omzet.

## Beoordeelbare acceptatie

Bij ASML ziet Erwin in het log dat de cijferrun de ontbrekende post per kwartaaleinde vroeg en wat het kwartaalbericht
daarop gaf.

## Beschermde invarianten

- Bestaande snapshots en runs blijven gelijk; een volledige EODHD-kwartaalbalans werkt zoals nu.
- Geen HTTP of LLM binnen een open transactie.

## Acceptatietest eigenaar

`sh scripts/verify-kwartaalopening-uit-kwartaalbericht-live.sh --acceptatie`. Bij succes ziet Erwin in het log de vraag
naar schulden aan leveranciers per 30 september 2026 en het antwoord van de lezer. Het ASML-snapshot uit het log opent op
31 december 2025 zolang het kwartaalbericht die post niet noemt.
