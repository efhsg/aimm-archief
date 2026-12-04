# Design Bevestiging: waarop een begrip wacht

**Ontwerp:** dit bestand; de [spec](spec.md) wint. Stijl, tokens en badges: [ui.md](../../../.claude/rules/ui.md).
Geen artboard: de wijziging is één regel in een bestaande rij en één zin in het bestaande open blok.

## Wat de belegger hier wil

Zien waarom een begrip geen documentwaarde heeft, en met één klik naar het document of de pagina. Bevestiging zelf
verandert verder niet.

## Woorden

- Soort bij `ontbreekt` en `niet_gezocht`: "jaarverslag" (vereiste rijen zijn boekjaren).
- Soort bij de andere toestanden: de `source_type` van het document ("jaarverslag", "kwartaalbericht").
- Document: "{soort} {document_label}"; zonder periode is `document_label` de bestandsnaam, zonder soort ervoor.
- Oorzaak bij `ontbreekt`: `openCause` van Documenten op `candidate` (dezelfde woorden, ook bij `HTTP <n>`).
- Extractie bij `lezen`: de woorden van Documenten ("geen tekst", "extractie bezig", "uitlezen mislukt: {reden}").

## In de rij (`ConfirmationItem`)

In de Begripcel, onder begrip en jaar, een tweede regel `cell-sub` (tekst 2, `--fs-2`), alleen als `wait` gevuld is.

| `kind` | Korte regel |
|---|---|
| `ontbreekt` | "Wacht op jaarverslag {label}" |
| `afgewezen` | "Afgewezen in {document}" |
| `lezen` | "Wacht op cijfers uit {document}" |
| `geen_waarde` | "Geen waarde in {document}" |
| `niet_gezocht` | "Nog niet gezocht" |

Geen badge: de statusbadge blijft de enige status. Op een telefoon staat de regel onder het begrip.

## In het open blok (`RowFacts`)

Direct onder "**Aandacht nodig:** …" één zin met één link (een `a`, geen knop); Kiezen en Waarneming vastleggen
blijven waar ze staan.

| `kind` | Zin | Link |
|---|---|---|
| `ontbreekt` | "Wacht op jaarverslag {label}: {oorzaak}." | **Naar Documenten** (`#documenten`) |
| `afgewezen` | "Gevonden in {document}, p. {position}, maar afgewezen: {reason}." (zonder positie zonder ", p. …") | **Pagina {position} openen** (`readerHref`); zonder positie **Naar Documenten** |
| `lezen` | "{Document}: {cijfers lezen mislukt: {reason} \| cijfers worden gelezen \| nog niet gelezen \| extractie}." | **Naar Documenten** |
| `geen_waarde` | "{Document} gelezen op {read_at}; geen waarde voor dit begrip." | **Naar Documenten** |
| `niet_gezocht` | "Nog geen document voor {label} gezocht." | **Naar Documenten** |

Labels in mono; datum via `formatDateTime`.
