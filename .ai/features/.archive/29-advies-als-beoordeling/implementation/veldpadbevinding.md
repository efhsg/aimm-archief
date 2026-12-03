# Afzonderlijke bevinding — onbereikbaar veldpad bij de eerste poging

## Terugkeer gemeld bij proef #5101

De huidige herstelopdracht meldt dat de veldpadfout is teruggekeerd. De exacte fouttekst
en het oorspronkelijke wijzigingsobject zijn niet aangeleverd. Dit is als terugkeer
vastgelegd op grond van die opdracht; het specifieke onbereikbare pad is onbekend.

De in deze stap gelezen laatste opdracht `2b9190d6-248b-4c58-90d5-a95504b968a0`
staat op `gereed`, met reden `null`, gestart op 3 december 2026 om 05:08:18 UTC.
Zij verwijst naar run `9bd6bcd1-de5c-413e-af89-f459247d2fe0`, met opgeslagen advies.
Leescommando: `docker compose exec -T api python -`, exitstatus 0; bewijs:
`artifacts/29-advies-als-beoordeling/resultaat4/opgeslagen-advies.json`.
De opslag vervangt de eerdere opdracht per aandeel; de eerdere fouttekst is uit deze
laatste rij niet te reconstrueren. De geslaagde eindstand ontkent de gemelde terugkeer niet.

Er is in deze bouwstap geen nieuwe eerste-analysebeurt gestart en de fout is niet
hersteld. Bij de volgende proef moet de fouttekst vóór **Opnieuw opstellen** afzonderlijk
worden vastgelegd, met het exacte veldpad. Of zij op de nieuwe versie opnieuw terugkomt
blijft onbekend. Beoordeel daarna het advies en rapport uit de geslaagde poging.

## Eerder vastgelegde context

De herstelopdracht meldt een onbereikbaar veldpad bij de eerste poging van Ahold-proef
#5083. De exacte fouttekst en het opgegeven wijzigingsobject zijn niet meegeleverd.
De geraadpleegde API-logs van deze worktree bevatten geen veldpadmelding; zij geven
alleen HTTP-statussen voor het opvragen van de eerste-analyseopdracht.

## Codepad en grens

`eerste_analyse_herstel.pas_toe` zoekt elk wijzigingspad via `_doel` in de bestaande
aannamevorm en het geleverde basisobject. Bij een niet gevonden of niet bereikbare
bestemming volgt `ValueError("<pad>: onbekend of niet bereikbaar veldpad; basis ongewijzigd")`.
De wijziging wordt op een kopie toegepast, zodat een mislukte toepassing de basis niet
wijzigt. De herstelvorm gebruikt scenariorollen en jaarindices en ontvouwt waarde/reden;
een `.waarde`-segment hoort niet in zo'n veldpad.

Dit verklaart het mechanisme van deze foutcategorie. Zonder het oorspronkelijke pad
en basisobject is niet vast te stellen welke bestemming bij de eerste poging ontbrak.
Er wordt daarom geen specifieke oorzaak, zoals een onjuist jaar of `.waarde`-segment,
aan die poging toegeschreven. De eerste-analysecode is in deze stap niet gewijzigd.

## Gevonden vervolgstand

De laatste opgeslagen opdracht `cbb52ea1-0605-44ce-adc7-ba8d0e44ffa3` staat op `gereed`,
met reden `null`, gestart op 3 december 2026 om 04:43:50 UTC. Zij verwijst naar run
`c194da5c-e436-48c0-a4a2-70f696814f32` en heeft een opgeslagen advies.
Leescommando: `docker compose exec -T api python -`, exitstatus 0; log
`artifacts/29-advies-als-beoordeling/advies-herstel/eersteanalyse-stand.json`.

De opdrachtopslag houdt per aandeel één rij bij en vervangt de vorige start en reden.
Deze geslaagde eindstand bewijst daarom niet dat een veldpadfout tijdens tussenliggende
beurten achterwege bleef.

## Herproef

In deze bouwstap is geen herproef uitgevoerd. Of de fout op de herstelversie terugkomt
is **onbekend**. Noteer bij de volgende Ahold-proef expliciet **ja** of **nee**. Bewaar bij
**ja** het exacte veldpad, de fouttekst en of het de eerste levering of een herstelwijziging
betrof. Houd deze bevinding gescheiden van de inhoud van de adviesvraag.
