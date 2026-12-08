# Design SEC-documenten en afwezige posten

Het [rapport](report.md) wint van dit bestand; [ui.md](../../../../.claude/rules/ui.md) wint voor tokens, componenten
en tekst. Geen nieuw element, alleen twee teksten.

## Documenten

De zoekrun noemt haar bron zoals nu de provider:

| Toestand | Tekst |
|---|---|
| bezig, bron `sec` | "SEC EDGAR zoekt documenten… {verstreken tijd}" |
| bezig, model | "{Provider} zoekt documenten… {verstreken tijd}" (zoals nu) |

Een kandidaat, een overgeslagen adres en "Documenten ophalen: {n} van {m}" tonen zoals nu.

## Bevestiging

- Een afwezige post (rapport, punt 2) is een gewone documentwaarde 0 met vindplaats, en toont zoals elke
  documentwaarde.
- De rente onder US GAAP (punt 3) is een afgeleide regel en toont zoals de bestaande afgeleide waarde, met de reden
  als toelichting: "0 USD — US GAAP: betaalde rente zit in de operationele kasstroom".

De bestaande afgeleide nul van een kwartaal ("0 — niet gemeld; volgt uit het jaar en de andere kwartalen") blijft.
