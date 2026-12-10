# Bronvolgorde zonder keuzes

**Doel** — Een snapshot neemt elke waarde die een bron levert. Bij verschil tussen bronnen beslist een vaste
bronvolgorde en wordt het verschil een melding. Erwin maakt geen keuzes meer.

**Vereiste kwaliteit** — De [principes](../../../CLAUDE.md#principes) en [testing.md](../../../.claude/rules/testing.md).
De bestaande selectie in `evidence/completeness.py` wordt eenvoudiger; er komt geen tweede route bij.

**Besluit D2 (open, Erwin)** — De volgorde wordt **ESEF > document > EODHD**. Besluit 8 (`evidence/catalog.py:25`)
zet een document vóór EODHD, omdat EODHD op miljoenen afrondt. De code sorteert nu ESEF > EODHD > document
(`_SOURCE_ORDER`, `completeness.py:456`) en laat een EODHD-bedrag pas tellen na documentbevestiging (`_unconfirmed`,
`:284`). De zin "Gestructureerde data gaat vóór documenten" in [workflow.md](../../../.claude/rules/workflow.md)
volgt het besluit. Bouw pas na D2.

**Aanleiding (inventaris A3).** Een conflict, een geblokkeerde waarde of "één bron" zonder keuze blijft buiten het
snapshot (`snapshot_values`, `completeness.py:845`; `Confirmation.automatic`, `contracts.py:1329`). Het
bevestigingsscherm (`security-confirmation.tsx`, 764 regels) bestaat alleen voor die keuzes.

## Resultaat

1. **Vaste selectie.** `snapshot_values` neemt per begrip en periode de waarde van de eerste bron in de volgorde van
   D2. Een conflict, "één bron", een EODHD-bedrag zonder document en een mislukte filingtoets worden een melding met
   bronnen en waarden; de waarde gaat het snapshot in.
2. **Keuzes weg.** De tabellen `evidence.choices` en `evidence.choice_withdrawals` (nieuwe migratie, alleen
   vooruit), `record_choice`, `withdraw_choice`, `choosable`, `current_choices`, `with_choices` en `_chosen`, de routes
   `POST .../choices` en `.../choices/{id}/withdrawal`, de CLI `aimm keuze` en `getConfirmation`-keuzevelden in de
   frontend. Opgeslagen snapshots en runs houden hun waarden.
3. **Overzicht in plaats van bevestigen.** `security-confirmation.tsx` toont per begrip waarde, bron en melding, zonder
   formulier. "Keuze nodig" verdwijnt uit `dossier-overview.tsx`.
4. **Handmatige waarneming blijft** voor een waarde die geen bron levert, een correctie, marktbegrippen en cijferruns.
   Ze telt als document.
5. **Dode code weg (A4).** `expand()` (`completeness.py:143`) en `IncompleteCalendarError` (`contracts.py:529`), met de
   test die alleen die functie toetst.

## Buiten deze opdracht

Verwijderen en intrekken van documenten en waarnemingen ([10](../.archive/10-verwijderen-zonder-tegenhouders/spec.md)),
valuta ([11](../.archive/11-valuta-als-gegeven/spec.md)), marktbegrippen ([12](../.archive/12-marktwaarde-met-url/spec.md)) en het
opsplitsen van `evidence`.

## Meetbare acceptatie

- Eén unit-test op de selectie vervangt de keuzetests: ESEF, document en EODHD verschillen → ESEF met melding; zonder
  ESEF → document; alleen EODHD → EODHD met melding. Het aantal testmethoden daalt.
- `sh scripts/check.sh` slaagt, net als de integratietests die `sh scripts/verify-select.sh main` noemt.
- aimm-dev, Ahold: een nieuw snapshot op de peildatum van het nieuwste bestaande snapshot bevat elke waarde van dat
  snapshot (tolerantie 0,5%), plus de waarden die eerder op een keuze wachtten.

## Beoordeelbare acceptatie

Het dossier heeft geen keuzestap meer; elke melding noemt begrip, periode, bronnen en waarden in gewone tekst.

## Beschermde invarianten

- Opgeslagen snapshots, runs en aanbevelingen veranderen niet.
- Een analyse weigert alleen als een waarde ontbreekt waarmee ze rekent.

## Acceptatietest eigenaar

Erwin maakt in het dossier van Ahold een snapshot zonder één keuze en leest de verschillen als melding.
