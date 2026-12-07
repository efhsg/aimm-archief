# Design boekjaren uit EODHD

Bij een verschil wint de [spec](spec.md); [ui.md](../../../../.claude/rules/ui.md) wint voor tokens, componenten en
tekst.

Eén tekstwijziging, geen nieuw element: de boekjarenregel bovenaan **Bevestiging** noemt de bron van de getoonde
boekjaren, zoals de API die levert, in plaats van altijd "uit ESEF".

| Boekjaren | Tekst |
|---|---|
| alleen uit ESEF | "Boekjaren 2020–2024 uit ESEF" (zoals nu) |
| uit ESEF en EODHD | "Boekjaren 2020–2025 uit ESEF en EODHD" |
| alleen uit EODHD | "Boekjaren 2016–2025 uit EODHD" |
| één boekjaar | "Boekjaar 2025 uit EODHD" |
| geen | "Geen boekjaren" |

De jaartallen zijn voorbeelden; de regel toont het oudste en het nieuwste label, zoals nu. Dezelfde opmaak, plaats en
klasse als de huidige regel; geen badge, want de bron is gewone tekst (ui.md, Badges). De regel onder het snapshot
("Rekenvaluta … · boekjaar … · EODHD") verandert niet van vorm; alleen de bron kan nu EODHD zijn.
