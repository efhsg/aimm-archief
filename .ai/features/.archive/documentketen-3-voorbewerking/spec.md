# Documentketen 3 — voorbewerking

**Doel** — Een HTML-jaarverslag wordt uitgelezen als leesbare passages in plaats van tienduizenden snippers, zodat de
eerste analyse van ASML weer start, zonder dat keuzes of snapshots veranderen. Stap 3 van de
[documentketen](../../../../ARCHITECTURE.md#documentketen); 2a en 2b zorgen dat keuzes, waarden en citaten het opnieuw
uitlezen overleven.

**Vereiste kwaliteit** — De [principes](../../../../CLAUDE.md#principes) en [testing.md](../../../../.claude/rules/testing.md).
Alleen `html_text.py` en de bestaande uitlees- en cijferroute; PDF en platte tekst blijven gelijk.

**Aanleiding.** Het ASML 20-F 2025 maakt de analysevraag te groot voor Codex (1.174.634 tekens, limiet 1.048.576).
Voorbewerking verhielp dit op een [kopie van aimm-dev](../../../../project/evaluaties/documentketen.md#meting-6-december-kopie-van-aimm-dev).
Een eerdere poging (spec 49) liep vast op het verschuiven van posities; dat lossen 2a en 2b nu op.

## Resultaat

1. **Voorbewerking.** `html_passages` laat de inhoud van `ix:header` weg en voegt opeenvolgende tekstblokken samen tot
   passages van hooguit 3.000 tekens; een enkel langer blok blijft één passage. Het tekstblok direct boven een tabel blijft een eigen passage, zodat de
   tabelcontext van cijfers lezen gelijk blijft. Elke tabel wordt één passage met één rij per regel, cellen
   gescheiden door ` | `, ook een rij met één cel. Nieuwe extractorversie. *Erwin ziet in Documenten bij het
   20-F van ASML ongeveer 2.000 passages in plaats van 23.585.*
2. **Opnieuw uitlezen.** `aimm cijfers bijwerken` (na elke release op aimm-dev) leest HTML-documenten met een
   oudere extractorversie opnieuw uit via de bestaande uitleesroute, gevolgd door de cijferrun.
   *Erwin ziet dezelfde keuzes in Bevestiging, met links naar de nieuwe passages; een handmatige waarde van
   vóór 2b op HTML toont "citaat ontbreekt". Na het bijwerken start Erwin op aimm-dev de eerste ASML-analyse
   zonder melding over de omvang van de vraag.*

## Buiten deze opdracht

Kolomkoppen per cel, secties en leesvolgorde, PDF en platte tekst, de omvang van `aanbevelingspassages` (vervalt in
stap 4), de catalogusvragen over de twee ASML-verschillen uit de meting.

## Meetbare acceptatie

- Pure tests: `ix:header` valt weg; tekstblokken worden samengevoegd tot ≤ 3.000
  tekens (een enkel langer blok blijft heel) en het blok boven een tabel blijft apart; een tabel in duizendtallen onder proza met "million" wijst een
  voorstel in miljoenen af.
- Eén integratietest met testlezer. Bij alleen een hogere extractorversie herleest `aimm cijfers bijwerken` HTML
  eenmaal met de nieuwe versie en start daarna één cijferrun. Herhaling start niets. PDF blijft ongemoeid.
- `sh scripts/check.sh` slaagt, net als de integratietests die `sh scripts/verify-select.sh main` noemt.
- `verify-sec-user-agent-live.sh` leest `asml-20221231.htm` met de nieuwe versie uit: tussen 1.000 en 2.500
  passages en passage 1 begint niet met de XBRL-kop (`0000937966`).

## Beoordeelbare acceptatie

Een passage in Documenten leest als een alinea of een tabel, niet als losse woorden.

## Beschermde invarianten

- Keuzes en snapshots blijven gelijk; verschuivende posities volgen 2a en 2b. Een waarde verandert alleen als de
  cijferrun haar anders leest (meting: twee ASML-verschillen, beide catalogusvragen).
- Geen HTTP of LLM binnen een open transactie; opnieuw uitlezen gebruikt alleen de bewaarde bytes.

## Acceptatietest eigenaar

`sh scripts/verify-sec-user-agent-live.sh --acceptatie`. Erwin opent het ASML-document uit het log in Documenten en
leest passage 1 en een tabelpassage.
