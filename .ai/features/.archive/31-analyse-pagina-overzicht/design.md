# Design Analyse-pagina

**Ontwerp:** het canvas ‘Aanbeveling en beslissing — herontwerp’
(https://claude.ai/artifact/VQJfFrg4cDuzpXMxhG7AUj), pagina ‘Analyse-pagina’ (artboards ‘Analyse · desktop’ en
‘Analyse · 375 px’) en pagina ‘Sectie aanbeveling’ (toestanden van *Advies* en de uitklap *These en tegenbewijs*).
- Bij een verschil met het canvas wint dit bestand; de [spec](spec.md) wint van beide; [ui.md](../../../../.claude/rules/ui.md)
  wint voor tokens, badges, knoppen en toestanden.
- De cijfers komen van de Ahold-run van 3 december 2026 en zijn voorbeelden.

## Volgorde

| # | Onderdeel | Standaard | Opent vanzelf bij |
|---|---|---|---|
| 1 | Antwoord (kaart ‘Analyse nr. {n}’) | open, niet inklapbaar | — |
| 2 | Advies | dicht | opdracht `bezig` of `mislukt` |
| 3 | Waarom en wanneer omslaan | dicht | — |
| 4 | Onderbouwing | dicht | kasbrug `afwijkend` (dan staat ook het blok Kasbrugtoets open) |
| 5 | Alle analyses | dicht | — |

## 1 · Antwoord

| Element | Inhoud en bron | Opmaak |
|---|---|---|
| Kop | ‘Analyse nr. {n}’; tijdstip · snapshot {peildatum}{, de nieuwste}{ · variant van nr. {ouder_nummer}} · bij een eerdere analyse ‘t.o.v. nr. {m}: {zone m} {irr m} → {zone} {irr}’, anders ‘eerste analyse’; {m} is de analyse met het hoogste nummer onder {n} | h2; regel 13 tekst 2; knoppen Nieuwe analyse en Rapport maken secundair |
| Melding | de bestaande melding over een nieuwer snapshot, ongewijzigd | bestaand |
| Oordeel | modelzonelabel, of status bij geen label, met de bestaande badges (q-toets, niet van toepassing) | 26 bold |
| Zin | de bestaande rendementszin, letterlijk (koers met koersdatum, ‘levert het aandeel gewogen …’, normen) | 16 |
| Geblokkeerd | bij een geblokkeerde modelzone het bestaande blok in plaats van zin, ladder en beslisvlak; **Nieuwe analyse** primair | bestaand |
| Omslagregel | eerste broncontrolepost met afstand: ‘Dichtst bij omslag: {post} {afstand} {richting} → {zone dan}’; zonder: ‘Geen bronpost verandert de zone binnen 50%’ | 14; label tekst 2 |
| Prijsladder | bestaande ladder (schaal en plaats door het scherm); in het vak van de modelzone ‘◆ model’, in het vak van het advies ‘● advies’ alleen bij KOPEN, HOUDEN of VERKOPEN; bij AFBOUWEN, ONVOLDOENDE BASIS of zonder advies geen stip | zones Kopen/Houden/Verkopen; koersstreep 3 px |
| Beslisvlak | ‘Jouw beslissing’ met de bestaande inhoud (keuze, reden en tijdstip, of ‘Nog niet vastgelegd.’; ‘Bij {advies}’ of ‘Zonder aanbeveling’), **Beslissing vastleggen** (primair, bestaand formulier) | rechterkolom 280 px, vlak elevated, rand subtle; op telefoon onder de ladder |
| Kerncijfers | twee regels: ‘{kasrendement_j1} kasrendement jaar 1, {kasbrug in woorden}’ en ‘{stress.verlies_p0} verlies in het stresspad’; ontbreekt het getal, dan ‘— {naam}: {eerste opgeslagen reden}’; bij `null` (oudere run) ‘— {naam}: niet berekend in deze versie’ | getal mono `--fs-5`; tekst 13 tekst 2 |

Kasbrug in woorden: `aansluitend` → ‘sluit aan op {boekjaar}’, `afwijkend` + `verklaard` → ‘wijkt af, verklaard’,
`afwijkend` + `onverklaard` → ‘wijkt af, niet verklaard’, `null` → ‘kasbrug niet berekend in deze versie’, anders
de eerste opgeslagen reden.

## 2–5 · Ingeklapte secties

Titelbalk: kop (16 semibold), daarachter de titelregel (13, tekst 2, kernwaarden in tekstkleur semibold) en een
pijltje rechts, dat bij open een kwartslag draait. Eén regel, afgekapt met ‘…’; op telefoon staat de titelregel
onder de kop. Klikdoel minstens 56 px hoog. Een sectie die vanzelf opent, toont haar statusbadge vooraan de titelregel.

| Sectie | Titelregel |
|---|---|
| Advies | ‘{uitkomst} · {gelijk aan / wijkt af van} de modelzone · {datum, tijd}’; zonder advies ‘nog geen advies’; bezig: badge *wordt opgesteld* ‘gestart {tijd} · tot het klaar is geldt {uitkomst} van {tijd}’, zonder eerder advies ‘gestart {tijd}’; mislukt: badge *mislukt* ‘{reden} · {tijd}’ |
| Waarom en wanneer omslaan | ‘Dichtst bij omslag: {post} {afstand} → {zone}’ · ‘je eis vraagt {gewogen_omslagmultiple} {gewogen_multiplemaat}’, met ‘, eigen band tot {ev_band.hoog}’ alleen als de maat EV/EBITDA is en de band een bovengrens heeft · ‘omslag-kₑ {omslag_k_e} tegen kₑ {eigenvermogenskosten}’; een deel zonder waarde vervalt |
| Onderbouwing | ‘{n} scenario's · {n} voorbehouden · kasbrug {in woorden}’; bij `afwijkend` vooraan badge *kasbrug wijkt af* (`badge-warn`) |
| Alle analyses | ‘{n} analyses · deze is de nieuwste’ of ‘· nr. {m} is nieuwer’ |

## Inhoud van de secties

- **Advies** (pagina ‘Sectie aanbeveling’, artboards 1–5): these afgekapt op 2 regels; tijdlijn met adviezen (stip),
  beslissingen (vierkant, ‘bij advies {tijd}’), lopende opdracht (gestippelde stip) en mislukte poging (kruis);
  **Opnieuw opstellen** secundair, uitgeschakeld met label ‘Wordt opgesteld…’ bij `bezig`, ‘Opnieuw proberen’ na
  `mislukt`. *These en tegenbewijs*: versiekeuze, these, tabel Aanname · Anker en bereik · Tegenbewijs · Slaat om als
  (cellen 3 regels, per rij **Volledig**), kwaliteit/kans/risico als drie vakken, tegenbewijs 4 regels met
  **Volledige tekst**.
- *These en tegenbewijs*: een oudere aanname die alleen tekst is, staat als lijstregel onder de tabel; de overige
  bestaande onderbouwingsvelden (omzetblootstelling, deeloordelen, afwijking) staan ongewijzigd onder de vakken.
- **Waarom en wanneer omslaan**: rendementsbalk van de laagste tot de hoogste waarde onder scenario-IRR's, houdgrens
  en eis, met zones bij houdgrens en eis, stippen per scenario met oppervlak naar gewicht en label
  ‘{rol} {gewicht} · {irr}’, ruit voor gewogen; een scenario zonder IRR staat alleen als label ‘{rol} ontbreekt’.
  Vier vakken (kop, getal mono `--fs-5`, één regel), elk met de opgeslagen waarde en zonder verschil dat het scherm
  uitrekent (het canvas toont ‘0,15 pp’ en mini-assen; hier geldt ‘omslag-kₑ 7,71% tegen kₑ 7,56%’ zonder as);
  `omslaggewicht` in procentpunten zoals opgeslagen, of zijn tekst (‘geen omslag’). Daaronder de bestaande
  broncontroletabel, ongewijzigd.
- **Onderbouwing**: geneste uitklappen Kasbrugtoets (boekjaar, gerealiseerd, basis J1, rijen en redenen; open bij
  `afwijkend`), Scenario's, Afwijkingen van de basislijn, Voorbehouden (elk één keer) en Meer gegevens; het
  bestaande **Verwijderen** (gedeeld met Snapshots) apart onderaan, niet gevuld.
- **Meer gegevens** bevat alle overige bestaande onderdelen, ongewijzigd: Herbeoordeling en Effect van de variant,
  Gevoeligheden, Historische multiples, Marktinvoer, Stress en toetsen, Omgekeerde toets, Netto
  uitkeringsrendement en Wat moet waar zijn?. Niets vervalt.

## Breedte

- **1280:** kolom maximaal 1040 px; antwoord in twee kolommen (inhoud · beslisvlak 280); omslagvakken 4 naast elkaar.
- **375:** één kolom; volgorde oordeel, zin, omslagregel, ladder, beslisvlak, kerncijfers, Nieuwe analyse en Rapport
  maken naast elkaar; het antwoordblok tot en met de beslisknop past binnen 812 px.
