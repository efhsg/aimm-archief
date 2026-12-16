# Inrichten tot en met de eerste analyse

**Status:** accepted

**Doel** — Wie een aandeel toevoegt, komt zonder omweg bij de eerste analyse. Vóór de start ziet de
belegger waarop het kwaliteits- en prijsoordeel rust, en wanneer AIMM waarschijnlijk geen oordeel geeft.

**Vereiste kwaliteit** — De [architectuur en principes](../../../CLAUDE.md), [ui.md](../../../.claude/rules/ui.md)
en [testen](../../../.claude/rules/testing.md). Geen nieuwe rekenregel, bron, tabel of wachtstap: hergebruik de
import, de zoekrun, het snapshot, `HorizonChoice`, `FirstAnalysisNorms` en de start van de eerste analyse.
Ontwerp: [design.md](design.md).

**Aanleiding** (Ahold). Inrichten bood tijdens de import al een snapshot aan zonder oude marktwaarden te melden.

## Resultaat

1. **Drie stappen.** Onderneming herkennen, Bedrijfsdata importeren, Eerste analyse opstellen. Waarden bevestigen
   is geen stap meer: een benodigde waarde die ontbreekt, meldt stap 2.
2. **Marktgegevens horen bij stap 2.** De stap is pas afgerond als ook die taak een uitkomst heeft. Mislukt een
   onderdeel of ontbreekt een waarde, dan staat herstel voorop en blijft verdergaan mogelijk. Bij een ontbrekende
   waarde die een document kan leveren, start één knop de bestaande zoekrun.
3. **Grondslag vóór de start.** Stap 3 toont het laatste kwartaal en volgens de snapshotselectie rente,
   risicopremie en sectorbèta, elk met datum en bron. Stap 3 toont "ontbreekt" bij lege vakken. Is een
   marktwaarde ouder dan haar grens, dan staat dat erbij volgens `market_warnings`, ook als zij net is opgehaald.
4. **Eerlijk over het oordeel.** Stap 3 meldt ontbrekende verplichte gegevens, verouderde openingscijfers
   en bedrijven buiten de modelvorm. De bevestiging meldt veroudering volgens
   `readiness_for_selection` via `ConfirmationOverview.stale`. Zonder P0 in de rekenvaluta toont stap 3
   de bestaande weigeringsreden en meldt dat de analyse vóór de eerste AI-beurt stopt.
5. **Eén handeling.** De belegger kiest de horizon, ziet zijn normen en start. Via beide bestaande routes maakt
   het scherm het snapshot van vandaag en start daarop de eerste analyse. Lukt alleen het snapshot, dan
   neemt de bestaande kaart voor de eerste analyse het over. Alleen een snapshot maken blijft mogelijk.
6. **Rust.** Zolang een stap van Inrichten loopt of nog moet komen, tonen de tabbladen geen teller voor wat die
   stap nog regelt; dezelfde regel als Te doen. De koerskaart toont de legenda van de analyse pas als er een is.

## Meetbare acceptatie

- `sh scripts/check.sh main` slaagt, met de tests die `sh scripts/verify-select.sh main` noemt.
- Een backendproef toont dat de bevestiging verouderde openingscijfers meldt met dezelfde tekst als het snapshot
  dat daaruit ontstaat, en bij actuele cijfers niets.
- Verschilt de rente tussen P0-handelsdag en peildatum, dan toont stap 3 per marktwaarde exact dezelfde
  waarde, datum en bron als het gemaakte snapshot.
- `sh scripts/verify-invoerbehoud.sh` slaagt met de drie stappen: stap 3 begint pas na de uitkomst van de
  marktgegevens. Per start één snapshotverzoek, dan één analyseverzoek. De analyse gebruikt die snapshot-ID.

## Beoordeelbare acceptatie

De toestanden uit design.md zijn zonder kleur begrijpelijk en zeggen wie aan zet is. Op 375 en 1280 px, licht en
donker, scrolt de pagina niet horizontaal. `ui.md` en de README beschrijven de nieuwe staptitels en route.

## Beschermde invarianten

- Geen stap start zelf een andere: alleen de klik van de belegger voert snapshot en analyse na elkaar uit.
- Een mislukt of ontbrekend onderdeel houdt de belegger niet tegen; AIMM verzint geen waarde.
- Het kiezen van de notering, de keuze van de onderneming, de import zelf en de rekenregels blijven gelijk.
- Na het eerste snapshot verandert het overzicht niet.

## Buiten deze opdracht

Importeren terwijl de pagina dicht is. Dat een verouderde nieuwste editie geen mislukte import meer is, regelt
bugfix `marktimport-nieuwste-editie-verouderd`.

## Acceptatietest eigenaar

**Vóór akkoord, in de acceptatieomgeving.** Die heeft geen AI-login, dus de marktgegevens mislukken daar. Erwin voegt
een Europees niet-financieel aandeel toe. Hij ziet drie stappen, leest bij stap 2 dat de marktgegevens mislukten en
opent met **Toch verder** stap 3, waar rente, risicopremie en bèta "ontbreekt" tonen. Daarna voegt hij een bank toe
en leest vóór de start dat AIMM die niet betrouwbaar kan waarderen. De proef start geen analyse.

**Na de release, op `aimm-dev`.** Erwin voegt een aandeel toe, herkent de datum en bron van rente, risicopremie en
bèta, en start met één klik de eerste analyse. Deze stap hoort niet bij de proef vóór akkoord.
