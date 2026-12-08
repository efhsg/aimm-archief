# ESEF: jaarverslagen selecteren, geen kwartaalberichten

**Status:** open
**Doel:** de kwaliteitsanalyse krijgt vijf boekjaren uit ESEF, ook bij een onderneming die tussentijdse rapportages in
ESEF deponeert. Nu krijgt zo'n onderneming maar één jaarverslag en drie boekjaren, en blijft het snapshot onvolledig.
**Vereiste kwaliteit:** de [principes](../../../CLAUDE.md#principes); KISS. Eén regel in de bestaande selectie
(`select_reports` in `backend/src/aimm/evidence/api.py`); geen nieuwe bron, geen nieuwe opslag. Elk aandeel;
Novo Nordisk B (`DK0062498333`, LEI `549300DAQ1CVT6CXN342`) is proefgeval.
**Vastgelegd:** 8 december 2026, na de live-test van Novo op aimm-dev (besluit Erwin: "Bugfixrapport schrijven voor de
ESEF-selectie"). Specreview 293 review_1
verwerkt (F1 optie a, F2–F6).

## Symptoom

Novo op aimm-dev: Bevestiging meldt "boekjaren uit ESEF of EODHD: 3 afgesloten boekjaarperioden vóór 2026-12-08,
nodig 5"; het snapshot is onvolledig. AIMM haalde de ESEF-rapportages met periode-einde 2025-09-30, 2025-12-31,
2026-03-31, 2026-06-30 en 2026-09-30: vier kwartaalberichten en één jaarverslag (24266, met 2023–2025).

## Oorzaak

`select_reports` neemt per periode-einde de nieuwste rapportage en houdt de laatste vijf periode-eindes over, alsof
elk periode-einde een boekjaar is. Het register noemt alleen het periode-einde, niet of het een jaarverslag is. Bij een
onderneming met tussentijdse ESEF-rapportages zijn de vijf nieuwste periode-eindes dus vooral kwartalen. De
boekjaarafleiding zelf is juist: zij telt alleen jaarstromen van 364 tot 371 dagen.

## Gewenst gedrag

1. **Alleen jaarverslagen.** `select_reports` kiest per boekjaar het jaarverslag: een rapportage waarvan het
   periode-einde binnen 7 dagen van het boekjaareinde valt, ook over de jaargrens (52/53 weken). Het boekjaareinde (maand en dag) volgt uit wat Evidence
   al heeft: de jaarsleutels van de EODHD-fundamentals, of de jaarstromen uit eerder gelezen ESEF-rapportages. Een
   tussentijdse rapportage wordt niet geselecteerd. Kent AIMM geen boekjaareinde, dan blijft de huidige selectie.
   Dezelfde regel geldt waar Evidence de actuele selectie leest (`Evidence.reports` en de importpogingen voor
   Activiteit), zodat een eerder geïmporteerd kwartaalbericht niet meer meetelt in snapshot en Activiteit.
2. **Vijf boekjaren.** De selectie bevat de jaarverslagen van de laatste vijf afgesloten boekjaren binnen het
   bestaande zoekvenster (`report_window`).
3. **Wat Erwin daarna ziet:** na de release kiest hij bij Novo Nordisk B **Bedrijfsdata importeren**. Bevestiging
   toont ten minste vijf afgesloten boekjaren uit ESEF, waaronder 2021–2025, zonder de melding "3 afgesloten
   boekjaarperioden … nodig 5". Activiteit toont alleen ESEF-rapportages met een jaareinde.

## Acceptatie

- `backend/tests/test_boekjaren.py`: een lijst met kwartaalberichten en jaarverslagen, waarvan één jaarverslag op
  1 januari eindigt, en een bekend boekjaareinde 31 december geeft precies de vijf jaarverslagen (normaal geval); een
  eerder geïmporteerd kwartaalbericht binnen het importbereik telt niet in de actuele selectie (faalgeval). Geen
  nieuwe testmodule.
- `sh scripts/check.sh` slaagt.

`sh scripts/verify-esef-jaarverslagen-live.sh --acceptatie`
Het script maakt Novo Nordisk B (`NOVO-B.CO`) via de API, stelt de identiteit vast, importeert de fundamentals en
daarna ESEF (EODHD en het ESEF-register, live), en eist via de API: elke geselecteerde ESEF-rapportage heeft een
periode-einde op 31 december, en Bevestiging telt ten minste vijf afgesloten boekjaren, waaronder 2021–2025, zonder
die gap-melding. Het log noemt per
eis de uitkomst. Erwin opent in de acceptatieomgeving **Novo Nordisk B → Bevestiging** en ziet resultaat 3.

## Beschermde invarianten

- De boekjaarafleiding, de EODHD-aanvulling uit spec 50 en het zoekvenster blijven gelijk.
- Een onderneming die alleen jaarverslagen deponeert (Ahold, Air Liquide) krijgt dezelfde selectie als nu.

## Buiten deze opdracht

- Bestaande dossiers krijgen de nieuwe selectie bij hun volgende import; geen migratie.
- Een wijziging van boekjaareinde: oudere jaarverslagen met het vorige einde vallen dan weg.
- Een eerste import zonder EODHD-fundamentals en zonder eerder gelezen ESEF kiest nog de huidige selectie; de volgende
  import herstelt dat.
- Waarom de ESEF-rapportage van Novo van 30-09-2026 faalt.
- De vier echte gaten van Novo in 2025 (afschrijvingen, aandelengebaseerde beloning, leasebetalingen, bruto schuld);
  die volgen pas als de jaarverslagen goed zijn ingelezen.

## Reparatie

- De vijf nieuwste periode-eindes konden vooral kwartaalberichten zijn. Het leespad liet ieder eerder
  geïmporteerd periode-einde binnen het importbereik meetellen, ook in Activiteit.
- Evidence gebruikt het nieuwste EODHD-jaareinde of, als dat ontbreekt, een jaareinde uit al ingelezen
  ESEF-jaarstromen. De import en de actuele selectie gebruiken dezelfde marge van zeven dagen over de
  jaargrens en kiezen de nieuwste deponering per boekjaar. Activiteit gebruikt diezelfde boekjaargrens.
  Zonder bekend jaareinde blijft selectie per periode-einde gelden. Een jaarverslag dat buiten het
  vorige importbereik viel, kan bij de volgende import weer meetellen.
- `backend/tests/test_boekjaren.py` bevat een selectieproef met vijf jaarverslagen, een jaarverslag
  op 1 januari en kwartaalberichten. Een tweede proef controleert dat een eerder geïmporteerd
  kwartaalbericht binnen het importbereik uit de actuele selectie en Activiteit valt, met het
  jaareinde uit zowel EODHD als eerder ingelezen ESEF.
- `scripts/verify-esef-jaarverslagen-live.sh` maakt Novo Nordisk B en controleert via de API de
  geselecteerde ESEF-jaareinden en de afgesloten boekjaren in Bevestiging.
