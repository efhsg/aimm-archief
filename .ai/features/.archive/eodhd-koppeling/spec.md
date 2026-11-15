# EODHD-waarden koppelen aan boekjaren zonder EODHD-sleutel

**Doel:** EODHD-waarden tellen mee in Bevestiging voor boekjaren die via Inrichten zijn bevestigd,
zonder dat Erwin per boekjaar een EODHD-sleutel vastlegt. **Aanleiding:** bij "Ahold tot een
snapshot" telde op `aimm-dev` geen enkele van de 2.218 geïmporteerde EODHD-feiten mee. Een
EODHD-waarde koppelt alleen via de EODHD-sleutel van een kalenderperiode
(`backend/src/aimm/evidence/completeness.py:516-518`), en `confirm_fiscal_year` legt boekjaren
vast zonder sleutel (`backend/src/aimm/evidence/api.py:1876-1879`). EODHD zet perioden op
kalenderdatums (`2025-12-31`), het boekjaar van Ahold eindigt op `2025-12-28`
([canonieke validatie](../../../../project/aimm_canonical_validatie.md#boekjaren-en-verslagperioden)).
`scripts/verify-f2.9-live.sh` legt die koppeling nu met de hand vast (`--eodhd 2025-12-31` bij
einde `2025-12-28`).
**Sluit:** geen acceptatie-ID.
**Status:** opgesteld op 15 november 2026; na de specreview
(`artifacts/spec-review/eodhd-koppeling/review_1/`, ER-01 tot en met ER-03) herzien en dezelfde dag door Erwin goedgekeurd, met de
aanbevelingen bij de keuzes; daarmee ook toestemming voor de ene betaalde EODHD-request van
de live-proef.
**Cyclus:** [lus van PromptManager](../../../../.claude/rules/workflow.md#lus-van-promptmanager).

## Keuzes (goedgekeurd)

1. **Koppelen bij het lezen, op de einddatum.** Heeft een kalenderperiode geen EODHD-sleutel,
   dan koppelt de volledigheidscontrole haar aan de EODHD-sleutel van dezelfde soort die
   hooguit 7 dagen van haar einde ligt. Dat gebeurt alleen als precies één sleutel zo dichtbij
   ligt en die sleutel niet al expliciet bij een andere periode hoort; perioden van één soort
   overlappen niet, dus een sleutel ligt nooit dicht bij twee periode-einden. Een vastgelegde
   EODHD-sleutel gaat altijd voor. 7 dagen dekt boekjaren van 52 of 53 weken. Er komt niets bij
   in opslag, API of scherm, en de koppeling geldt meteen voor de boekjaren die al op `aimm-dev`
   staan. Alternatief: de sleutel bij het bevestigen voorstellen en opslaan; dat houdt de
   koppeling zichtbaar in de kalender, maar vraagt een API- en schermwijziging en een nieuwe
   bevestiging van elk bestaand boekjaar. Aanbeveling: koppelen bij het lezen.
2. **De live-proef is `scripts/verify-f2.9-live.sh`, met één regel minder.** Boekjaar 2024
   wordt daar voortaan vastgelegd zonder `--eodhd 2024-12-31`; 2025 houdt zijn expliciete
   sleutel. Alle bestaande verwachtingen van het script blijven gelijk, dus een groene run
   bewijst dat de afgeleide koppeling op echte data hetzelfde oplevert als de expliciete. Het
   script doet zoals altijd één betaalde EODHD-request; met het goedkeuren van deze spec geeft
   Erwin daarvoor toestemming. Alternatief: een nieuw live-script; dat kost dezelfde request
   plus een eigen wegwerpproject. Aanbeveling: het bestaande script.

## Resultaat

- De volledigheidscontrole in `completeness.py` koppelt EODHD-waarden aan kalenderperioden zonder
  EODHD-sleutel volgens keuze 1, voor boekjaren en kwartalen. Bevestiging, keuzes en snapshots
  lezen dezelfde koppeling, omdat ze dezelfde functie gebruiken.
- Een stand koppelt, net als nu, op het einde van de gekoppelde periode.
- De docstring van de volledigheidscontrole en van `FiscalPeriodInput.eodhd_key` beschrijven de
  regel.
- `scripts/verify-f2.9-live.sh` legt boekjaar 2024 vast zonder `--eodhd` (keuze 2).

## Meetbare acceptatie

1. Met boekjaar 2020 van 2019-12-30 tot en met 2021-01-03 zonder EODHD-sleutel en een
   EODHD-stroom op sleutel `2020-12-31` telt die waarde bij boekjaar 2020. Een EODHD-stand op
   sleutel `2025-12-31` telt bij boekjaar 2025 dat eindigt op 2025-12-28.
2. Een gelijke ESEF- en EODHD-waarde voor hetzelfde boekjaar zonder EODHD-sleutel geeft
   `bevestigd`; zonder ESEF-waarde geeft de EODHD-waarde `één bron`.
3. Een vastgelegde EODHD-sleutel gaat voor en blijft werken zoals nu: een sleutel die al
   expliciet bij een periode hoort, koppelt niet ook aan een andere, en een periode met een eigen
   sleutel krijgt geen tweede.
4. Voor een periode zonder EODHD-sleutel geldt: een sleutel die meer dan 7 dagen van haar einde
   ligt, koppelt niet; liggen twee sleutels binnen 7 dagen van haar einde, dan koppelt geen van
   beide.

## Beoordeelbare acceptatie

- Geen.

## Beschermde invarianten

- Een EODHD-waarde telt alleen bij een periode van dezelfde soort, en per soort hoort elke
  EODHD-sleutel bij hooguit één periode en elke periode bij hooguit één sleutel.
- Bronregel esef-leidend-1 blijft gelijk: EODHD is naast ESEF informatief, en één bron telt niet
  zonder keuze.
- Geen migratie, geen nieuwe dependency, geen wijziging van de API of de frontend.

## Acceptatietest eigenaar

1. Draai `sh scripts/verify-f2.9-live.sh` op de branchcode; `EODHD_API_KEY` komt uit de
   bestaande omgeving. Verwacht: exit 0, met boekjaar 2024 vastgelegd zonder `--eodhd`.

## Budget

Herstelrondes: 3

## Buiten deze opdracht

- De EODHD-sleutel opslaan of tonen in de kalender (keuze 1).
- Een EODHD-waarde zonder ESEF automatisch laten tellen; dat is een besluit over de bronregel.
- Nieuwe ESEF-mappings: `normalization.py` legt per niet-gemapt begrip de reden vast.
