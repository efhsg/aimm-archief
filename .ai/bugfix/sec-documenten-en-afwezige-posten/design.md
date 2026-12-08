# Design SEC-documenten en afwezige posten

Het [rapport](report.md) wint van dit bestand; [ui.md](../../../.claude/rules/ui.md) wint voor tokens, componenten
en tekst. Geen nieuw element.

## Documenten

De statusregel tijdens een zoekrun volgt de bron die nu werkt:

| Toestand | Tekst |
|---|---|
| een bron noemt nog kandidaten (`sec` of het model) | "Documenten ophalen… {tijd}" (was "{Provider} zoekt documenten… {tijd}") |
| kandidaten worden opgehaald | "Documenten ophalen: {n} van {m}" (zoals nu) |

Zo staat er tijdens de modelbeurt na de SEC-kandidaten geen volle balk "{n} van {n}". De bron van een document staat
al in de lezer ("Bron: www.sec.gov"); er komt geen bronkolom bij. Een bron die faalde, staat met haar reden onder de
zoekrun, zoals nu de reden van een mislukte zoekrun.

## Bevestiging

Een afwezige post (rapport, punt 3), ook betaalde rente buiten CFO onder US GAAP, is een gewone documentwaarde 0 met
vindplaats, en toont zoals elke documentwaarde. De bestaande afgeleide nul van een kwartaal blijft.
