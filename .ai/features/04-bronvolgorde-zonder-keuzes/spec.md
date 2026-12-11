# Bronvolgorde zonder keuzes

**Doel** — Een snapshot neemt per begrip en periode een geldige bronwaarde. Bij verschil tussen bronnen beslist een vaste
bronvolgorde en wordt het verschil een melding. Erwin maakt geen keuzes meer. Permanent, generiek en robuust: één vaste
regel voor elk EU- en VS-aandeel, en de keuzemachinerie verdwijnt. Goed genoeg: een definitieverschil tussen bronnen
verandert het kwaliteits- of prijsoordeel niet.

**Besluit D2 (Erwin, 11 december 2026):** de bronvolgorde is **ESEF > SEC > document > EODHD**; elk verschil gaat als
melding door.

**Vereiste kwaliteit** — De [principes](../../../CLAUDE.md#principes) en [testing.md](../../../.claude/rules/testing.md).
De bestaande selectie in `evidence/completeness.py` wordt eenvoudiger; er komt geen tweede route bij.

**Aanleiding (inventaris A3).** Bij ASML vroegen afschrijvingen en belastinglast 2025 een keuze. Het Q3-bericht zonder
vooruitblik blokkeerde guidance uit het halfjaarbericht. Conflicten, blokkades en "één bron" blijven zonder
keuze buiten `snapshot_values` (`completeness.py`, `Confirmation.automatic` in `contracts.py`). Het
bevestigingsscherm (`security-confirmation.tsx`, 764 regels) bestaat alleen voor die keuzes.

## Resultaat

1. **Vaste selectie (D2).** `snapshot_values` neemt de eerste geldige waarde op volgens `_SOURCE_ORDER` (`completeness.py`).
   Bij verschil binnen één bron telt het cijfer uit het document of de filing met de laatste verslagperiode, ook voor
   vergelijkende cijfers over een eerder jaar. De verslagperiode van een document is het laatste periode-einde waarvoor
   een zoekrun het vond; zonder zoekrun het laatste periode-einde van zijn waarnemingen.
   Een conflict, "één bron", een EODHD-bedrag zonder document en een mislukte filingtoets worden een melding met
   bronnen en waarden.
   Schrap de EODHD-bevestigingsplicht uit Besluit 8 (`_unconfirmed`) en stem `evidence/catalog.py`
   (E→D), [canonieke validatie §4](../../../project/aimm_canonical_validatie.md#4-voorgestelde-eigen-getypeerde-structuur)
   en [workflow.md](../../../.claude/rules/workflow.md) af op D2.
2. **Keuzes weg.** De tabellen `evidence.choices` en `evidence.choice_withdrawals` (nieuwe migratie, alleen
   vooruit), `record_choice`, `withdraw_choice`, `choosable`, `current_choices`, `with_choices` en `_chosen`, de routes
   `POST .../choices` en `.../choices/{id}/withdrawal`, de CLI `aimm keuze` en `getConfirmation`-keuzevelden in de
   frontend. Schrap ook het keuzedeel uit dossier- en documentverwijdering.
3. **Overzicht in plaats van bevestigen.** `security-confirmation.tsx` toont per begrip waarde, bron en melding, zonder
   formulier. "Keuze nodig" verdwijnt uit `dossier-overview.tsx`.
4. **Handmatige waarneming blijft** voor ontbrekende waarden, correcties, marktbegrippen en cijferruns.
   Ze telt als document. Een correctie vervangt de betwiste ESEF-, SEC- of EODHD-waarde in de rangorde zolang de
   getelde waarde van die bron de betwiste waarde is; herpresenteert een nieuwere filing van die bron het cijfer naar
   een andere waarde, dan telt die filing.
5. **Tekstbegrippen.** Een tekstbegrip met een geldig citaat telt; bij meer documenten telt het laatste document met
   een citaat. De regel ‘guidance vóór een nieuwer periodiek bericht telt niet’ (run 462) vervalt.
6. **Dode code weg (A4).** `expand()` (`completeness.py`) en `IncompleteCalendarError` (`contracts.py`), met de
   test die alleen die functie toetst.

## Buiten deze opdracht

Verwijderen en intrekken van documenten en waarnemingen buiten het keuzedeel
([10](../.archive/10-verwijderen-zonder-tegenhouders/spec.md)), valuta ([11](../.archive/11-valuta-als-gegeven/spec.md)),
marktbegrippen ([12](../.archive/12-marktwaarde-met-url/spec.md)) en het opsplitsen van `evidence`.

## Meetbare acceptatie

- Eén unit-test vervangt de keuzetests: ESEF, SEC, document en EODHD verschillen → ESEF met melding;
  zonder ESEF → SEC; zonder ESEF en SEC → document;
  alleen EODHD → EODHD met melding; ESEF- en SEC-correcties winnen met melding;
  documentcijfers verschillen → laatste verslagperiode met melding;
  mislukte filingtoets → ESEF beschikbaar met melding. Het aantal testmethoden daalt.
- `sh scripts/check.sh` slaagt, net als de integratietests uit `sh scripts/verify-select.sh main`.
  De migratietest leest het oude snapshot met dezelfde keuzewaarde.
- Unit-test resultaat 5: oudere guidance telt naast een nieuwer bericht zonder vooruitblik.

## Beoordeelbare acceptatie

Het dossier heeft geen keuzestap meer; elke melding noemt begrip, periode, bronnen en waarden in gewone tekst.

## Beschermde invarianten

- Opgeslagen snapshots, runs en aanbevelingen veranderen niet.
- Een analyse weigert alleen als een benodigde waarde ontbreekt of ongeldig is.

## Acceptatietest eigenaar

`sh scripts/verify-kwartaalopening-uit-kwartaalbericht-live.sh --acceptatie`. De proef logt belastinglast en afschrijvingen
2025 met bron en verwacht guidance als beschikbaar met citaat uit het jaarverslag 2025. Erwin opent het ASML-snapshot uit
het log en ziet geen keuzestap, belastinglast uit ESEF, afschrijvingen uit het document en elk verschil als melding.
