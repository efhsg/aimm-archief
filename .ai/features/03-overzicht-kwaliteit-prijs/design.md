# Design Overzicht rond kwaliteit en prijs

**Ontwerp:** canvas ‘AIMM schermen’ (https://claude.ai/artifact/5gZoemjcD8w54wAckSPjqr), artboards
‘Overzicht: kwaliteit en prijs, met analyse – stap 1’ (`Overzicht-oordeel`) en ‘Overzicht: vóór de eerste
analyse – stap 1’ (`Overzicht-zonder-analyse`).
- Bij een verschil met het canvas wint dit bestand; de [spec](spec.md) wint van beide.
- Koers, omzet, bedrijfsresultaat, leases en dividend op de artboards komen van Ahold op aimm-dev (1 dec 2026).
  Oordelen, scenariowaarden, rendementen, K/W, vrije kasstroom en `[haken]` zijn voorbeelden.
- Stijl, tokens, badges, datums en getallen: [ui.md](../../../.claude/rules/ui.md). Begripsnamen via `conceptName`.

## Indeling

| Breedte | Volgorde |
|---|---|
| ≥ 820 px | Kop · analyseregel · Kwaliteit \| Prijs · Persoonlijke beslissing (volle breedte, twee grafieken naast elkaar) · links Dragende aannames en Overige kerncijfers, rechts Open punten en Volgmoment |
| < 820 px | Alles onder elkaar in dezelfde volgorde; grafieken in de Beslissingskaart onder elkaar |
| < 560 px | Drie kleine verloopgrafieken onder elkaar; Vergrendelen alleen als icoon met toegankelijke naam |

`scrollWidth` = `innerWidth` op 375 px. Alleen tabellen en tabbladen scrollen in hun eigen vak.

## Kop en analyseregel

| Element | Inhoud en bron |
|---|---|
| Kop | Naam; ISIN · ticker beurs · valuta · klasse (naam niet herhaald); rechts slotkoers en datum uit bedrijfsdata, zoals nu |
| Analyseregel | ‘Analyse {nummer} van {tijdstip}’ · ‘snapshot {peildatum}’ · ‘koers bij de analyse {P0} op {koersdatum}’; knoppen **Naar Analyse** en **Rapport openen** (bestaande route) |
| Nieuwer snapshot | Alleen als er een toegelaten snapshot na het runsnapshot is: ‘Nieuwer snapshot van {peildatum}; deze analyse rekent met {runpeildatum}.’ met link naar Analyse |

## Bron per toestand

| Toestand | Analysevelden | Jaarcijfers (verloop, overige kerncijfers) | Koers in de kop |
|---|---|---|---|
| Met analyse | analyse met het hoogste nummer | snapshot `snapshot_id` van die analyse | slotkoers uit bedrijfsdata, zoals nu |
| Vóór de eerste analyse | — | nieuwste snapshot | idem |
| Zonder snapshot | — | — (Inrichten zoals nu) | idem |

Dividend per aandeel komt uit bedrijfsdata, voor de boekjaren van dezelfde bron als de jaarcijfers.

## Kwaliteit van de onderneming

| Element | Inhoud en bron | Opmaak |
|---|---|---|
| Oordeel | Kop van `kwaliteitsoordeel` uit de nieuwste aanbeveling: eerste woord groot, de rest van de kop klein. Vrije kop (spec 3): de hele kop groot. Zonder aanbeveling: ‘Nog geen oordeel’; bij een lopende aanbevelingsopdracht haar statusregel | `--fs-6` semibold; rest `--fs-4` tekst 2 |
| Verloop | Drie kleine staafgrafieken: `netto_omzet`, `bedrijfsresultaat_ifrs`, `vrije_kasstroom_onderneming`, de vijf nieuwste boekjaren van het snapshot | zie Grafieken: klein verloop |
| Kans, Risico, Omzetblootstelling | Kop van `kans`, `risico` en, als aanwezig, `omzetblootstelling` | icoon + label tekst 2 + kop |
| Voet | ‘mln {valuta} · snapshot {peildatum}’; link ‘Onderbouwing in het rapport’ | |

## Prijs van het aandeel

Geen rendementseis, koopgrens of aanbeveling in deze kaart.

| Element | Inhoud en bron |
|---|---|
| Oordeel | `omgekeerde_toets.omzetgroei` groot (mono), met ‘omzetgroei per jaar vraagt de koers’ |
| Groei | Staven `omzetgroei_historie` (spec 2) per boekjaar, stippellijn op `omgekeerde_toets.omzetgroei`; legenda ‘gevraagd door de koers: {x} per jaar’ |
| Koers-winstverhouding | Punt per boekjaar uit `multiples.historie` (K/W), vlak `multiples.kw_band`, apart punt ‘nu’ uit `multiples.bij_p0`; legenda met de band |
| Voet | ‘Omgekeerde toets en multiples’; link ‘Onderbouwing in het rapport’ |

## Persoonlijke beslissing

| Element | Inhoud en bron |
|---|---|
| Oordeel | Gewogen `irr` groot met ‘gewogen rendement per jaar · jouw eis {q}’ |
| Vakjes | Horizon `h` · ‘Verlies bij {rol stresspad} scenario’ `stress.verlies_p0` · Aanbeveling `uitkomst` · Jouw keuze `keuze` of ‘nog niet vastgelegd’; primaire knop **Beslissing vastleggen** (bestaande route in Analyse) |
| Koopgrens per scenario | Per scenario (negatief, bescheiden tegenvaller, basis, positief) naam, `gewicht` en `koopgrens`; lijn koers P0, stippellijn gewogen `koopgrens` |
| Rendement per jaar | Rijen per scenario (`irr`), groep Gewogen (gewogen `irr`, `p_fcfe_toets.irr` als ‘zonder herwaardering’), groep Varianten (`gevoeligheden`: naam en `irr`, laagste eerst); nullijn en stippellijn eis `q` per rij |

## Overige kaarten

| Kaart | Inhoud en bron |
|---|---|
| Dragende aannames | 1–3 `dragende_aannames`: aanname en ‘omslag: {omslagvoorwaarde}’. Een oudere aanname als platte tekst staat als tekst, zonder omslagregel, zoals in Analyse. Voet ‘Anker, bereik en tegenbewijs per aanname’ met link naar Analyse |
| Open punten | Groep ‘Beslissend volgens de analyse’: `beslissende_lacunes` met badge. Groep ‘Open in Bevestiging’: de Te doen-punten zoals nu (badge, begrip met periode, knop naar het onderdeel; alleen het eerste punt primair). Lege groep vervalt; beide leeg: ‘Geen open punten.’ |
| Volgmoment | `volgmoment` uit de lees-API (spec 2, het model van het rapport): ‘{periode}-bericht · uiterlijk {volgdatum}’ (`formatDate`) en de drempel met richting en gevolg, bijvoorbeeld ‘koers op of onder {K(q)}: Kopen’. Ontbreekt een deel, dan zijn status en reden, zoals ‘geen boekjaarkalender’. De kaart staat er altijd bij een analyse |
| Overige kerncijfers | Twee nieuwste boekjaren, groepen per eenheid in de kop: EUR per aandeel (`wpa_verwaterd_underlying`, dividend per aandeel uit bedrijfsdata), mln aandelen (`aandelen_uitstaand`), mln {valuta} (`leasebetalingen`); link ‘Naar Snapshots’ |

## Vóór de eerste analyse

- Bovenaan: ‘Nog geen analyse. Het snapshot van {peildatum} is klaar.’ met primaire knop **Eerste analyse
  opstellen** ([Eerste analyse opstellen](../.archive/02-eerste-analyse-opstellen/spec.md): dezelfde POST, toelating en
  opdrachtstatus). Tijdens de opdracht haar statusregel ‘bezig’; bij ‘mislukt’ de reden en **Opnieuw opstellen**,
  zoals in Analyse. Zonder toegelaten snapshot de ontbrekende stap, zoals in Analyse.
- Kwaliteit: ‘Nog niet beoordeeld · hoe sterk en duurzaam is het bedrijf?’ met het verloop uit het snapshot.
- Prijs en Persoonlijke beslissing: ‘Nog niet beoordeeld’ en hun open vraag
  (‘welke groei vraagt de koers van {koers}?’, ‘haalt het aandeel jouw rendementseis?’).
- Open punten (alleen de Bevestigingsgroep) en Overige kerncijfers.
- Zonder snapshot blijft Inrichten zoals nu.

## Grafieken

Algemeen: staven vanaf nul, de nieuwste donker (`--text`), eerdere `--border-strong`; waarden in mono
`--fs-1`/`--fs-2`; een toegankelijke naam met alle getoonde waarden; tekst in vaste grootte (positionering in %).

| Grafiek | Schaal en regels |
|---|---|
| Klein verloop | 5 staven, hoogte naar de grootste absolute waarde in de reeks; negatief onder de lijn; label alleen bij de nieuwste waarde; jaarlabels eerste en laatste; hooguit 200 px breed |
| Groei | Ondergrens: min(0, laagste jaar, gevraagde groei), afgerond naar beneden op een heel procent. Bovengrens: de kleinste ronde waarde ≥ max(2 × de absolute gevraagde groei, gevraagde groei + 1 pp, 4%). Alleen een historisch jaar boven de bovengrens wordt afgekapt, met een breuk en zijn getal; legenda ‘staaf {jaar} afgekapt’ |
| K/W | As van ⌊min(band, jaren, nu)⌋ − 1 tot ⌈max(band, jaren, nu)⌉ + 1; band als vlak over de boekjaren; ‘nu’ in een eigen kolom achter een scheidingslijn, merkkleur, met label |
| Koopgrens per scenario | As in veelvouden van 5 rond min en max van de vier koopgrenzen, de gewogen koopgrens en P0; per rij label met gewicht links, waarde rechts, punt op de lijn; koers en gewogen koopgrens als verticale lijnen in elke rij; aslabels onder de laatste rij |
| Rendement per jaar | As van min(−10%, laagste staaf, q) tot max(20%, hoogste staaf, q), beide afgerond op 5 naar buiten; staaf vanaf de nullijn; eis als gestippelde lijn per rij; aslabels onder de laatste rij met ‘eis {q}’ |

Elke getekende referentielijn (gevraagde groei, koers, gewogen koopgrens, eis, K/W nu) valt binnen zijn as.
Ontbreekt een referentiewaarde, dan vervalt de lijn en noemt de legenda haar status en reden; de grafiek blijft.
Een maat met status zonder waarde staat als rij met haar status en reden, zonder staaf of punt.
